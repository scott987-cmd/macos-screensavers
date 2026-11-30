"""Silver-gelatin wildlife shot, articulated cranes tracked above a reed marsh."""

import math

import numpy as np
from geometry import TAU, Scene, quad_indices, rgb, transform


def feather(s, a, b, width, col, g):
    a, b = np.array(a), np.array(b)
    v = b - a
    side = np.cross(v, [0, 0, 1])
    side /= max(0.0001, np.linalg.norm(side))
    vertices, uv = [], []
    for shaft in np.linspace(0, 1, 14):
        bow = np.sin(shaft * np.pi)
        center = a + v * shaft + np.array([-0.033 * bow, 0, 0.031 * bow])
        for vane in np.linspace(-1, 1, 5):
            width_at = width * (0.008 + 0.992 * bow**0.72) * (1 - 0.20 * vane)
            point = center + side * vane * width_at
            point[2] += 0.026 * bow * (1 - vane * vane) - 0.017 * shaft * vane
            vertices.append(point)
            uv.append((shaft, vane))
    s.mesh(vertices, quad_indices(14, 5), col, 27, g, uv=uv)


def plumage(s, root):
    # A single loft through breast, shoulders, neck and skull avoids joints in silhouette.
    profile = np.array(
        [
            (-0.76, 0, 0.016, 0.019),
            (-0.51, -0.010, 0.135, 0.135),
            (-0.19, 0.008, 0.21, 0.217),
            (0.13, 0.022, 0.215, 0.23),
            (0.38, 0.044, 0.17, 0.18),
            (0.53, 0.070, 0.116, 0.115),
            (0.76, 0.115, 0.087, 0.085),
            (1.01, 0.15, 0.069, 0.074),
            (1.24, 0.154, 0.063, 0.072),
            (1.34, 0.153, 0.078, 0.093),
            (1.43, 0.158, 0.095, 0.105),
            (1.52, 0.154, 0.080, 0.083),
            (1.59, 0.145, 0.042, 0.046),
        ]
    )
    xs = np.linspace(profile[0, 0], profile[-1, 0], 65)
    angle = np.linspace(0, TAU, 25)
    vertices, colors = [], []
    for x in xs:
        z, ry, rz = [np.interp(x, profile[:, 0], profile[:, j]) for j in (1, 2, 3)]
        vertices.extend(
            zip(np.full_like(angle, x), ry * np.cos(angle), z + rz * np.sin(angle))
        )
        dark = np.clip((x - 0.43) / 0.44, 0, 1) * np.clip((1.45 - x) / 0.18, 0, 1)
        cheek = np.clip(0.27 + 0.60 * np.sin(angle), 0, 1)
        colors.extend(rgb("d4d5c8") * (1 - (0.66 + 0.21 * cheek[:, None]) * dark))
    s.mesh(vertices, quad_indices(len(xs), len(angle)), colors, 7, root)
    for side_sign in [-1, 1]:
        for row in range(3):
            for j in range(6):
                x = 0.35 - j * 0.125 + 0.025 * (row % 2)
                spread = np.sqrt(max(0.05, 1 - ((x - 0.02) / 0.70) ** 2))
                y = side_sign * (0.105 + 0.045 * row) * spread
                z = (0.21 - 0.052 * row) * spread
                feather(
                    s,
                    (x, y, z),
                    (x - 0.25, y * 1.05, z - 0.044),
                    0.055,
                    ["c2c6bb", "cdd1c5", "bbc1b6"][(j + row) % 3],
                    root,
                )


