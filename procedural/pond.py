"""Submerged wide lens, swimming koi with flexible tails, floating pads and caustics."""

import math

import numpy as np
from geometry import TAU, Scene, quad_indices, transform


def fish(s, g, col):
    # Elliptical cross sections taper independently at the snout and the caudal peduncle.
    stations = [
        (-1.04, 0.064, 0.082),
        (-0.86, 0.104, 0.149),
        (-0.64, 0.17, 0.237),
        (-0.37, 0.221, 0.298),
        (-0.02, 0.253, 0.329),
        (0.27, 0.254, 0.305),
        (0.52, 0.225, 0.256),
        (0.72, 0.171, 0.201),
        (0.86, 0.126, 0.135),
        (0.94, 0.084, 0.067),
    ]
    xv = np.linspace(-1.04, 0.94, 52)
    X, R, H = np.array(stations).T
    ang = np.linspace(0, TAU, 46)
    x, a = np.meshgrid(xv, ang, indexing="ij")
    z = np.interp(x, X, H) * np.sin(a) - 0.04 * (x + 0.18) ** 2
    y = np.interp(x, X, R) * np.cos(a)
    pts = np.stack((x, y, z), -1).reshape(-1, 3)
    s.mesh(pts, quad_indices(len(xv), len(ang)), col, 13, g)
    s.ell((0.931, 0, -0.05), (0.044, 0.087, 0.068), "b99f78", 25, g, sides=24)
    s.ell((0.970, 0, -0.054), (0.008, 0.051, 0.026), "594f3a", 25, g, sides=20)

    def fin(root, tip, width, color):
        root, tip = np.array(root), np.array(tip)
        axis = tip - root
        side = np.array([1.0, 0, 0])
        side -= axis * axis[0] / np.dot(axis, axis)
        side /= np.linalg.norm(side)
        p = []
        for t in np.linspace(0, 1, 15):
            center = (
                (1 - t) * root + t * tip + np.array([-0.07 * np.sin(np.pi * t), 0, 0])
            )
            w = width * (0.012 + 0.988 * np.sin(np.pi * t) ** 0.73)
            p.extend([center + side * w, center + [0, 0.012, 0.004], center - side * w])
        s.mesh(p, quad_indices(15, 3), color, 14, g)
        for k in [-0.60, 0.0, 0.60]:
            pts = []
            for tt in np.linspace(0.06, 0.94, 7):
                p = (
                    root
                    + axis * tt
                    + side * k * width * np.sin(tt * np.pi)
                    + [-0.07 * np.sin(np.pi * tt), 0.018, 0.006]
                )
                pts.append(p)
            s.path(pts, 0.0057, "c2ae89", 14, g, sides=4)

    for sd in [-1, 1]:
        # The two halves share a narrow peduncle and a forked, swept trailing edge.
        fan = []
        for tt in np.linspace(0, 1, 15):
            for q in np.linspace(0, 1, 14):
                back = -1.31 - 0.31 * q + 0.10 * q * q
                xx = -0.96 + tt * (back + 0.96)
                zz = sd * (0.029 + 0.324 * tt**0.9) * q
                fan.append((xx, 0.016 * np.sin(q * 15 + tt * 2), zz))
        s.mesh(fan, quad_indices(15, 14), "ba986e", 14, g)
        for q in np.linspace(0.12, 0.95, 8):
            s.path(
                [
                    (
                        -0.96 + tt * (-0.35 - 0.31 * q + 0.10 * q * q),
                        0.018 * np.sin(q * 15 + tt * 2) + sd * 0.008,
                        sd * (0.029 + 0.324 * tt**0.9) * q,
                    )
                    for tt in np.linspace(0, 1, 7)
                ],
                0.004,
                "d4b890",
                14,
                g,
                sides=4,
            )
        fin((0.33, 0.184 * sd, -0.065), (-0.08, 0.58 * sd, -0.19), 0.132, "d8bc9a")
        fin((-0.36, 0.129 * sd, -0.15), (-0.61, 0.32 * sd, -0.25), 0.087, "c9b295")
        s.ell((0.656, 0.174 * sd, 0.078), (0.071, 0.034, 0.065), "ad9c68", 25, g)
        s.ell((0.673, 0.206 * sd, 0.084), (0.044, 0.022, 0.045), "242f29", 25, g)
        s.ell(
            (0.684, 0.230 * sd, 0.104),
            (0.010, 0.006, 0.011),
            "b9b79e",
            2,
            g,
            sides=10,
            rings=7,
        )
        s.path(
            [
                (0.89, 0.083 * sd, -0.062),
                (0.953, 0.133 * sd, -0.11),
                (0.977, 0.147 * sd, -0.163),
            ],
            0.010,
            "bdad86",
            25,
            g,
            sides=6,
        )
        s.path(
            [
                (0.47, 0.21 * sd, 0.13),
                (0.425, 0.237 * sd, 0.049),
                (0.437, 0.228 * sd, -0.05),
                (0.51, 0.199 * sd, -0.127),
            ],
            0.009,
            "ac8b72",
            25,
            g,
            sides=5,
        )
    fin((-0.22, 0, 0.19), (-0.50, 0.007, 0.47), 0.27, "c6ad90")


