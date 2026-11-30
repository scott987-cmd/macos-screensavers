// A diffuse radiance field baked from the static, opaque stage. One atlas contains
// the six cosine-weighted directional lobes at each probe.
struct ProbeBounds {
    float3 low, high;
};
ProbeBounds probeBounds(int scene) {
    switch (scene) {
    case 1:
        return {{-32, -28, -2}, {34, 42, 24}};
    case 2:
        return {{-9, -19, 0}, {9, 63, 17}};
    case 3:
        return {{-24, -13, -.2}, {25, 45, 13}};
    case 4:
        return {{-12, -28, -4}, {36, 52, 20}};
    case 5:
        return {{-3, -1.6, -.02}, {3, 6.2, 3.8}};
    case 6:
        return {{-9, -13, -.1}, {9, 44, 17.5}};
    case 7:
        return {{-40, -22, -28}, {45, 77, 40}};
    default:
        return {{-10, -5, -4.2}, {10, 16, .25}};
    }
}
float3 dome(float3 d, constant Uniforms &u) {
    float up = saturate(d.z);
    float3 horizon = u.fog.xyz, zenith = u.ambient.xyz;
    float3 light = mix(horizon, zenith, sqrt(up));
    return light * (.46 + .54 * up) + u.light.xyz * .095 * pow(saturate(dot(d, u.sun.xyz)), 11.);
}
kernel void bakeIndirect(raytracing::primitive_acceleration_structure stage [[buffer(0)]],
                         const device Vertex *v [[buffer(1)]], const device uint *indices [[buffer(2)]],
                         constant Uniforms &u [[buffer(3)]],
                         texture3d<half, access::write> atlas [[texture(0)]],
                         uint3 cell [[thread_position_in_grid]]) {
    uint3 dims = uint3(atlas.get_width(), atlas.get_height(), atlas.get_depth() / 6);
    if (any(cell >= dims))
        return;
    ProbeBounds box = probeBounds(int(u.forward.w));
    float3 origin = mix(box.low, box.high, (float3(cell) + .5) / float3(dims));
    float3 sum[6];
    float weight[6];
    for (int j = 0; j < 6; j++) {
        sum[j] = 0;
        weight[j] = 0;
    }
    raytracing::intersector<raytracing::triangle_data> nearest;
    nearest.assume_geometry_type(raytracing::geometry_type::triangle);
    raytracing::intersector<raytracing::triangle_data> blocked;
    blocked.assume_geometry_type(raytracing::geometry_type::triangle);
    blocked.accept_any_intersection(true);
    constexpr int samples = 112;
    float rotation = tau * hash(float2(cell.x + cell.z * 3, cell.y) * .73);
    for (int i = 0; i < samples; i++) {
        float z = 1. - 2. * (float(i) + .5) / samples;
        float rad = sqrt(1 - z * z);
        float a = rotation + i * 2.39996323;
        float3 d = float3(rad * cos(a), rad * sin(a), z);
        auto hit = nearest.intersect(raytracing::ray(origin, d, .012, 550.), stage);
        float3 radiance = dome(d, u);
        if (hit.type != raytracing::intersection_type::none) {
            uint j = 3 * hit.primitive_id;
            Vertex a0 = v[indices[j]], a1 = v[indices[j + 1]], a2 = v[indices[j + 2]];
            float2 bc = hit.triangle_barycentric_coord;
            float3 weights = float3(1 - bc.x - bc.y, bc);
            float3 tint =
                float3(a0.col) * weights.x + float3(a1.col) * weights.y + float3(a2.col) * weights.z;
            float3 n =
                normalize(float3(a0.n) * weights.x + float3(a1.n) * weights.y + float3(a2.n) * weights.z);
            if (dot(n, d) > 0)
                n = -n;
            float3 p = origin + d * hit.distance;
            float key = max(dot(n, u.sun.xyz), 0.);
            if (key > 0 &&
                blocked.intersect(raytracing::ray(p + n * .015, u.sun.xyz, .01, 450.), stage).type !=
                    raytracing::intersection_type::none)
                key = 0.;
            radiance = tint * (dome(n, u) * .17 + u.light.xyz * key) * .78;
            int m = int(a0.material);
            if (m == 4 || m == 10 || m == 28)
                radiance = tint * (m == 10 ? 2.6 : 5.);
            if (m == 12 && n.z > .55 && p.z > 10)
                radiance += .36 * u.light.xyz * key;
        }
        for (int axis = 0; axis < 3; axis++) {
            int face = 2 * axis + (d[axis] < 0 ? 1 : 0);
            float q = abs(d[axis]);
            sum[face] += radiance * q;
            weight[face] += q;
        }
    }
    for (int j = 0; j < 6; j++)
        atlas.write(half4(half3(sum[j] / max(weight[j], .001)), 1), uint3(cell.xy, cell.z + j * dims.z));
}
float3 irradiance(float3 p, float3 n, constant Uniforms &u, texture3d<half> atlas) {
    constexpr sampler samp(filter::linear, address::clamp_to_edge);
    ProbeBounds box = probeBounds(int(u.forward.w));
    float3 coord = (p - box.low) / (box.high - box.low);
    float3 dims = float3(atlas.get_width(), atlas.get_height(), atlas.get_depth() / 6);
    float3 base = clamp(coord + n * .36 / dims, .5 / dims, 1. - .5 / dims);
    // The camera travels exactly one dune tile per loop. Filter its radiance across the wrap.
    bool periodic = int(u.forward.w) == 4;
    if (periodic) {
        base.x = fract(coord.x + n.x * .36 / dims.x);
        coord.x = base.x;
    }
    constexpr sampler tiled(filter::linear, s_address::repeat, t_address::clamp_to_edge,
                            r_address::clamp_to_edge);
    float3 L = 0;
    for (int k = 0; k < 3; k++) {
        float face = 2 * k + (n[k] < 0 ? 1 : 0);
        float3 probe = float3(base.xy, (base.z + face) / 6.);
        half3 flux = periodic ? atlas.sample(tiled, probe).rgb : atlas.sample(samp, probe).rgb;
        L += float3(flux) * n[k] * n[k];
    }
    float3 outside = max(max(-coord, coord - 1.), 0.);
    return mix(L, dome(n, u), saturate(length(outside) * 3.));
}
