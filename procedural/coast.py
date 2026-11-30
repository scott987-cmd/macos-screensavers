"""Low waterline camera, a storm sea and a masonry light station."""

import math

import numpy as np
from geometry import TAU, Scene, transform


def build():
    s = Scene(
        1,
        16,
        (-0.54, 0.31, 0.67),
        (1.12, 1.14, 1.12),
        (0.30, 0.41, 0.55),
        (0.21, 0.27, 0.34),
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
        angle = np.linspace(0, TAU, 43)
        jitter = gen.uniform(-0.17, 0.17, 42)
        jitter = np.r_[jitter, jitter[0]]
        levels = np.array([-0.13, 0.06, 0.25, 0.48, 0.72, 0.86, 1.0]) * h
        vertices = []
        for j, z in enumerate(levels):
            radius = (
                r
                * np.array([1.34, 1.22, 1.13, 0.96, 0.87, 0.76, 0.58])[j]
                * (
                    1
                    + jitter
                    + 0.13 * np.sin(3 * angle + 0.4 * j)
                    + 0.07 * np.cos(7 * angle)
                )
            )
            zz = z + np.sin(4 * angle + j * 0.5) * 0.07 * h
            vertices.extend(
                zip(cx + radius * np.cos(angle), cy + 0.72 * radius * np.sin(angle), zz)
            )
        from geometry import quad_indices

        s.mesh(vertices, quad_indices(len(levels), len(angle)), "424a4a", 1)
        s.ell((cx, cy, h - 0.19), (r * 0.61, r * 0.45, 0.65), "454c45", 1)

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
        stack(-58 + i * 12, 68 + i * 2, 12 - i, 4 + i * 0.48, 108 + i)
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