def build():
    s = Scene(
        8,
        18,
        (0.33, -0.19, 0.93),
        (1.34, 1.48, 1.08),
        (0.38, 0.66, 0.63),
        (0.026, 0.17, 0.17),
        0.097,
        (0, 2, -1.4, 12),
        1.12,
        2.2,
    )
    rng = s.rng
    x, y = np.meshgrid(np.linspace(-22, 22, 103), np.linspace(-12, 35, 91))
    z = -3.7 + 0.18 * np.sin(x * 0.6 + y * 0.27) + 0.07 * np.cos(x * 2.8 - y * 1.5)
    s.grid(x, y, z, "85795b", 15)
    x, y = np.meshgrid(np.linspace(-24, 24, 150), np.linspace(-18, 36, 160))
    s.grid(x, y, 0 * x, "538f82", 16)
    for j in range(240):
        x = rng.uniform(-13, 14)
        y = rng.uniform(-6, 23)
        r = rng.uniform(0.07, 0.68)
        z = -3.62 + 0.18 * np.sin(x * 0.6 + y * 0.27)
        s.ell(
            (x, y, z),
            (r * 1.23, r * 0.92, r * 0.54),
            ["766f58", "8a8267", "686b5a", "777c65"][j % 4],
            15,
            angles=(0, 0.12 * j, j),
            sides=12,
            rings=7,
        )
    for j in range(67):
        x = rng.uniform(-10, 11)
        y = rng.uniform(-3.4, 20)
        r = rng.uniform(0.28, 0.78)
        a = rng.uniform(0, TAU)
        if abs(x) < 2.1 and y < 5 and j % 3:
            continue
        s.path(
            [
                (x + 0.41, y - 0.29, -3.8),
                (x + 0.29, y - 0.16, -2.36),
                (x + 0.12, y - 0.05, -1.18),
                (x, y, -0.034),
            ],
            0.020,
            "63754a",
            19,
        )
        # A notched leaf, with a curved rim and raised veins visible against the surface.
        ring = np.linspace(a + 0.13, a + TAU - 0.14, 46)
        p = [(x, y, -0.051)]
        p += [
            (
                x + r * np.cos(v),
                y + r * 0.72 * np.sin(v),
                -0.095 + 0.026 * np.sin(4 * v),
            )
            for v in ring
        ]
        s.mesh(
            p,
            [(0, k, k + 1) for k in range(1, len(ring))],
            ["53703e", "71884b", "667a42"][j % 3],
            23,
        )
        for v in ring[::7]:
            s.rod(
                (x, y, -0.069),
                (x + 0.94 * r * np.cos(v), y + 0.68 * r * np.sin(v), -0.10),
                0.009,
                "748150",
                23,
                sides=4,
            )
    for i, (ox, oy, oz, rx, ry, sz, ph, col) in enumerate(
        [
            (0, 0.08, -1.32, 3.15, 0.82, 1.20, -0.45, "cc532e"),
            (-1.3, 2.7, -1.86, 2.67, 1.12, 0.79, 2.3, "d89e36"),
            (2.4, 3.6, -1.11, 1.78, 0.82, 0.72, 4.1, "99593f"),
            (-3.3, 5.7, -1.72, 2.05, 1.0, 0.72, 1.4, "bf7a42"),
            (1.2, 7.8, -2.1, 2.7, 0.96, 0.79, 4.6, "cb7750"),
            (-0.8, 12, -1.55, 2.8, 0.90, 0.67, 1.05, "be996a"),
        ]
    ):

        def swim(t, ox=ox, oy=oy, oz=oz, rx=rx, ry=ry, sz=sz, ph=ph):
            a = t * TAU + ph
            heading = math.atan2(-ry * np.sin(a), rx * np.cos(a))
            return transform(
                (ox + rx * np.sin(a), oy + ry * np.cos(a), oz + 0.16 * np.sin(2 * a)),
                (0.06 * np.cos(3 * a), -0.06 * np.cos(2 * a), heading),
                (sz,) * 3,
            )

        fish(s, s.group(swim), col)
    for i in range(75):
        x = rng.uniform(-6, 7)
        y = rng.uniform(-2, 13)
        z = rng.uniform(-3.4, -0.3)
        r = rng.uniform(0.005, 0.021)
        s.ell((x, y, z), (r, r, r * 1.1), "a6bb9e", 2, sides=6, rings=4)
    s.camera = lambda t: (
        (
            -0.4 + 0.57 * np.sin(t * TAU),
            -3.63 + 0.22 * np.cos(t * TAU),
            -1.78 + 0.10 * np.sin(t * TAU),
        ),
        (0.03 + 0.63 * np.sin(t * TAU), 2.4, -1.26),
        52,
        4.7,
    )
    return s
