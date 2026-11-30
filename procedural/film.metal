#include <metal_stdlib>
#include <metal_raytracing>
using namespace metal;
constant float tau = 6.28318530718;
struct Uniforms {
    float4 eye, right, up, forward, sun, ambient, light, fog, shadow, lens;
};
struct Vertex {
    packed_float3 p, n, col;
    float material, group;
    packed_float2 uv;
};
struct Hit {
    float4 pos [[position]];
    float3 world, normal, color, local;
    float material [[flat]];
    float group [[flat]];
    float2 uv;
};
struct Full {
    float4 pos [[position]];
    float2 uv;
};
float hash(float2 p) {
    float3 a = fract(float3(p.xyx) * float3(.1031, .1030, .0973));
    a += dot(a, a.yzx + 33.33);
    return fract((a.x + a.y) * a.z);
}
float noise(float2 p) {
    float2 i = floor(p), f = fract(p);
    f = f * f * (3 - 2 * f);
    return mix(mix(hash(i), hash(i + float2(1, 0)), f.x), mix(hash(i + float2(0, 1)), hash(i + 1), f.x), f.y);
}
float fb(float2 p) {
    return noise(p) * .53 + noise(p * 2.07 + 11.3) * .27 + noise(p * 4.16 - 4.) * .135 +
           noise(p * 8.36 + 1.7) * .065;
}
// INSERT_INDIRECT_LIGHT