def build():
    s = Scene(
        3,
        16,
        (-0.39, 0.85, 0.34),
        (2.05, 1.89, 1.63),
        (0.149, 0.171, 0.21),
        (0.35, 0.385, 0.42),
        0.014,
        (0, 6, 3, 29),
        0.94,
        4.2,
    )
    rng = s.rng
    for j, (dist, base) in enumerate([(23, 2.1), (42, 3.25), (65, 4.6), (95, 6.3)]):
        x, y = np.meshgrid(
            np.linspace(-100, 100, 165), np.linspace(dist, dist + 15, 16)
        )
        z = (
            base
            + 1.36 * np.sin(x * 0.104 + 0.42 * j)
            + 1.14 * np.sin(x * 0.19 + j)
            + 0.86 * np.sin(x * 0.048 + y * 0.12)
            - 0.11 * (y - dist)
        )
        s.grid(x, y, z, ["454a4b", "525655", "68706c", "757e79"][j], 1)
    x, y = np.meshgrid([-120.0, 120.0], [-70.0, 140.0])
    s.grid(x, y, 0 * x - 0.19, "556169")
    # Bundled reeds in three separated depth bands; the closest bank sweeps past the long lens.
    reedbank = s.group(lambda t: transform((-12 * t, 0, 0)))
    for lo, hi, n in [(-4.05, -2.5, 40), (0.8, 3.3, 52), (9, 15, 65)]:
        for i in range(n):
            seedx = rng.uniform(0, 12)
            yy = rng.uniform(lo, hi)
            ht = rng.uniform(0.90, 3.1)
            lean = rng.uniform(0.14, 0.56)
            tone = ["464849", "5a5852", "6e6960"][i % 3]
            for tile in range(-3, 4):
                xx = seedx + tile * 12
                stem = [
                    (xx, yy, 0),
                    (xx + 0.16 * lean, yy, ht * 0.47),
                    (xx + 0.60 * lean, yy + 0.014, ht * 0.83),
                    (xx + lean, yy + 0.02, ht),
                ]
                s.path(stem, 0.010, tone, 17, reedbank, sides=4)
                for k in range(5):
                    f = k / 5
                    s.ell(
                        (xx + lean + 0.13 * f, yy + 0.02, ht + 0.24 * f),
                        (0.038 * (1 - 0.47 * f), 0.027, 0.065),
                        tone,
                        17,
                        reedbank,
                        angles=(0, 0.38, 0),
                        sides=6,
                        rings=4,
                    )
                for side in [-1, 1]:
                    zz = ht * 0.38
                    s.mesh(
                        [
                            (xx + 0.14 * lean, yy, zz),
                            (xx + side * 0.23, yy, zz + 0.39),
                            (xx + side * 0.46, yy - 0.012, zz + 0.66),
                            (xx + side * 0.20, yy - 0.03, zz + 0.33),
                        ],
                        [0, 1, 3, 1, 2, 3],
                        tone,
                        17,
                        reedbank,
                    )
    # Marsh islands and willows break up the distant bank into soft silhouettes.
    for i in range(105):
        x = rng.uniform(-60, 66)
        y = rng.uniform(23, 40)
        z = 1.8 + 1.1 * np.sin(x * 0.10)
        s.ell(
            (x, y, z),
            (rng.uniform(0.8, 2.3), 1.1, rng.uniform(0.50, 1.55)),
            ["545b56", "687069", "58605c"][i % 3],
            7,
            sides=10,
            rings=6,
        )
    for bird, (ox, oy, oz, size) in enumerate(
        [(0, 0, 3.85, 1.0), (-3.55, 5.0, 4.04, 0.88), (4.2, 13, 4.87, 0.72)]
    ):
        ph = bird * 0.85

        def journey(t, ox=ox, oy=oy, oz=oz, size=size, ph=ph):
            a = t * TAU
            return transform(
                (
                    ox + 0.61 * np.sin(a),
                    oy + 0.40 * np.cos(a + ph),
                    oz + 0.14 * np.sin(6 * a + ph),
                ),
                (0.075 * np.sin(a + ph), 0.028 * np.cos(a * 6 + ph), 0.04 * np.cos(a)),
                (size,) * 3,
            )

        root = s.group(journey)
        plumage(s, root)
        for kk in range(8):
            f = kk / 7
            feather(
                s,
                (-0.13, 0.09 * (2 * f - 1), 0.11),
                (-0.93, 0.28 * (2 * f - 1), -0.123),
                0.081,
                "8f948d",
                root,
            )
        s.ell((1.44, 0, 0.228), (0.09, 0.074, 0.035), "7c4c46", 7, root)
        s.rod((1.55, 0, 0.14), (1.91, 0, 0.115), 0.054, "636461", 7, root, r2=0.003)
        for sd in [-1, 1]:
            s.ell((1.49, sd * 0.083, 0.17), (0.023, 0.014, 0.021), "262b2b", 0, root)
            s.path(
                [
                    (-0.40, sd * 0.093, -0.09),
                    (-0.93, sd * 0.102, -0.135),
                    (-1.37, sd * 0.111, -0.19),
                ],
                0.028,
                "414748",
                7,
                root,
            )
            for k in [-1, 1]:
                s.rod(
                    (-1.34, sd * 0.111, -0.19),
                    (-1.58, sd * 0.111 + k * 0.056, -0.20),
                    0.015,
                    "3a4142",
                    7,
                    root,
                    r2=0.004,
                )

            def flap(t, sd=sd, ph=ph):
                return transform(
                    (0.04, sd * 0.12, 0.06),
                    (sd * (0.16 + 0.50 * math.sin(6 * TAU * t + ph)), 0, 0),
                )

            wing = s.group(flap, root)

            leading = []
            for f in np.linspace(0, 1, 16):
                for u in np.linspace(0, 1, 10):
                    span = 0.99 * f
                    front = 0.25 - 0.16 * f + 0.11 * np.sin(np.pi * f)
                    leading.append(
                        (
                            front - (0.49 - 0.13 * f) * u,
                            sd * span,
                            0.075 * np.sin(np.pi * u) - 0.017 * f,
                        )
                    )
            s.mesh(leading, quad_indices(16, 10), "c3c8bf", 7, wing)
            for row in range(2):
                for k in range(11):
                    f = k / 11
                    feather(
                        s,
                        (0.19 - 0.07 * row, sd * 0.89 * f, 0.043),
                        (-0.06 - 0.14 * row, sd * (0.12 + 0.87 * f), 0.028),
                        0.080,
                        "c6cbc3" if (k + row) % 3 else "a8afa9",
                        wing,
                    )
            for k in range(13):
                f = k / 12
                feather(
                    s,
                    (0.24 - 0.06 * f, sd * 0.68 * f, 0),
                    (-0.49 + 0.16 * f, sd * (0.26 + 0.97 * f), -0.05),
                    0.135,
                    "ced1ca" if k % 3 else "bfc5c0",
                    wing,
                )

            def wrist(t, sd=sd, ph=ph):
                return transform(
                    (0.02, sd * 0.91, 0),
                    (sd * (0.27 * math.sin(6 * TAU * t + ph - 0.72) - 0.15), 0, 0),
                )

            wristg = s.group(wrist, wing)
            for k in range(10):
                f = k / 9
                feather(
                    s,
                    (0.14 - 0.26 * f, sd * 0.30 * f, 0),
                    (-0.26 - 0.59 * f, sd * (1.14 - 0.65 * f), -0.055 - 0.15 * f),
                    0.071,
                    ["393e3f", "474b4a", "545856"][k % 3],
                    wristg,
                )

    def cam(t):
        a = TAU * t
        return (
            (
                -4.7 + 0.77 * np.sin(a - 0.16),
                -10.6 + 0.28 * np.cos(a),
                3.59 + 0.14 * np.sin(a),
            ),
            (0.34 + 0.61 * np.sin(a), 1.0, 3.89),
            24,
            11.8,
        )

    s.camera = cam
    return s
