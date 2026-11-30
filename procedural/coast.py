"""Low waterline camera, a storm sea and a masonry light station."""

import math

import numpy as np
from geometry import TAU, Scene, transform


def build():
    s = Scene(
        1,
        16,
        (-0.55, 0.75, 0.23),
        (1.67, 1.42, 1.08),
        (0.113, 0.182, 0.267),
        (0.124, 0.169, 0.208),
        0.0048,
        (0, 6, 6, 33),
        1.02,
        0.6,
    )
    rng = s.rng
    # Dense wave geometry around the camera and cliff, wider spacing at the horizon.
    xx = np.r_[
        np.linspace(-180, -44, 36, endpoint=False),
        np.linspace(-44, 44, 210, endpoint=False),
        np.linspace(44, 180, 38),
    ]
    yy = np.r_[np.linspace(-42, 46, 218, endpoint=False), np.geomspace(46, 340, 72)]
    x, y = np.meshgrid(xx, yy)
    s.grid(x, y, 0 * x, "124751", 3)

    def stack(cx, cy, r, h, seed):
        gen = np.random.default_rng(seed)
        from geometry import quad_indices

        theta = np.linspace(0, TAU, 77)
        phase = gen.uniform(0, TAU, 6)
        outline = (
            1
            + 0.16 * np.sin(3 * theta + phase[0])
            + 0.085 * np.cos(5 * theta + phase[1])
            + 0.06 * np.cos(8 * theta + phase[2])
            + 0.026 * np.sin(17 * theta + phase[3])
        )
        rings = []
        for z in np.linspace(-0.18, 1, 27):
            bedding = z * 21 + 1.9 * np.cos(theta + phase[4]) + 0.34 * np.sin(4 * theta)
            shelf = 0.042 * np.tanh(2.7 * np.sin(bedding))
            cleft = 0.10 * np.exp(-6 * (np.sin(3 * theta + 0.39 * z + phase[5])) ** 2)
            radius = (
                r
                * outline
                * (
                    1.24
                    - 0.50 * z
                    + shelf
                    - cleft
                    - 0.13 * np.exp(-(((z - 0.03) / 0.11) ** 2))
                )
            )
            zz = h * (
                z
                + 0.095 * np.cos(2 * theta + phase[1])
                + 0.038 * np.sin(7 * theta + phase[2])
            )
            rings.append(
                np.stack(
                    (
                        cx + radius * np.cos(theta),
                        cy + 0.70 * radius * np.sin(theta),
                        zz,
                    ),
                    axis=-1,
                )
            )
        # Close the cap with the same jagged perimeter, allowing bedding to level toward the station.
        rim = rings[-1]
        for f in [0.80, 0.56, 0.32, 0.08, 0.001]:
            rings.append(
                np.stack(
                    (
                        cx + f * (rim[:, 0] - cx),
                        cy + f * (rim[:, 1] - cy),
                        h + f * (rim[:, 2] - h) + 0.028 * h * (1 - f),
                    ),
                    axis=-1,
                )
            )
        s.mesh(rings, quad_indices(len(rings), len(theta)), "4e514c", 1)

    stack(0, 6, 6.6, 6, 3)
    for i in range(18):
        a = rng.uniform(0, TAU)
        r = rng.uniform(5.7, 11)
        stack(
            r * math.cos(a),
            6 + r * 0.61 * math.sin(a),
            rng.uniform(0.8, 2.5),
            rng.uniform(0.7, 2.9),
            i + 11,
        )
    for i in range(5):
        stack(-58 + i * 12, 68 + i * 2, 10.4 - i, [2.1, 4.8, 1.6, 3.4, 1.7][i], 108 + i)
    for bottom, top, r1, r2, col in [
        (5.85, 6.44, 2.05, 1.95, "626765"),
        (6.4, 8.25, 1.58, 1.36, "baafa1"),
        (8.25, 9.12, 1.36, 1.25, "9e614c"),
        (9.12, 12.08, 1.25, 0.99, "d4c6a9"),
        (12.08, 12.4, 1.21, 1.29, "575446"),
        (12.4, 12.65, 1.44, 1.40, "6d6961"),
    ]:
        s.rod((0, 6, bottom), (0, 6, top), r1, col, 11, r2=r2, sides=60)
    for a in np.arange(20) * TAU / 20:
        x, y = 1.31 * np.cos(a), 6 + 1.31 * np.sin(a)
        s.rod((x, y, 12.63), (x, y, 13.15), 0.031, "827b6a", 2, sides=6)
    for radius, z in [(1.32, 13.16), (1.31, 12.88), (0.89, 14.84)]:
        pts = [
            (radius * np.cos(a), 6 + radius * np.sin(a), z)
            for a in np.linspace(0, TAU, 49)
        ]
        s.path(pts, 0.032, "7c7564", 2)
    for a in np.arange(12) * TAU / 12:
        x, y = 0.77 * np.cos(a), 6 + 0.77 * np.sin(a)
        s.rod((x, y, 12.63), (x, y, 14.79), 0.047, "574f42", 2)
    s.ell((0, 6, 14.13), (0.48, 0.48, 0.51), "ffd391", 4)
    for z in np.arange(13.72, 14.54, 0.085):
        s.rod((0, 6, z), (0, 6, z + 0.033), 0.52, "f4b95a", 4, sides=36)
    s.rod((0, 6, 14.82), (0, 6, 15.5), 1.15, "4b554f", 2, r2=0.11, sides=40)
    s.rod((0, 6, 15.48), (0, 6, 16.0), 0.075, "564c41", 2, r2=0.018)
    for z, rad in [(7, 1.5), (9.8, 1.18), (11.1, 1.08)]:
        s.box((0.12, 6 - rad, z), (0.29, 0.10, 0.57), "343c41")
    s.box((1.9, 6.8, 6.78), (2.35, 1.52, 1.42), "b9b09a", 11)
    s.box((1.9, 6.8, 7.53), (2.65, 1.74, 0.18), "595d57")
    # Windblown spindrift: deterministic groups of droplets erupt on the seaward shelf.
    for j in range(23):
        a = rng.uniform(0, TAU)
        r = rng.uniform(5.4, 7.7)
        x, y = r * math.cos(a), 6 + r * 0.65 * math.sin(a)
        ph = rng.random()
        height = rng.uniform(0.75, 3.5)

        def gust(t, x=x, y=y, ph=ph, height=height):
            q = (3 * t + ph) % 1
            size = max(0.002, math.sin(math.pi * q) ** 0.72)
            return transform(
                (x + q * 1.6, y + q * 0.32, 0.15 + 4 * height * q * (1 - q)),
                scale=(size, size, size),
            )

        group = s.group(gust)
        for _ in range(13):
            dx, dy, dz = rng.normal(size=3) * (0.47, 0.27, 0.31)
            sz = rng.uniform(0.027, 0.105)
            s.ell(
                (dx, dy, dz), (sz, sz, sz * 1.6), "a6bcc1", 21, group, sides=7, rings=4
            )

    def camera(t):
        a = TAU * t
        return (
            (
                -15 + 3.4 * math.sin(a),
                -26 + 1.8 * math.cos(a),
                2.29 + 0.38 * math.sin(2 * a),
            ),
            (-3.9, 7.4, 6.2),
            42,
            34,
        )

    s.camera = camera
    return s