float3 direction(float2 uv, constant Uniforms &u) {
    float2 q = (uv * 2 - 1) * float2(1, -1);
    return normalize(u.forward.xyz + (q.x * u.right.w - u.lens.z) * u.right.xyz +
                     (q.y * u.up.w - u.lens.w) * u.up.xyz);
}
float3 wave(float2 p, float t) {
    float4 k = float4(.51, .86, 1.28, 2.08);
    float4 x = float4(.92, -.43, .35, -.77) * k, y = float4(.39, .90, -.94, .64) * k;
    float4 a = p.x * x + p.y * y + float4(3, -4, 5, -7) * tau * t;
    float4 amp = float4(.67, .33, .14, .055);
    float4 s = sin(a), c = cos(a);
    return float3(dot(s + .15 * s * s, amp), dot(c * (1 + .3 * s) * amp, x), dot(c * (1 + .3 * s) * amp, y));
}
float4 shadowPos(float3 p, constant Uniforms &u) {
    float3 sun = u.sun.xyz, r = normalize(cross(float3(0, 0, 1), sun)), v = cross(sun, r),
           d = p - u.shadow.xyz;
    return float4(dot(d, r) / u.shadow.w, dot(d, v) / u.shadow.w, .5 - dot(d, sun) / (u.shadow.w * 4), 1);
}
float4 project(float3 p, constant Uniforms &u) {
    float3 d = p - u.eye.xyz;
    float z = dot(d, u.forward.xyz);
    return float4((dot(d, u.right.xyz) + u.lens.z * z) / u.right.w,
                  (dot(d, u.up.xyz) + u.lens.w * z) / u.up.w, z * 1.000025 - .05, z);
}
Hit place(uint i, const device Vertex *verts, constant Uniforms &u, const device float4x4 *groups) {
    Vertex v = verts[i];
    float3 p = v.p, n = v.n;
    Hit o;
    o.local = p;
    float m = v.material;
    float t = u.eye.w;
    if (m == 3) {
        float3 w = wave(p.xy, t);
        p.z += w.x;
        n = normalize(float3(-w.yz, 1));
    }
    if (m == 16) {
        p.z += .065 * sin(p.x * 1.7 + p.y + t * tau * 2) + .035 * cos(p.y * 2.4 - p.x - t * tau * 3);
    }
    if (m == 13 || m == 14 || m == 25) {
        float flex = smoothstep(-.02, 1.58, -p.x);
        p.y += flex * .29 * sin(3.2 * p.x + t * tau * 5);
        n.x -= flex * .35 * n.y * cos(3.2 * p.x + t * tau * 5);
    }
    float4x4 a = groups[uint(v.group)];
    o.world = (a * float4(p, 1)).xyz;
    o.pos = project(o.world, u);
    float3x3 rs = float3x3(a[0].xyz, a[1].xyz, a[2].xyz);
    o.normal = normalize(
        rs * (n / max(float3(dot(rs[0], rs[0]), dot(rs[1], rs[1]), dot(rs[2], rs[2])), float3(1e-7))));
    o.color = v.col;
    o.material = m;
    o.group = v.group;
    o.uv = v.uv;
    return o;
}
vertex Hit meshVertex(uint i [[vertex_id]], const device Vertex *v [[buffer(0)]],
                      constant Uniforms &u [[buffer(1)]], const device float4x4 *g [[buffer(2)]]) {
    return place(i, v, u, g);
}
vertex float4 shadowVertex(uint i [[vertex_id]], const device Vertex *v [[buffer(0)]],
                           constant Uniforms &u [[buffer(1)]], const device float4x4 *g [[buffer(2)]]) {
    Hit h = place(i, v, u, g);
    if (h.material == 3 || h.material == 16 || h.material == 5 || h.material == 10 || h.material == 21)
        return float4(0, 0, -2, 1);
    return shadowPos(h.world, u);
}
vertex Full screenVertex(uint i [[vertex_id]]) {
    float2 p = float2((i << 1) & 2, i & 2);
    return {float4(p * 2 - 1, 0, 1), p * float2(1, -1) + float2(0, 1)};
}
// Integrate a code-generated cloud layer for the environment map and its reflections.
float cloudDensity(float3 p, int scene) {
    float2 q = p.xy * .84 + float2(.12, -.26) * p.z;
    float broad = fb(q * .72 + float2(fb(q * .54 + 4), fb(q * .54 - 8)) * 2.8);
    float t = .67 * broad + .33 * fb(q * 2.65 + float2(p.z, p.z * .52) + broad * 3.3);
    float base = smoothstep(0., .24, p.z) * (1. - smoothstep(.75, 1.0, p.z));
    return max(0., t - (scene == 1 ? .34 : .435)) * base * (scene == 1 ? 4.2 : 2.8);
}
float3 photographDome(float3 d, constant Uniforms &u) {
    int scene = int(u.forward.w);
    float z = max(d.z, 0.);
    float mu = max(0., dot(d, u.sun.xyz));
    float3 above = scene == 1   ? float3(.023, .045, .080)
                   : scene == 2 ? float3(.004, .008, .018)
                   : scene == 3 ? float3(.40, .46, .51)
                   : scene == 4 ? float3(.14, .23, .36)
                   : scene == 5 ? float3(.20, .31, .40)
                   : scene == 7 ? float3(.062, .19, .36)
                                : u.fog.xyz * .51;
    float3 sky = mix(u.fog.xyz * 1.22, above, sqrt(z));
    sky += u.light.xyz * (.07 * pow(mu, 10.) + .28 * pow(mu, 180.) + 5. * smoothstep(.99991, .99999, mu));
    if (scene != 1 && scene != 3 && scene != 7 && scene != 4)
        return sky;
    // Curvature gives finite cloud entry/exit distances even for a horizontal sightline.
    // Fade distant clouds into the air column before the ray meets the horizon.
    if (d.z <= 0.)
        return sky;
    float radius = 94., b = radius * d.z;
    float enter = sqrt(b * b + 2. * radius * 1.15 + 1.15 * 1.15) - b;
    float exitDistance = sqrt(b * b + 2. * radius * 2.35 + 2.35 * 2.35) - b;
    constexpr int count = 40;
    float ds = (exitDistance - enter) / count;
    float optical = 1.;
    float3 scatter = 0.;
    for (int i = 0; i < count; i++) {
        float dist = enter + (i + .5) * ds;
        float altitude = sqrt(radius * radius + 2. * b * dist + dist * dist) - radius;
        float3 pos = float3(d.xy * dist * .62 + float2(7.4, -3.3), (altitude - 1.15) / 1.20);
        float rho = cloudDensity(pos, scene);
        float through = exp(-rho * ds * (scene == 1 ? 2.1 : 1.15));
        float lightTau = 0.;
        for (int j = 1; j <= 4; j++)
            lightTau += cloudDensity(pos + u.sun.xyz * (j * .17), scene);
        float silver = exp(-1.50 * lightTau);
        float3 light = scene == 1 ? float3(.037, .052, .070) + silver * float3(.31, .325, .35)
                                  : (above * .65 + u.light.xyz * (.16 + .32 * silver));
        scatter += optical * (1. - through) * light;
        optical *= through;
    }
    return mix(sky, sky * optical + scatter, smoothstep(0., .12, d.z) * exp(-.028 * enter));
}
kernel void photographSky(texture2d<half, access::write> target [[texture(0)]],
                          constant Uniforms &u [[buffer(0)]], uint2 p [[thread_position_in_grid]]) {
    if (p.x >= target.get_width() || p.y >= target.get_height())
        return;
    float2 uv = (float2(p) + .5) / float2(target.get_width(), target.get_height());
    float phi = (uv.x - .5) * tau, theta = uv.y * tau * .5;
    float3 d = float3(cos(phi) * sin(theta), sin(phi) * sin(theta), cos(theta));
    target.write(half4(half3(photographDome(d, u)), 1), p);
}
float3 sky(float3 d, constant Uniforms &u, texture2d<half> domeMap, float roughness = 0.) {
    constexpr sampler skySampler(s_address::repeat, t_address::clamp_to_edge, filter::linear,
                                 mip_filter::linear);
    float2 uv = float2(atan2(d.y, d.x) / tau + .5, acos(clamp(d.z, -1., 1.)) / (.5 * tau));
    if (int(u.forward.w) == 1)
        uv.x += .004 * sin(tau * u.eye.w);
    return float3(domeMap.sample(skySampler, uv, level(roughness * 5.)).rgb);
}
fragment float4 skyFragment(Full f [[stage_in]], constant Uniforms &u [[buffer(1)]],
                            texture2d<half> domeMap [[texture(3)]]) {
    return float4(sky(direction(f.uv, u), u, domeMap), 900);
}
float visibility(float3 p, float3 n, depth2d<float> shadow, constant Uniforms &u) {
    constexpr sampler cmp(coord::normalized, address::clamp_to_edge, filter::linear,
                          compare_func::less_equal);
    constexpr sampler raw(coord::normalized, address::clamp_to_edge, filter::nearest);
    float3 q = shadowPos(p + n * min(.018, u.shadow.w * .00016), u).xyz;
    float2 uv = q.xy * float2(.5, -.5) + .5;
    if (any(uv < .001) || any(uv > .999))
        return 1.;
    float z = q.z - .00015, block = 0., hits = 0.;
    for (int k = 0; k < 8; k++) {
        float a = 2.39996323 * k;
        float2 offset = float2(cos(a), sin(a)) * sqrt((k + .5) / 8.) * .0034;
        float bz = shadow.sample(raw, uv + offset);
        if (bz < z) {
            block += bz;
            hits++;
        }
    }
    float delta = hits > 0 ? max(z - block / hits, 0.) : 0.;
    float angular = int(u.forward.w) == 1 ? .040 : int(u.forward.w) == 3 ? .026 : .009;
    float penumbra = clamp(.00048 + 2. * delta * angular, .00048, .0065);
    float light = 0.;
    for (int k = 0; k < 16; k++) {
        float a = 2.39996323 * k;
        float2 offset = float2(cos(a), sin(a)) * sqrt((k + .5) / 16.);
        light += shadow.sample_compare(cmp, uv + offset * penumbra, z);
    }
    return mix(1., light / 16., smoothstep(0., .045, min(min(uv.x, uv.y), min(1. - uv.x, 1. - uv.y))));
}
float caustic(float2 p, float t) {
    float2 q = p + float2(sin(p.y * 1.3 + t * tau * 2), cos(p.x * 1.2 - t * tau)) * .52;
    float v = abs(sin(q.x * 2.35 + .95 * cos(q.y * 2.1)) + cos(q.y * 2.15 + .77 * sin(q.x * 1.8)));
    return pow(saturate(1 - v * .92), 12.);
}
// The same medallions and lead lines are seen through the window and in its beam.
float3 lancetGlass(float2 at, thread float &lead) {
    float y = fract(at.x / 6.) * 6. - 1.53;
    float lane = clamp(round(y / 1.48), 0., 2.);
    float2 q = float2((y - 1.48 * lane) / .64, (fract((at.y - 6.88) / 1.30) - .5) * 2.);
    float variation = hash(float2(floor(at.x / 6.) * 3. + lane, floor((at.y - 6.88) / 1.3)));
    q += .064 * float2(fb(at * 2.) - .5, fb(at * 3. + 9.) - .5);
    float rad = length(q * float2(.98, 1.10)), ang = atan2(q.y, q.x) + variation * .53;
    float petal = .47 + .098 * cos((variation > .53 ? 4. : 6.) * ang) + .072 * sin(2. * ang);
    float radial = abs(rad - petal);
    float ring = min(abs(rad - .77), abs(rad - .86));
    lead = smoothstep(.015, .050, min(min(radial, ring), abs(rad - .226)));
    float seam = abs(sin(6 * ang)) * .28 * rad;
    lead *= mix(1., smoothstep(.008, .033, seam), smoothstep(.72, .94, rad));
    float3 blue = float3(.022, .085, .38), garnet = float3(.39, .029, .027), amber = float3(.69, .36, .079);
    blue = mix(blue, float3(.036, .20, .19), variation * .79);
    garnet = mix(garnet, float3(.23, .077, .17), .76 * variation);
    float3 color = mix(blue, garnet, step(rad, petal));
    color = mix(color, amber, step(rad, .226) + step(.77, rad) * step(rad, .86));
    color = mix(color, float3(.115, .32, .245), .62 * step(.90, rad) * step(0., cos(6 * ang)));
    float seeds = fb(at * 6.2);
    return color * (.53 + 1.02 * seeds) * (.81 + .20 * sin(at.y * 16. + seeds * 6.));
}
float windowMask(float3 p, constant Uniforms &u, thread float3 &tint) {
    float dx = 8.78 - p.x;
    float2 at = p.yz + dx * u.sun.yz / u.sun.x;
    float bay = fract(at.x / 6.) * 6.;
    float index = round((bay - 1.53) / 1.48);
    float across = abs(bay - (1.53 + clamp(index, 0., 2.) * 1.48)) / .64;
    float cap = 10.93 + 1.43 * sqrt(max(0., 1 - pow((min(across, 1.) + 1) * .5, 2.))) / .866;
    float aperture = (1 - smoothstep(.84, .99, across)) * smoothstep(6.87, 7.02, at.y) *
                     (1 - smoothstep(cap - .15, cap, at.y)) * step(0., dx);
    float lead;
    float3 glass = lancetGlass(at, lead);
    tint = mix(float3(.48, .35, .18), glass * 2.1, .68) * mix(.62, 1., lead);
    return aperture;
}
float glassLead(float2 uv) {
    float2 i = floor(uv), f = fract(uv);
    float near1 = 8, near2 = 9;
    for (int j = -1; j <= 1; j++)
        for (int k = -1; k <= 1; k++) {
            float2 o = float2(k, j);
            float2 d = o + .22 + .56 * float2(hash(i + o), hash(i + o + 17.)) - f;
            float a = dot(d, d);
            if (a < near1) {
                near2 = near1;
                near1 = a;
            } else
                near2 = min(near2, a);
        }
    return smoothstep(.018, .105, sqrt(near2) - sqrt(near1));
}
fragment float4 surface(Hit h [[stage_in]], constant Uniforms &u [[buffer(1)]],
                        depth2d<float> shadow [[texture(0)]], texture2d<float> mirror [[texture(1)]],
                        texture3d<half> atlas [[texture(2)]], texture2d<half> domeMap [[texture(3)]]) {
    constexpr sampler sm(filter::linear, address::clamp_to_edge);
    float3 p = h.world, v = normalize(u.eye.xyz - p), n = normalize(h.normal), c = h.color;
    int m = int(h.material), scene = int(u.forward.w);
    float t = u.eye.w, z = length(u.eye.xyz - p);
    float2 xy = p.xy;
    float tex = fb(p.xy * 1.31 + p.z * float2(.41, .77));
    float fine = noise((xy + p.z * .53) * 12.);
    if (m == 11 && dot(n, v) < 0)
        n = -n;
    float roughness = .73, metal = 0., f0 = .034;
    float3 geom = normalize(h.normal);
    float2 section =
        abs(geom.z) > .7 ? p.xy : float2(dot(p.xy, normalize(float2(-geom.y, geom.x) + .00001)), p.z);
    const float pi = 3.14159265;
    if (m == 2) {
        metal = .46;
        roughness = .25 + .19 * tex;
    }
    if (m == 22) {
        roughness = .095;
        f0 = .048;
    }
    if (m == 25) {
        roughness = .23;
        f0 = .035;
    }

    if (m == 1 || m == 12) {
        float2 rock = m == 12 ? float2(p.x * .76 + p.y * .49, p.z + .12 * p.y) : section;
        float stratum = .62 * rock.y - .28 * rock.x;
        float breaks = fb(rock * .85 + float2(0., fb(rock * .31) * 2.8));
        float fissure = pow(saturate(1. - abs(sin(stratum * 4.3 + 3.5 * breaks)) / .27), 2.);
        float veins = pow(saturate(1. - abs(sin(stratum * 9. + 5. * fb(rock * 1.45))) / .26), 2.);
        float grain = fb(rock * 14.);
        c *= .48 + .62 * breaks + .21 * grain;
        c *= 1. - .50 * fissure;
        c += float3(.024, .022, .019) * veins;
        n = normalize(n + float3(.18 * (fb(rock * 4.4) - .5), .25 * (grain - .5), 0));
        if (m == 1 && scene == 1) {
            float wet = 1. - smoothstep(.5, 3.5, p.z + .45 * breaks);
            c *= mix(1., .37, wet);
            roughness = mix(.77, .18 + .13 * breaks, wet);
            f0 = mix(.032, .055, wet);
            c = mix(c, float3(.041, .050, .024), .37 * smoothstep(3.8, 6., p.z) * smoothstep(.42, .8, n.z));
        }
        if (m == 12) {
            float fold = fb(rock * .16 + p.z * .02);
            float chute = fb(float2(stratum * .31, rock.x * .055)) + .42 * breaks;
            float talus = fb(p.xy * .35 + p.z * .12);
            float snowy =
                smoothstep(-4., 15., p.z + 6. * fold) *
                smoothstep(.35, .68, geom.z + .52 * (chute - .75) + .45 * (talus - .5) + .002 * p.z);
            c = mix(float3(.029, .047, .039) * (.5 + .85 * fold), c, smoothstep(-19., 4., p.z));
            c = mix(c, float3(.73, .79, .81) * (.84 + .16 * grain), snowy);
            c *= .78 + .36 * talus;
            roughness = mix(.90, .74, snowy);
        }
    }
    if (m == 6) {
        float2 period = float2(sin(p.x * tau / 48.) * 7. + p.y * .33, cos(p.x * tau / 48.) * 7. - p.y * .51);
        tex = fb(period);
        float drift = fb(period * .46);
        float ridgePhase = p.x * tau * 68. / 48. + p.y * 3.5 + 7.2 * drift + 2.3 * sin(period.y * .63);
        float filter = exp(-.57 * fwidth(ridgePhase));
        float finePhase = 2.1 * ridgePhase + 2.4 * cos(period.x * .46);
        float wave = sin(ridgePhase) * filter + .22 * sin(finePhase) * exp(-.57 * fwidth(finePhase));
        c *= .81 + .23 * tex + .12 * drift + .063 * wave;
        n = normalize(n + wave * float3(.048, .018, 0));
    }
    if (m == 8) {
        float2 clay = float2(.84 * xy.x + .54 * xy.y, -.54 * xy.x + .84 * xy.y);
        float furrow =
            sin(length((clay + float2(.63, -1.92)) * float2(.71, 1.8)) * 142. + fb(clay * 7.) * 7.);
        float drag = fb(clay * float2(6., 1.4));
        float grit = fb(clay * 138. + .80 * drag);
        float brick = fb(clay * float2(31., 42.) + .7 * grit);
        c *= .48 + .26 * tex + .37 * grit + .24 * brick +
             .065 * furrow * drag * exp(-28. * length(fwidth(clay)));
        c = mix(c, float3(.21, .077, .031), .24 * smoothstep(.59, .80, brick));
        n = normalize(n + float3(.25 * (grit - .5), .22 * (noise(clay * 93. + 7.) - .5), 0));
    }
    if (m == 9) {
        c *= .80 + .25 * fb(xy * 218.);
        if (scene == 5 && h.group == 0) {
            float dust = fb(xy * float2(93., 67.) + .63 * tex);
            c = mix(c, float3(.33, .14, .064), .43 * smoothstep(.52, .72, dust));
        }
    }
    if (m == 18) {
        float3 felt = normalize(h.local);
        float seamDist = abs(asin(clamp(felt.z, -1., 1.)) - .64 * sin(2. * atan2(felt.y, felt.x)));
        c *= .70 + .30 * smoothstep(.035, .075, seamDist);
        float nap = fb(h.local.xy * 88. + h.local.z * float2(41, 77));
        c += float3(.018, .030, .002) * smoothstep(.39, .69, nap);
        c *= .66 + .53 * nap;
        n = normalize(n + float3(.13 * (nap - .5), .17 * (fb(h.local.xz * 57.) - .5), 0));
    }
    if (m == 11 || m == 20) {
        float2 a = abs(n.z) > .64 ? xy : (abs(n.x) > .58 ? float2(p.y, p.z) : float2(p.x, p.z));
        float size = m == 11 ? 1.0 : .62;
        float y = a.y / (size * .48);
        float x = a.x / size + fmod(abs(floor(y)), 2.) * .5;
        float2 edge = min(fract(float2(x, y)), 1 - fract(float2(x, y)));
        float grain = fb(a * 17.);
        float joint = smoothstep(.005, .029, min(edge.x, edge.y) + .011 * (grain - .5));
        float lamina = fb(float2(a.x * .93, a.y * 11.) + .36 * tex);
        c *= .85 + .13 * lamina + .12 * grain;
        n = normalize(n + float3(.071 * (grain - .5), .069 * (noise(a * 33. + 7.) - .5), 0));
        if (scene == 6 && geom.z > .82 && p.z < .15) {
            float wear = exp(-.09 * p.x * p.x) * (.62 + .30 * lamina);
            roughness = mix(.77, .29, wear * joint);
            f0 = .045;
        }
        c *= mix(.54, 1., joint) * (.76 + .30 * tex + .13 * hash(floor(float2(x, y))));
    }
    if (m == 27) {
        float shaft = h.uv.x, vane = h.uv.y;
        float barbPhase = (shaft + .20 * abs(vane) * (.65 + .35 * shaft)) * 119.;
        float barbs = cos(barbPhase) * exp(-1.4 * fwidth(barbPhase));
        float quill = 1. - smoothstep(.012, .055, abs(vane));
        c *= .88 + .10 * tex + .078 * barbs + .17 * quill;
        n = normalize(n + float3(.025 * barbs, 0., .05 * barbs));
        roughness = .59;
    }
    if (m == 7) {
        float2 feather = h.local.xy + float2(.6, .24) * h.local.z;
        float barbs = sin(260. * (feather.x + .57 * abs(feather.y)) + .9 * sin(feather.y * 65.));
        c *= .84 + .14 * tex + .045 * barbs * exp(-65. * length(fwidth(feather)));
        roughness = .63;
    }
    if (m == 17)
        c *= .79 + .18 * tex + .09 * noise((h.local.xy + h.local.z) * 110.);
    if (m == 13) {
        float3 l = h.local;
        float around = atan2(l.z, max(.012, abs(l.y)));
        float2 skin = float2(l.x, around * .28);
        float pattern = fb(skin * float2(2.7, 4.3) + h.color.gb * 12. + float2(0., fb(skin * 7.) * .54));
        float lacquer =
            smoothstep(.42, .49, pattern + .16 * l.z) * smoothstep(-.31, -.08, l.z + .06 * noise(skin * 13.));
        c = mix(float3(.73, .68, .51), c * float3(1.15, .68, .59), lacquer);
        float2 tile = skin * float2(29., 41.);
        tile.x += .5 * fmod(abs(floor(tile.y)), 2.);
        float2 f = fract(tile) - .5;
        float lip = length(float2(f.x, f.y + .1) * float2(1., .83));
        float scallop = 1. - smoothstep(.023, .089, abs(lip - .46));
        float edge = exp(-6. * length(fwidth(tile)));
        c *= .92 + .12 * noise(floor(tile)) - .16 * scallop * edge;
        n = normalize(n + edge * scallop * .13 * float3(f.x, -f.y * .5, f.y));
        roughness = .16 + .14 * scallop;
        f0 = .035;
    }
    if (m == 14) {
        c *= .70 + .20 * tex + .11 * sin(h.local.x * 66 + h.local.z * 30);
        roughness = .31;
    }
    if (m == 15) {
        float grain = fb(xy * 5. + p.z * .81);
        c *= .45 + .51 * tex + .28 * grain + .13 * noise(xy * 68.);
        n = normalize(n + float3((grain - .5) * .25, (fine - .5) * .18, 0));
    }
    if (m == 19)
        c *= .72 + .34 * fb(float2(p.x * 9 + p.y * 4, p.z * .55));
    if (m == 23)
        c *= .80 + .18 * tex + .07 * sin(18 * p.x + 4 * p.y);
    float shadowing = visibility(p, n, shadow, u);
    float nl = saturate(dot(n, u.sun.xyz)), nv = max(.025, abs(dot(n, v)));
    float3 halfvec = normalize(v + u.sun.xyz);
    float nh = saturate(dot(n, halfvec)), vh = saturate(dot(v, halfvec));
    float3 reflectance = mix(float3(f0), c, metal);
    float a2 = pow(max(.075, roughness), 4.);
    float den = nh * nh * (a2 - 1.) + 1.;
    float D = a2 / (pi * den * den + .000001);
    float vis = .5 / max(.001, nl * sqrt(nv * nv * (1. - a2) + a2) + nv * sqrt(nl * nl * (1. - a2) + a2));
    float3 fres = reflectance + (1. - reflectance) * pow(1. - vh, 5.);
    float3 indirect = irradiance(p, n, u, atlas);
    float3 direct = u.light.xyz * nl * shadowing;
    if (scene == 6 && m != 4 && m != 10 && p.x < 8.65) {
        // Sunlight has a finite angular diameter. A translucent, irregular pane broadens its footprint.
        float3 transmitted = 0.;
        float width = max(0., 8.78 - p.x) * .012;
        for (int j = 0; j < 8; j++) {
            float angle = 2.399963 * j;
            float2 disk = float2(cos(angle), sin(angle)) * sqrt((j + .5) / 8.);
            float3 pigment;
            float aperture = windowMask(p + float3(0., disk * width), u, pigment);
            transmitted += mix(float3(.059, .072, .090), pigment * 1.44, aperture) / 8.;
        }
        direct *= transmitted;
    }
    if (m == 13 || m == 25 || m == 14) {
        // Diffuse light from the surface and the pale pond bed wraps around the unlit flank.
        float wrap = saturate(.53 + .47 * n.z);
        indirect += float3(.27, .23, .17) * (.59 + .80 * wrap);
    }
    float3 lit = c * (1. - metal) * (indirect + direct * (1. - fres)) + direct * fres * D * vis;
    float3 rr = reflect(-v, n);
    float3 env = sky(rr, u, domeMap, roughness);
    if (scene == 7 && m == 22) {
        float ridge = .23 + .21 * sin(5.4 * atan2(rr.x, rr.y)) + .080 * sin(12.7 * rr.x);
        env = mix(float3(.032, .057, .071), env, smoothstep(ridge - .025, ridge + .025, rr.z));
    }
    float3 envF = reflectance + (max(float3(1. - roughness), reflectance) - reflectance) * pow(1. - nv, 5.);
    lit +=
        envF * env * (.15 + .85 * min(1., dot(indirect, float3(.8, 1., .65)) * 2.6)) * (1. - .62 * roughness);
    if (m == 7 || m == 14 || m == 27) {
        float trans = max(0., dot(-n, u.sun.xyz));
        lit += c * u.light.xyz * trans * shadowing * (m == 14 ? .36 : .24);
        lit += c * u.light.xyz * pow(1. - nv, 3.) * .14;
    }
    if (m == 4)
        lit = c * (1.95 + .32 * tex);
    if (m == 10) {
        float2 at = abs(geom.x) > .58 ? p.yz : p.xz;
        float lead;
        float3 glass = lancetGlass(at, lead);
        if (abs(geom.x) <= .58) {
            float2 q = at - float2(0, 10.7);
            float polar = atan2(q.y, q.x);
            float rad = length(q);
            lead = smoothstep(.012, .058, min(abs(fract(rad * 2.2) - .5), abs(sin(polar * 12.)) * rad));
            glass = mix(c * .75, float3(.55, .36, .16), .40 * pow(sin(polar * 6.), 2.));
        }
        float copper = glassLead(at * 6.3);
        lit =
            mix(float3(.015, .014, .011), glass * (1.65 + 1.12 * fb(at * 18.)), lead * (.63 + .37 * copper));
    }
    if (m == 28) {
        // Recessed window: back wall, pelmet, curtains and fittings at different depths behind the pane.
        float2 uv = h.uv;
        float2 tangent = abs(geom.x) > .5 ? float2(v.y, v.z) : float2(-v.x, v.z);
        float2 back = uv + tangent / (.36 + abs(dot(v, geom))) * .29;
        float shade = fb(float2(floor(h.local.y * .83), floor(h.local.z * .46)));
        float pane = smoothstep(0., .075, min(min(uv.x, 1. - uv.x), min(uv.y, 1. - uv.y)));
        float inner =
            .21 + .66 * exp(-3.4 * length((back - float2(.2 + .60 * shade, .78)) * float2(.61, 1.45)));
        float divider = 1. - .77 * (1. - smoothstep(.018, .065, abs(fract(back.x * 1.28 + .14) - .5)));
        float curtain = mix(1., .47 + .17 * cos(uv.x * 78.), smoothstep(.78, .98, uv.x + shade * .12));
        float ledge = mix(.42, 1., smoothstep(-.13, .19, back.y));
        lit = c * (h.group > 0 ? 3.8 : 3.1) * inner * divider * pane * curtain * ledge;
        lit += sky(reflect(-v, n), u, domeMap, .11) * (.05 + .49 * pow(1. - nv, 3.));
        float streak = fb(uv * float2(83., 3.9) + float2(0., .25 * sin(t * tau)));
        lit *= .90 + .17 * streak;
    }
    if (m == 18)
        lit += c * .25 * pow(1 - saturate(dot(n, v)), 2.3);
    if (m == 7 || m == 27)
        lit += c * .10 * pow(1 - abs(dot(n, v)), 3.);
    if (m == 5) {
        if (u.lens.y > .5)
            discard_fragment();
        float2 uv = h.pos.xy / float2(mirror.get_width(), mirror.get_height());
        float2 w = float2(noise(xy * 5.), noise(xy * 8. + 5.)) - .5;
        float3 refl = mirror.sample(sm, uv + w * float2(.003, .006)).rgb;
        float water = smoothstep(.33, .61, fb(xy * float2(.63, .28) + .33 * tex));
        float fresnel = .028 + .89 * pow(1. - nv, 4.);
        float2 grit = float2(noise(xy * 34.), noise(xy * 34. + 11.)) - .5;
        float2 spread = (1. - water) * grit * float2(.017, .039);
        refl = .46 * refl + .27 * mirror.sample(sm, clamp(uv + spread, .001, .999)).rgb +
               .27 * mirror.sample(sm, clamp(uv - spread, .001, .999)).rgb;
        float asphalt = .45 + .55 * fb(xy * 44.);
        lit =
            c * indirect * asphalt * (1. - .65 * water) + refl * (.18 + fresnel * .84) * (.32 + .68 * water);
    }
    if (m == 3) {
        if (u.lens.y > .5)
            discard_fragment();
        float2 wind = float2(cos(t * tau), sin(t * tau));
        float2 q = xy + wind * .72;
        float band = fb(q * .46);
        float drag = fb(q * float2(1.8, 4.7) + band * 2.);
        float slopeX = fb(q * float2(2.4, 6.8) + .015) - fb(q * float2(2.4, 6.8) - .015);
        float slopeY =
            fb(q * float2(6.6, 2.3) + float2(0, .023)) - fb(q * float2(6.6, 2.3) - float2(0, .023));
        n = normalize(n + float3(slopeX * 1.65, slopeY * 1.75, 0));
        float fresnel = .021 + .979 * pow(1. - saturate(dot(v, n)), 5.);
        float3 rr = reflect(-v, n);
        float3 env = sky(rr, u, domeMap, .08);
        float2 uv = h.pos.xy / float2(mirror.get_width(), mirror.get_height());
        float4 reflected = mirror.sample(sm, clamp(uv + float2(n.x, -n.y) * .105, .001, .999));
        env = mix(env, reflected.rgb, (1. - smoothstep(70., 180., reflected.a)) * .84);
        float crest = smoothstep(.05, 1.2, p.z + .20 * band);
        float3 body = mix(float3(.0028, .011, .017), float3(.012, .092, .094), crest * (.40 + .60 * drag));
        lit = mix(body, env, fresnel);
        lit += pow(saturate(dot(rr, u.sun.xyz)), 115.) * u.light.xyz * .32;
        float shelf = exp(-abs(length((xy - float2(0, 6)) * float2(.82, 1)) - 8) * .43);
        float film = fb(q * float2(1.3, 4.6) + float2(band * 3., drag));
        float web = 1. - smoothstep(.018, .16, abs(fb(q * 8. + film * 4.) - .5));
        float white = smoothstep(.61, 1.04, p.z + .79 * (band - .54) + .50 * (drag - .53) + .41 * shelf);
        float foam = smoothstep(.38, .75, film + white * .46 + .16 * shelf) *
                     (.11 + .78 * white + .13 * shelf) * (.27 + .73 * web);
        lit = mix(lit, float3(.43, .53, .55) * (.61 + .43 * film), saturate(foam));
    }
    if (m == 16) {
        float2 wind = float2(cos(t * tau), sin(t * tau));
        float flick = fb(xy * .91 + wind * .29);
        float3 sn = normalize(
            float3(.18 * sin(xy.x * 2.3 + flick * 3. + wind.x) + .13 * (fb(xy * 4. + wind * .32) - .5),
                   .15 * cos(xy.y * 3.1 + flick * 4. + wind.y), 1.));
        float3 above = refract(-v, -sn, 1.333);
        float window = smoothstep(.012, .19, length(above));
        float2 bank = above.xy / (.22 + max(.02, above.z));
        float canopy = fb(bank * 2.85 + float2(7, -4));
        float clearing = smoothstep(.37, .66, canopy);
        float3 refracted =
            mix(float3(.021, .052, .035), float3(.45, .51, .30), clearing) * (.63 + .67 * flick);
        lit = mix(float3(.014, .068, .059) * (.61 + .66 * flick), refracted, window);
    }
    if (scene == 8) {
        float shafts = caustic(xy * .81 + p.z * .25, t);
        if (m != 16)
            lit += c * float3(.37, .58, .33) * shafts * (.25 + .75 * max(n.z, 0.));
    }
    if (scene == 2 && m != 4) {
        // Each warm street lantern and cyan shop strip lights its own patch of pavement.
        for (int side = -1; side <= 1; side += 2) {
            float lampY = -20. + 16.8 * round((p.y + 20.) / 16.8);
            float3 left = float3(side * 3.7, lampY, 5.15) - p;
            float3 right = float3(side * 6.3, -20. + 5.6 * round((p.y + 20.) / 5.6), 2.32) - p;
            lit +=
                c * float3(1.7, 1.02, .46) * max(dot(n, normalize(left)), 0.) / (1. + dot(left, left) * .10);
            lit += c * float3(.23, .70, .72) * max(dot(n, normalize(right)), 0.) /
                   (1. + dot(right, right) * .28);
        }
        float carY = -22. + 130. * fract(.34 - t) - 3.35;
        float2 head = xy - float2(1.7, carY);
        float throwDist = -head.y;
        if (m == 5 && throwDist > 0.) {
            float spread = .35 + .12 * throwDist;
            float cones = exp(-pow((head.x - .56) / spread, 2.)) + exp(-pow((head.x + .56) / spread, 2.));
            lit += float3(.35, .21, .076) * cones * exp(-throwDist * .23) * (.65 + .40 * tex);
        }
    }
    if (scene == 8) {
        float2 shaftXY = p.xy + float2(.42, -.22) * (-p.z);
        float shimmer = fb(shaftXY * .81 + float2(cos(t * tau), sin(t * tau)) * .18);
        float daylight = .46 + .96 * smoothstep(.35, .68, shimmer);
        lit *= daylight * exp(min(p.z, 0.) * float3(.19, .081, .105));
        float3 throughput = exp(-z * float3(.145, .081, .099));
        lit = lit * throughput + u.fog.xyz * (1. - throughput);
    } else {
        float haze = 1. - exp(-z * u.ambient.w);
        float3 air = u.fog.xyz;
        if (scene == 1 || scene == 4 || scene == 7)
            air *= .76 + .45 * pow(saturate(dot(-v, u.sun.xyz)), 5.);
        lit = mix(lit, air, haze);
    }
    return float4(lit, z);
}
// Same periodic crest as the dune mesh. Integrate only the shallow drifting layer.
float blownSand(float3 eye, float3 ray, float depth, float t) {
    float lengthRay = min(85., depth), stepSize = lengthRay / 12.;
    float density = 0.;
    for (int i = 0; i < 12; i++) {
        float3 p = eye + ray * ((float(i) + .5) * stepSize);
        float a = p.x * tau / 48., ridge = 3.1 * sin(a) + 1.14 * sin(2. * a + .6);
        float q = (p.y - ridge) / 28. + .29 * sin(p.y * .068) * sin(a + p.y * .035);
        float f = fract(q + .58), d = f < .58 ? (.58 - f) / .58 : (f - .58) / .42;
        float lift = 8.8 + 1.6 * sin(a + .6) + 1.2 * sin(.044 * p.y - a);
        float ground = lift * pow(max(0., 1. - sqrt(d * d + .0007)), 1.45) + .8 * sin(a + .041 * p.y) +
                       .52 * sin(.087 * p.y + a);
        float height = p.z - ground;
        float grains = sin(3. * a + p.y * .42 - t * tau) + .48 * cos(5. * a - p.y * .76 + t * tau);
        density += exp(-1.37 * max(height, 0.)) * smoothstep(-.23, .13, height) * exp(-4.8 * d) *
                   smoothstep(-.78, .84, grains);
    }
    return 1. - exp(-.060 * stepSize * density);
}
float3 aces(float3 x) { return saturate((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)); }
fragment float4 grade(Full f [[stage_in]], texture2d<float> film [[texture(0)]],
                      constant Uniforms &u [[buffer(1)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = f.uv;
    float4 center = film.sample(s, uv);

    constexpr sampler levels(filter::linear, mip_filter::linear, address::clamp_to_edge);
    float coc = min(10., u.lens.x * abs(1 - u.fog.w / max(.12, center.w)));
    float3 c = mix(center.rgb, film.sample(levels, uv, level(log2(1. + coc * .84))).rgb,
                   smoothstep(.35, 2.4, coc) * .72);
    int scene = int(u.forward.w);
    float3 ray = direction(uv, u);
    float t = u.eye.w;
    if (scene == 4)
        c = mix(c, float3(.87, .56, .28), blownSand(u.eye.xyz, ray, center.w, t));
    if (scene == 1) {
        float3 lamp = float3(0, 6, 14.13), beam = normalize(float3(cos(t * tau), sin(t * tau), -.016));
        float3 w = u.eye.xyz - lamp;
        float b = dot(ray, beam), d = dot(ray, w), e = dot(beam, w), den = max(.001, 1 - b * b);
        float along = clamp((e - b * d) / den, 0., 50.);
        float3 spot = lamp + along * beam;
        float flight = clamp(dot(spot - u.eye.xyz, ray), 0., center.w);
        float rad = length(u.eye.xyz + ray * flight - spot);
        float width = .19 + .049 * along;
        float shaft = exp(-.5 * rad * rad / (width * width)) * exp(-along * .115) * (.19 + .42 * width) /
                      max(.40, sqrt(den));
        c += float3(.72, .42, .145) * shaft;
    }
    if (scene == 6 || scene == 8) {
        float maxz = min(center.w, scene == 6 ? 55. : 23.);
        float3 glow = 0;
        int count = scene == 6 ? 36 : 14;
        for (int i = 0; i < count; i++) {
            float dist = (i + .5) * maxz / float(count);
            float3 p = u.eye.xyz + ray * dist;
            if (scene == 6) {
                float3 tint;
                float a = windowMask(p, u, tint) * smoothstep(-7., 2., p.x);
                glow += a * (float3(.006, .005, .004) + .007 * tint);
            }
            if (scene == 8) {
                float b = .5 + .5 * sin(p.x * .91 + p.z * .63 + sin(p.y * .72 + t * tau) * .63);
                glow += pow(b, 7.) * float3(.007, .022, .018);
            }
        }
        c += glow * maxz / float(count);
    }
    c *= u.light.w;
    float2 q = uv * 2 - 1;
    c *= 1. - .12 * dot(q, q);
    if (scene == 3) {
        float lum = dot(c, float3(.24, .65, .11));
        lum = pow(max(0., lum), 1.23) * 1.16;
        c = float3(lum * .99, lum, lum * 1.008);
    }
    // Scatter a small fraction of the exposed highlights into neighbouring image areas.
    float3 bloom = 0.;
    for (int j = 0; j < 4; j++) {
        float3 band = film.sample(levels, uv, level(float(j) + 2.4)).rgb;
        float lum = dot(band, float3(.2126, .7152, .0722));
        bloom += band * (smoothstep(.35, 1.75, lum) * (.044 - .006 * j));
    }
    c += bloom * float3(1.09, .99, .87);
    float Y = dot(c, float3(.2126, .7152, .0722));
    c = mix(c, float3(Y), .14 * smoothstep(.55, 2.4, Y));
    c = pow(aces(max(c, float3(0))), float3(1. / 2.2));
    float grain = hash(floor(f.pos.xy) + floor(t * u.sun.w * 24.)) - .5;
    c += grain * (scene == 3 ? .014 : .007) *
         (.42 + .58 * sin(saturate(dot(c, float3(.26, .61, .13))) * 3.14159265));
    return float4(c, 1);
}

kernel void integrateExposure(texture2d<float, access::read> lens [[texture(0)]],
                              texture2d<float, access::read_write> exposure [[texture(1)]],
                              constant uint2 &sample [[buffer(0)]], uint2 pixel [[thread_position_in_grid]]) {
    if (pixel.x >= lens.get_width() || pixel.y >= lens.get_height())
        return;
    float4 src = lens.read(pixel);
    float4 result = sample.x == 0 ? float4(0, 0, 0, src.w) : exposure.read(pixel);
    result.rgb += src.rgb / float(sample.y);
    if (sample.x == sample.y / 2)
        result.w = src.w;
    exposure.write(result, pixel);
}
