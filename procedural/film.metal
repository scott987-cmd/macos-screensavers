#include <metal_stdlib>
using namespace metal;
constant float tau = 6.28318530718;
struct Uniforms {
    float4 eye, right, up, forward, sun, ambient, light, fog, shadow, lens;
};
struct Vertex {
    packed_float3 p, n, col;
    float material, group;
};
struct Hit {
    float4 pos [[position]];
    float3 world, normal, color, local;
    float material [[flat]];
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
float3 direction(float2 uv, constant Uniforms &u) {
    float2 q = (uv * 2 - 1) * float2(1, -1);
    return normalize(u.forward.xyz + q.x * u.right.xyz * u.right.w + q.y * u.up.xyz * u.up.w);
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
    return float4(dot(d, u.right.xyz) / u.right.w, dot(d, u.up.xyz) / u.up.w, z * 1.000025 - .05, z);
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
float3 sky(float3 d, constant Uniforms &u) {
    int scene = int(u.forward.w);
    float t = u.eye.w, z = max(d.z, 0.);
    float3 horizon = u.fog.xyz, top = horizon * .40;
    if (scene == 1)
        top = float3(.036, .066, .105);
    if (scene == 2)
        top = float3(.008, .018, .034);
    if (scene == 3)
        top = float3(.42, .45, .49);
    if (scene == 4)
        top = float3(.16, .31, .47);
    if (scene == 7)
        top = float3(.068, .21, .42);
    if (scene == 8)
        top = float3(.11, .57, .54);
    float3 col = mix(horizon, top, pow(z, .53));
    float2 cloud = d.xy / (.15 + max(.02, d.z)) * 1.45 + float2(cos(t * tau), sin(t * tau)) * .043;
    if (scene == 1) {
        float a = fb(cloud), b = fb(cloud * 1.75 + a * 3);
        col *= .35 + 1.15 * smoothstep(.18, .79, .6 * a + .4 * b);
        col += float3(.13, .145, .155) * pow(saturate(1 - b) * a, 2.2);
    }
    if (scene == 7 || scene == 4 || scene == 3) {
        float c = smoothstep(.55, .78, fb(cloud * .68));
        col = mix(col, horizon * 1.18, c * .48);
    }
    float sun = saturate(dot(d, u.sun.xyz));
    col += u.light.xyz * (pow(sun, 26) * .08 + pow(sun, 620) * .35 + smoothstep(.99975, .99994, sun) * 1.8);
    return col;
}
fragment float4 skyFragment(Full f [[stage_in]], constant Uniforms &u [[buffer(1)]]) {
    return float4(sky(direction(f.uv, u), u), 900);
}
float visibility(float3 p, float3 n, depth2d<float> shadow, constant Uniforms &u) {
    constexpr sampler s(coord::normalized, address::clamp_to_edge, filter::linear, compare_func::less_equal);
    float3 q = shadowPos(p + n * min(.018, u.shadow.w * .00016), u).xyz;
    float2 uv = q.xy * float2(.5, -.5) + .5;
    if (any(uv < .001) || any(uv > .999))
        return 1;
    float test = q.z - .00013;
    float v = 0;
    for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++)
            v += shadow.sample_compare(s, uv + float2(i, j) * .00063, test);
    return mix(1., v / 9, smoothstep(0., .055, min(min(uv.x, uv.y), min(1 - uv.x, 1 - uv.y))));
}
float caustic(float2 p, float t) {
    float2 q = p + float2(sin(p.y * 1.3 + t * tau * 2), cos(p.x * 1.2 - t * tau)) * .52;
    float v = abs(sin(q.x * 2.35 + .95 * cos(q.y * 2.1)) + cos(q.y * 2.15 + .77 * sin(q.x * 1.8)));
    return pow(saturate(1 - v * .92), 12.);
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
    float band = .5 + .5 * sin(at.x * 3.4 + at.y * 2.6);
    tint = mix(float3(.16, .30, .82), float3(.87, .24, .11), smoothstep(.21, .62, band));
    tint = mix(tint, float3(.94, .67, .22), smoothstep(.62, .95, sin(at.y * 3.1 - at.x * .8)));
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
                        depth2d<float> shadow [[texture(0)]], texture2d<float> mirror [[texture(1)]]) {
    constexpr sampler sm(filter::linear, address::clamp_to_edge);
    float3 p = h.world, v = normalize(u.eye.xyz - p), n = normalize(h.normal), c = h.color;
    int m = int(h.material), scene = int(u.forward.w);
    float t = u.eye.w, z = length(u.eye.xyz - p);
    float2 xy = p.xy;
    float tex = fb(p.xy * 1.31 + p.z * float2(.41, .77));
    float fine = noise((xy + p.z * .53) * 12.);
    if (m == 11 && dot(n, v) < 0)
        n = -n;
    float spec = .06, gloss = 24.;
    if (m == 1 || m == 12) {
        float2 rock = p.xy * .93 + p.z * float2(.78, .24);
        float grain = fb(rock * 2.23);
        float beds = sin(8 * p.z + 3.2 * p.x + 4. * grain);
        float crevice = smoothstep(.52, .96, abs(beds));
        c *= .55 + .49 * grain + .27 * crevice + .16 * noise(rock * 33.);
        n = normalize(n + float3((noise(rock * 6.) - .5) * .39, (noise(rock * 6. + 23.) - .5) * .34, .02));
        if (m == 12) {
            float cold = smoothstep(-8., 17., p.z + (grain - .5) * 5.);
            c = mix(float3(.055, .087, .080) * (.62 + .68 * grain), c, smoothstep(-23., 2., p.z));
            float snow = cold * smoothstep(.28, .81, n.z + (grain - .5) * .67 + .0016 * (p.z - 14));
            c = mix(c, float3(.76, .85, .94) * (.78 + .25 * grain), snow);
        }
    }
    if (m == 6) {
        float2 period = float2(sin(p.x * tau / 48.) * 7. + p.y * .33, cos(p.x * tau / 48.) * 7. - p.y * .51);
        tex = fb(period);
        float r = sin(p.x * tau * 68. / 48. + p.y * 3.5 + 3.2 * noise(period * .84));
        float filter = 1 - smoothstep(.25, 1.6, length(fwidth(xy)) * 9);
        c *= .89 + .17 * tex + .087 * r * filter;
        n = normalize(n + filter * r * float3(.052, .021, 0));
    }
    if (m == 8) {
        float scuff = sin(xy.y * 14 + 2.4 * fb(xy * 2));
        float grit = fb(xy * 138.);
        c *= .44 + .33 * tex + .23 * fine + .42 * grit + scuff * .055;
        n = normalize(n + float3(.32 * (noise(xy * 112.) - .5), .31 * (noise(xy * 112. + 6.) - .5), 0));
    }
    if (m == 9)
        c *= .80 + .25 * fb(xy * 218.);
    if (m == 18) {
        float nap = fb(h.local.xy * 88. + h.local.z * float2(41, 77));
        c *= .66 + .53 * nap;
        n = normalize(n + float3(.13 * (nap - .5), .17 * (fb(h.local.xz * 57.) - .5), 0));
    }
    if (m == 11 || m == 20) {
        float2 a = abs(n.z) > .64 ? xy : (abs(n.x) > .58 ? float2(p.y, p.z) : float2(p.x, p.z));
        float size = m == 11 ? 1.0 : .62;
        float y = a.y / (size * .48);
        float x = a.x / size + fmod(abs(floor(y)), 2.) * .5;
        float2 edge = min(fract(float2(x, y)), 1 - fract(float2(x, y)));
        float joint = smoothstep(.007, .031, min(edge.x, edge.y));
        c *= mix(.54, 1., joint) * (.76 + .30 * tex + .13 * hash(floor(float2(x, y))));
    }
    if (m == 2 || m == 22) {
        spec = m == 2 ? .92 : .85;
        gloss = m == 2 ? 75. : 105.;
    }
    if (m == 7) {
        float vane = sin(135 * h.local.x + 29 * abs(h.local.y) + 52 * h.local.z);
        c *= .77 + .15 * tex + .10 * vane * exp(-3 * length(fwidth(h.local)) * 42.);
    }
    if (m == 17)
        c *= .79 + .18 * tex + .09 * noise((h.local.xy + h.local.z) * 110.);
    if (m == 13) {
        float3 l = h.local;
        float patch = fb(l.xy * float2(2.2, 3.3) + l.z * float2(3.3, 2.4) + h.color.gb * 9);
        float stripe = smoothstep(.44, .53, patch + .11 * l.z);
        float3 ivory = float3(.90, .85, .68);
        stripe *= smoothstep(-.30, -.075, l.z + .055 * noise(l.xy * 7.));
        c = mix(ivory, c, stripe);
        if (h.color.b > .03)
            c = mix(c, float3(.035, .048, .041), smoothstep(.67, .74, patch));
        float sy = l.x * 48, sz = (l.z + .22 * l.y) * 64;
        float scale = cos(sy + 3.14 * fmod(abs(floor(sz / 3.14)), 2.)) * sin(sz);
        c *= .92 + .11 * scale;
        c += float3(.075, .071, .047) * pow(saturate(scale), 5.);
        spec = .39;
        gloss = 66;
    }
    if (m == 14)
        c *= .85 + .16 * sin(h.local.x * 45 + h.local.z * 8);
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
    float diffuse = max(dot(n, u.sun.xyz), 0.);
    float3 halfvec = normalize(v + u.sun.xyz);
    float3 lit = c * (u.ambient.xyz * (.65 + .35 * max(n.z, 0.)) + u.light.xyz * diffuse * shadowing);
    lit += spec * u.light.xyz * pow(saturate(dot(n, halfvec)), gloss) * shadowing;
    if (m == 22) {
        float3 rr = reflect(-v, n);
        float3 env = sky(rr, u);
        if (scene == 7) {
            float ridge = .34 + .18 * sin(5.4 * atan2(rr.x, rr.y)) + .07 * sin(14 * rr.x);
            env = mix(float3(.045, .095, .12), env, smoothstep(ridge - .04, ridge + .03, rr.z));
        }
        lit += env * (.22 + .50 * pow(1 - abs(dot(v, n)), 3.));
    }
    if (m == 4)
        lit = c * (1.95 + .32 * tex);
    if (m == 10) {
        float2 uv = (abs(n.x) > .6 ? p.yz : p.xz);
        float a = glassLead(uv * 8.4);
        float oxide = fb(uv * 9.3);
        lit = mix(float3(.012, .015, .017), c * (.80 + 1.55 * oxide), a);
        lit += c * .10 * pow(noise(uv * 45.), 3.);
    }
    if (m == 18)
        lit += c * .25 * pow(1 - saturate(dot(n, v)), 2.3);
    if (m == 7)
        lit += c * .10 * pow(1 - abs(dot(n, v)), 3.);
    if (m == 5) {
        if (u.lens.y > .5)
            discard_fragment();
        float2 uv = h.pos.xy / float2(mirror.get_width(), mirror.get_height());
        float2 w = float2(noise(xy * 5.), noise(xy * 8. + 5.)) - .5;
        float3 refl = mirror.sample(sm, uv + w * float2(.003, .006)).rgb;
        lit = c * (.23 + tex * .32) + refl * (.29 + .65 * pow(1 - abs(v.z), 2.)) * (.64 + .47 * tex);
    }
    if (m == 3) {
        float shift = sin(t * tau), cy = cos(t * tau);
        float rough = fb(xy * 2.75 + float2(shift, cy));
        float lace = fb(xy * 11. + rough * 4. + float2(cy, shift));
        n = normalize(n + float3(.17 * (rough - .5), .16 * (fb(xy * 3.6 + cy) - .5), 0));
        float3 rr = reflect(-v, n);
        float fres = .06 + .86 * pow(1 - saturate(dot(v, n)), 4.);
        float3 sea = mix(float3(.009, .058, .080), float3(.028, .23, .245), smoothstep(-.4, 1.35, p.z));
        lit = mix(sea * (.68 + .38 * rough), sky(rr, u) * 1.27, fres);
        float breaking = smoothstep(.51, 1.09, p.z + .6 * (rough - .45));
        float reef = exp(-abs(length((xy - float2(0, 6)) * float2(.82, 1)) - 8) * .66);
        float foam = smoothstep(.57, .75, rough * .54 + lace * .29 + breaking * .36 + reef * .31);
        lit = mix(lit, float3(.71, .80, .82) * (.71 + .32 * rough), foam);
        lit += pow(saturate(dot(rr, u.sun.xyz)), 85.) * u.light.xyz * .65;
    }
    if (m == 16) {
        float stir = fb(xy * 1.3 + float2(cos(t * tau), sin(t * tau)) * .38);
        float streak = caustic(xy * 1.75 + stir, t);
        float3 sn = normalize(
            float3(.29 * (stir - .5) + .13 * sin(p.x * 4.5 + t * tau), .21 * (fb(xy * 2.2 + stir) - .5), 1));
        float cosi = abs(dot(sn, v));
        float window = smoothstep(.62, .76, cosi);
        lit = mix(float3(.018, .11, .121) * (.59 + .75 * stir), float3(.35, .53, .41) * (.66 + .43 * stir),
                  window) +
              float3(.07, .10, .082) * streak;
    }
    if (scene == 8) {
        float shafts = caustic(xy * .81 + p.z * .25, t);
        if (m != 16)
            lit += c * float3(.37, .58, .33) * shafts * (.25 + .75 * max(n.z, 0.));
    }
    if (scene == 6) {
        float3 tint;
        float aperture = windowMask(p, u, tint);
        if (m == 11)
            lit += c * aperture * tint * (1.25 + 1.8 * max(n.z, 0.));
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
    float haze = 1 - exp(-z * u.ambient.w);
    lit = mix(lit, u.fog.xyz, haze);
    return float4(lit, z);
}
float3 aces(float3 x) { return saturate((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)); }
fragment float4 grade(Full f [[stage_in]], texture2d<float> film [[texture(0)]],
                      constant Uniforms &u [[buffer(1)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = f.uv;
    float4 center = film.sample(s, uv);
    float2 pixel = 1. / float2(film.get_width(), film.get_height());
    float coc = min(7., u.lens.x * abs(1 - u.fog.w / max(.12, center.w)));
    float3 c = center.rgb * .2;
    for (int i = 0; i < 8; i++) {
        float a = i * tau / 8.;
        float2 offset = float2(cos(a), sin(a));
        c += film.sample(s, uv + offset * coc * pixel).rgb * .1;
    }
    int scene = int(u.forward.w);
    float3 ray = direction(uv, u);
    float t = u.eye.w;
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
        float maxz = min(center.w, scene == 1 ? 60. : scene == 6 ? 55. : 23.);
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
    float ao = 0;
    float3 halation = 0;
    float radius = clamp(135. / max(center.w, 1.), 2.5, 15.);
    for (int k = 0; k < 8; k++) {
        float a = (k + .33) * tau / 8.;
        float2 dir = float2(cos(a), sin(a));
        float samplez = film.sample(s, uv + dir * radius * pixel).w;
        float gap = center.w - samplez;
        ao += smoothstep(.015, .26, gap) * (1 - smoothstep(.6, 2.3, gap));
        if (scene == 2 || scene == 6 || scene == 1) {
            float3 hot = film.sample(s, uv + dir * (3. + (k % 3) * 3.) * pixel).rgb;
            halation += max(float3(0), hot - .67);
        }
    }
    c = c * (1. - .33 * ao / 8.) + halation * .16 / 8.;
    c = pow(aces(c), float3(1. / 2.2));
    c += (hash(f.pos.xy + floor(t * 240.)) - .5) * (scene == 3 ? .012 : .006);
    return float4(c, 1);
}
