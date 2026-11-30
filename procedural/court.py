"""High-speed courtside shot with ballistic flight, elastic flattening and clay ejecta."""

import numpy as np
from geometry import TAU, Scene, transform


def build():
    s = Scene(
        5,
        12,
        (-0.89, -0.21, 0.35),
        (2.82, 2.16, 1.51),
        (0.20, 0.188, 0.162),
        (0.12, 0.138, 0.126),
        0.021,
        (0, 2, 1, 10),
        1.12,
        5.2,
    )
    rng = s.rng
    s.box((0, 4, -0.10), (30, 41, 0.20), "b56a41", 8)
    for a, b, size in [
        (0, 0, (0.061, 25, 0.002)),
        (0, 5, (16, 0.055, 0.002)),
        (0, 10, (20, 0.048, 0.002)),
    ]:
        s.box((a, b, 0.004), size, "d5c8ad", 9)
    for j in range(7):
        yy = 9 + j * 0.9
        s.box((0, yy, 0.24 + j * 0.41), (30, 0.88, 0.45), "4b5550", 11)
        for k in range(28):
            x = (k - 14) * 0.88 + (j % 2) * 0.27
            s.box((x, yy, 0.67 + j * 0.41), (0.68, 0.56, 0.11), "4f655d", 17)
            s.box((x, yy + 0.22, 0.80 + j * 0.41), (0.67, 0.13, 0.33), "566b61", 17)
    s.box((0, 8.65, 0.74), (27, 0.16, 1.49), "334b44", 17)
    for x in [-6, 6]:
        s.rod((x, 6, 0), (x, 6, 1.07), 0.043, "474e47", 2)
    for x in np.arange(-6, 6.01, 0.16):
        s.rod(
            (x, 6, 0.03),
            (x, 6, 0.93 + 0.13 * (abs(x) / 6) ** 2),
            0.006,
            "414742",
            17,
            sides=3,
        )
    for z in np.arange(0.12, 0.96, 0.13):
        s.path(
            [(-6, 6, z + 0.11), (0, 6, z), (6, 6, z + 0.11)],
            0.007,
            "414742",
            17,
            sides=4,
        )
    s.path([(-6, 6, 1.04), (0, 6, 0.93), (6, 6, 1.04)], 0.021, "d8d3bd", 17)
    # Several metres of scuff marks and loose clay are modelled in the focused foreground.
    for j in range(530):
        x = rng.uniform(-3.5, 3.5)
        y = rng.uniform(-1.8, 3.5)
        r = rng.uniform(0.0028, 0.011)
        s.ell(
            (x, y, 0.006),
            (r * 1.3, r, r * 0.60),
            ["965238", "ce8551", "814832"][j % 3],
            8,
            sides=5,
            rings=3,
        )
    for j in range(42):
        x = rng.uniform(-2, 2)
        y = rng.uniform(-0.5, 2)
        s.path(
            [
                (x, y, 0.006),
                (x + 0.05, y + 0.012, 0.006),
                (x + 0.095, y + 0.018, 0.006),
            ],
            0.003,
            "d18b60",
            8,
            sides=3,
        )

    def ballpos(t):
        # Two physically scaled arcs per loop. At the near contact the lens resolves the felt.
        q = (t + 0.25) % 1
        horizontal = 1.35 * np.sin(q * TAU)
        u = (q * 2) % 1
        h = 0.0335 + 0.255 * 4 * u * (1 - u)
        return np.array((horizontal, 0.14 + 0.2 * np.cos(q * TAU), h))

    def ball(t):
        p = ballpos(t)
        compress = max(0, 1 - (p[2] - 0.0335) / 0.048)
        k = 1 - 0.23 * compress
        return transform(
            p,
            (TAU * 3 * t, -TAU * 4 * t, TAU * 2 * t),
            (0.0335 / np.sqrt(k), 0.0335 / np.sqrt(k), 0.0335 * k),
        )

    g = s.group(ball)
    s.ell((0, 0, 0), (1, 1, 1), "b7c83d", 18, g, sides=64, rings=36)
    pts = []
    for a in np.linspace(0, TAU, 145):
        lat = 0.64 * np.sin(2 * a)
        pts.append(
            (
                np.cos(a) * np.cos(lat) * 1.006,
                np.sin(a) * np.cos(lat) * 1.006,
                np.sin(lat) * 1.006,
            )
        )
    s.path(pts, 0.029, "e7dbc1", 9, g, sides=6)
    # Thin felt fibres break the outline, especially against the dark stand.
    for k in range(1150):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        end = d * rng.uniform(1.008, 1.029) + np.cross(d, [1.0, 0.0, 0.0]) * 0.016
        s.rod(d * 0.987, end, 0.006, "c9d34e", 18, g, r2=0.001, sides=3)
    for side in [-1, 1]:

        def step(t, side=side):
            a = t * TAU
            return transform(
                (
                    0.32 + 0.31 * np.sin(a) + side * 0.29,
                    1.48 + side * 0.18,
                    0.004 + 0.060 * max(0, side * np.sin(2 * a)) ** 2,
                ),
                (0, 0.14 * np.cos(2 * a + side), -0.17 + side * 0.21),
            )

        foot = s.group(step)
        # A lasted clay-court shoe: flared outsole, heel cup, mesh upper and lacing.
        from geometry import quad_indices

        outline = np.array(
            [
                [-0.147, 0.035, 0.071],
                [-0.125, 0.053, 0.118],
                [-0.09, 0.060, 0.128],
                [-0.04, 0.056, 0.104],
                [0.018, 0.060, 0.082],
                [0.075, 0.064, 0.065],
                [0.127, 0.055, 0.051],
                [0.154, 0.024, 0.040],
            ]
        )
        for low, high, material in [
            (0, 0.022, "a67652"),
            (0.014, 0.042, "d8cfb7"),
            (0.037, 0, "c5bfaa"),
        ]:
            vertices = []
            for xx, ww, hh in outline:
                top = hh if high == 0 else high
                for ang in np.linspace(0, TAU, 23):
                    vertices.append(
                        (
                            xx,
                            ww * np.cos(ang),
                            low + (top - low) * (0.5 + 0.50 * np.sin(ang)),
                        )
                    )
            s.mesh(vertices, quad_indices(len(outline), 23), material, 17, foot)
        for sd in [-1, 1]:
            s.path(
                [
                    (-0.129, sd * 0.042, 0.076),
                    (-0.081, sd * 0.059, 0.097),
                    (-0.015, sd * 0.057, 0.068),
                    (0.10, sd * 0.053, 0.047),
                ],
                0.005,
                "9d7f64",
                17,
                foot,
                sides=6,
            )
            for k in range(4):
                xx = -0.060 + 0.025 * k
                s.ell(
                    (xx, sd * 0.035, 0.106 - 0.009 * k),
                    (0.007, 0.004, 0.005),
                    "665c4f",
                    2,
                    foot,
                    sides=7,
                    rings=5,
                )
                s.rod(
                    (xx, sd * 0.035, 0.108 - 0.009 * k),
                    (xx + 0.022, -sd * 0.031, 0.105 - 0.009 * k),
                    0.0036,
                    "e6dfcb",
                    17,
                    foot,
                    sides=5,
                )
        for k in range(8):
            s.rod(
                (-0.12 + 0.032 * k, -0.045, 0.009),
                (-0.109 + 0.032 * k, 0.045, 0.009),
                0.0036,
                "9b7c60",
                17,
                foot,
                sides=5,
            )
        # Continuous ankle, Achilles, calf and knee silhouette as the shoe slides.
        profile = np.array(
            [
                (0.092, -0.077, 0.038, 0.038),
                (0.124, -0.078, 0.044, 0.041),
                (0.160, -0.082, 0.036, 0.035),
                (0.215, -0.093, 0.037, 0.034),
                (0.265, -0.105, 0.042, 0.038),
                (0.337, -0.116, 0.048, 0.043),
                (0.415, -0.143, 0.065, 0.058),
                (0.491, -0.156, 0.080, 0.067),
                (0.550, -0.166, 0.076, 0.060),
                (0.605, -0.162, 0.061, 0.052),
                (0.662, -0.148, 0.061, 0.057),
                (0.696, -0.140, 0.067, 0.059),
                (0.735, -0.145, 0.070, 0.067),
                (0.855, -0.118, 0.091, 0.081),
                (0.96, -0.09, 0.097, 0.089),
            ]
        )
        azimuth = np.linspace(0, TAU, 31)
        for lo, hi, tone in [(0.092, 0.246, "c7c5b4"), (0.246, 0.96, "ac7456")]:
            levels = np.linspace(lo, hi, 35)
            leg = []
            for h in levels:
                axis, fore, aft = [
                    np.interp(h, profile[:, 0], profile[:, k]) for k in (1, 2, 3)
                ]
                muscle = np.exp(-(((h - 0.465) / 0.103) ** 2))
                crest = (
                    0.009 * muscle * np.maximum(np.cos(azimuth + side * 0.6), 0) ** 3
                )
                knit = 0.0015 * np.cos(12 * azimuth) if h <= 0.246 else 0.0
                leg.extend(
                    zip(
                        axis + (fore + crest + knit) * np.cos(azimuth),
                        (aft + knit) * np.sin(azimuth) + side * 0.014 * muscle,
                        np.full_like(azimuth, h),
                    )
                )
            s.mesh(leg, quad_indices(len(levels), len(azimuth)), tone, 17, foot)
        s.rod((-0.11, 0, 0.84), (-0.09, 0, 1.09), 0.098, "e2dbc9", 17, foot, r2=0.105)

    def player(t):
        return transform((0.32 + 0.31 * np.sin(TAU * t), 1.48, 0.99), (0, -0.14, -0.12))

    torso = s.group(player)
    s.ell((-0.07, 0, 0.04), (0.23, 0.17, 0.17), "d0c5aa", 17, torso)
    s.ell((-0.062, 0.01, 0.32), (0.23, 0.16, 0.34), "596e69", 17, torso)
    s.ell((-0.075, 0, 0.79), (0.106, 0.093, 0.145), "a87557", 17, torso)
    s.ell((-0.079, 0.02, 0.885), (0.113, 0.099, 0.074), "514b3e", 17, torso)
    for sd in [-1, 1]:
        s.path(
            [(0.12, sd * 0.10, 0.54), (0.23, sd * 0.18, 0.36), (0.31, sd * 0.16, 0.17)],
            0.050,
            "b57d59",
            17,
            torso,
        )
    s.path(
        [(0.31, -0.16, 0.18), (0.44, -0.17, 0.025), (0.54, -0.17, -0.07)],
        0.022,
        "675c4a",
        2,
        torso,
    )
    loop = [
        (0.65 + 0.115 * np.cos(a), -0.17, -0.153 + 0.164 * np.sin(a))
        for a in np.linspace(0, TAU, 35)
    ]
    s.path(loop, 0.012, "535b51", 2, torso)
    for j in range(-5, 6):
        x = j * 0.019
        dz = 0.164 * np.sqrt(1 - (x / 0.115) ** 2)
        s.rod(
            (0.65 + x, -0.17, -0.153 - dz),
            (0.65 + x, -0.17, -0.153 + dz),
            0.0019,
            "a3987c",
            17,
            torso,
            sides=4,
        )
    for j in range(-7, 8):
        z = j * 0.020
        dx = 0.115 * np.sqrt(1 - (z / 0.164) ** 2)
        s.rod(
            (0.65 - dx, -0.17, -0.153 + z),
            (0.65 + dx, -0.17, -0.153 + z),
            0.0019,
            "a3987c",
            17,
            torso,
            sides=4,
        )
    # Ballistic grains are born near contact; smooth scale envelopes make each packet periodic.
    for i in range(96):
        ph = rng.uniform(0, 0.038)
        vx, vy = rng.normal(0, 0.23, 2)
        h = rng.uniform(0.018, 0.145)

        def eject(t, ph=ph, vx=vx, vy=vy, h=h):
            q = ((t + 0.25) * 2) % 1
            q = np.clip((q - ph) / 0.34, 0, 1)
            size = max(0.0001, np.sin(q * np.pi))
            yy = 0.14 + 0.2 * (1 if (t + 0.25) % 1 < 0.5 else -1)
            return transform(
                (vx * q, yy + vy * q, 0.006 + 4 * h * q * (1 - q)), scale=(size,) * 3
            )

        group = s.group(eject)
        r = rng.uniform(0.0014, 0.0044)
        s.ell(
            (0, 0, 0),
            (r, r * 0.81, r * 1.36),
            ["ce8552", "e19a60", "995a38"][i % 3],
            8,
            group,
            sides=5,
            rings=3,
        )

    def cam(t):
        p = ballpos(t)
        a = t * TAU
        return (
            (
                0.04 + p[0] * 0.77,
                -0.67 - 0.23 * np.sin(a) ** 2 + 0.08 * np.cos(a),
                0.136 + 0.075 * p[2],
            ),
            (p[0] * 0.98, p[1], 0.075 + 0.69 * p[2]),
            30,
            0.92,
        )

    s.camera = cam
    return s
