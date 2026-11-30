"""A rib-vaulted stone nave with pointed arcades, leaded lancets and a rose window."""

import numpy as np
from geometry import TAU, Scene


def arch(u, rise):
    return rise * np.sqrt(np.maximum(0, 1 - ((np.abs(u) + 1) * 0.5) ** 2)) / 0.8660254


def build():
    s = Scene(
        6,
        24,
        (0.83, 0.30, 0.64),
        (1.60, 1.30, 0.92),
        (0.32, 0.365, 0.43),
        (0.045, 0.049, 0.054),
        0.007,
        (0, 14, 9, 37),
        1.12,
        0.75,
    )
    stone = "9b9282"
    edge = "b5aa96"
    dark = "726f67"
    glass = ["1b378a", "315a9d", "227877", "8a242c", "ab7534", "cba445", "5d2e70"]
    s.box((0, 13, -0.21), (24, 76, 0.42), "8b8479", 11)
    for j in range(-2, 8):
        yy = j * 6.0
        for side in [-1, 1]:
            x = side * 5.1
            s.rod((x, yy, 0), (x, yy, 0.39), 0.87, dark, 11, r2=0.83, sides=12)
            s.rod((x, yy, 0.39), (x, yy, 0.74), 0.73, edge, 11, r2=0.57, sides=16)
            s.rod((x, yy, 0.64), (x, yy, 8.58), 0.48, stone, 11, sides=24)
            for a in np.arange(7) * TAU / 7:
                dx, dy = 0.46 * np.cos(a), 0.46 * np.sin(a)
                s.rod(
                    (x + dx, yy + dy, 0.63),
                    (x + dx, yy + dy, 8.65),
                    0.17,
                    "a79e8e",
                    11,
                    sides=12,
                )
            for zz, r in [(1.0, 0.65), (8.25, 0.68), (8.43, 0.73), (8.62, 0.78)]:
                s.rod((x, yy, zz), (x, yy, zz + 0.12), r, edge, 11, sides=16)
            for a in np.arange(9) * TAU / 9:
                # Carved crockets curl out from the bell beneath the abacus.
                direction = np.array([np.cos(a), np.sin(a)])
                leaf = []
                for rad, z in [
                    (0.54, 7.91),
                    (0.61, 8.08),
                    (0.72, 8.24),
                    (0.74, 8.32),
                    (0.66, 8.37),
                ]:
                    point = np.array([x, yy]) + rad * direction
                    leaf.append((*point, z))
                s.path(leaf, 0.074, edge, 11, sides=7)
            if j < 7:
                # Arches parallel to the nave leave the aisles visible.
                for off, rad in [(0, 0.275), (-0.25, 0.10), (0.25, 0.10)]:
                    pts = [
                        (x + off, yy + 3 + 3 * u, 8.52 + arch(u, 4.6))
                        for u in np.linspace(-1, 1, 23)
                    ]
                    s.path(pts, rad, edge if off else stone, 11, sides=9)
                # Side aisle enclosure, with a real opening occupied by stained glass.
                outer = side * 8.9
                s.box((outer, yy + 3, 3.45), (0.7, 6.0, 6.9), "79786e", 11)
                s.box((outer, yy + 0.47, 9.47), (0.72, 0.94, 6.0), "888579", 11)
                s.box((outer, yy + 5.53, 9.47), (0.72, 0.94, 6.0), "888579", 11)
                for k in range(3):
                    cy = yy + 1.53 + 0.0 + k * 1.48
                    half = 0.64
                    xx = outer - side * 0.13
                    for row in range(8):
                        for col in range(3):
                            w = 0.40
                            h = 0.48
                            ly = cy + (col - 1) * 0.41
                            lz = 7.12 + row * 0.50
                            tone = glass[(row * row + col * 3 + j + k * 2) % len(glass)]
                            s.box((xx, ly, lz), (0.09, w, h), tone, 10)
                    for u1, u2 in zip(
                        np.linspace(-1, 1, 13)[:-1], np.linspace(-1, 1, 13)[1:]
                    ):
                        s.quad(
                            (xx, cy + u1 * half, 10.92),
                            (xx, cy + u2 * half, 10.92),
                            (xx, cy + u2 * half, 10.92 + arch(u2, 1.43)),
                            (xx, cy + u1 * half, 10.92 + arch(u1, 1.43)),
                            glass[(j + k + 2) % 7],
                            10,
                        )
                    for sign in [-1, 1]:
                        s.rod(
                            (xx - side * 0.09, cy + half * sign, 6.88),
                            (xx - side * 0.09, cy + half * sign, 10.96),
                            0.070,
                            edge,
                            11,
                            sides=8,
                        )
                    pts = [
                        (xx - side * 0.09, cy + u * half, 10.92 + arch(u, 1.43))
                        for u in np.linspace(-1, 1, 17)
                    ]
                    s.path(pts, 0.065, edge, 11)
                s.box((outer, yy + 3, 14.28), (0.7, 6.0, 3.61), dark, 11)
                # Cross-vault web sweeps to a higher central boss inside each bay.
                xx, vy = np.meshgrid(
                    np.linspace(-5.08, 5.08, 27), np.linspace(yy, yy + 6, 15)
                )
                zz = (
                    8.66
                    + arch(xx / 5.08, 7.36)
                    + 1.1 * np.sin((vy - yy) * np.pi / 6) * (1 - np.abs(xx) / 5.08)
                )
                if side == 1:
                    s.grid(xx, vy, zz, stone, 11)
                pts = [
                    (x * (1 - f), yy + 3 * f, 8.60 + arch(1 - f, 8.47))
                    for f in np.linspace(0, 1, 22)
                ]
                s.path(pts, 0.125, edge, 11)
                pts = [
                    (x * (1 - f), yy + 6 - 3 * f, 8.60 + arch(1 - f, 8.47))
                    for f in np.linspace(0, 1, 22)
                ]
                s.path(pts, 0.125, edge, 11)
        s.path(
            [(u * 5.1, yy, 8.61 + arch(u, 7.32)) for u in np.linspace(-1, 1, 40)],
            0.175,
            edge,
            11,
        )
    end = 43.1
    s.box((0, end + 0.29, 8.50), (18.4, 0.56, 17), "928a79", 11)

    def rose(y, cz, r):
        palette = ["314f9c", "ab3839", "437bb0", "cb9a48", "478ea4", "6953a1"]
        for j in range(5):
            for k in range(24):
                a = k * TAU / 24
                b = (k + 1) * TAU / 24
                inner = r * j / 5
                outer = r * (j + 1) / 5

                def at(rad, ang):
                    return (rad * np.cos(ang), y, cz + rad * np.sin(ang))

                s.quad(
                    at(inner, a),
                    at(outer, a),
                    at(outer, b),
                    at(inner, b),
                    palette[(k % 6 + 2 * j + (k % 2) * 2) % 6],
                    10,
                )
        for j in [1, 2, 3, 4, 5]:
            s.path(
                [
                    (r * j / 5 * np.cos(a), y - 0.055, cz + r * j / 5 * np.sin(a))
                    for a in np.linspace(0, TAU, 65)
                ],
                0.036 if j != 5 else 0.15,
                edge,
                11,
            )
        for k in range(12):
            a = k * TAU / 12
            s.rod(
                (0.52 * np.cos(a), y - 0.1, cz + 0.52 * np.sin(a)),
                (r * 0.96 * np.cos(a), y - 0.1, cz + r * 0.96 * np.sin(a)),
                0.047,
                edge,
                11,
            )

    rose(end - 0.15, 10.7, 3.01)
    for j in range(4):
        s.box(
            (0, 34 + j * 0.7, 0.095 + j * 0.10),
            (7.4 - j * 0.3, 1.40, 0.18 + j * 0.17),
            "a39a89",
            11,
        )
    for xx in [-2.27, 2.27]:
        for j in range(4):
            py = 21 + j * 3.1
            s.box((xx, py, 0.67), (2.8, 0.14, 0.58), "5b4734", 17)
            s.box((xx, py - 0.25, 0.42), (2.8, 0.57, 0.10), "72553c", 17)
            for side in [-1, 1]:
                s.box((xx + side * 1.08, py - 0.1, 0.23), (0.14, 0.41, 0.45), "5c493a")
    s.rod((0.68, 20, 0.03), (0.68, 20, 1.27), 0.205, "49413c", 17, r2=0.135)
    s.ell((0.68, 20, 1.48), (0.114, 0.124, 0.16), "796e5b")
    s.camera = lambda t: (
        (
            -3.79 + 0.93 * (1 - np.cos(TAU * t)),
            -6.7 + 2.7 * (1 - np.cos(TAU * t)),
            2.12 + 0.16 * np.sin(TAU * t),
        ),
        (1.0 + 1.17 * np.sin(TAU * t), 17.8, 7.65 + 0.47 * np.cos(TAU * t)),
        64,
        22,
    )
    return s
