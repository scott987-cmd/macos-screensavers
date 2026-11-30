"""Street-level rain noir with a built double-deck tram and planar reflections."""

import numpy as np
from geometry import TAU, Scene, transform


def build():
    s = Scene(
        2,
        18,
        (-0.24, -0.45, 0.78),
        (0.11, 0.17, 0.24),
        (0.052, 0.088, 0.120),
        (0.009, 0.023, 0.032),
        0.018,
        (0, 14, 5, 40),
        1.14,
        1.25,
    )
    rng = s.rng
    s.box((0, 24, -0.20), (45, 175, 0.4), "333940", 5)
    for xx in [-1.91, -0.57, 1.04, 2.38]:
        s.box((xx, 19, 0.014), (0.078, 154, 0.026), "858888", 2)
    windows = [
        "eeb778",
        "e4b381",
        "bfc9bd",
        "8bb0aa",
        "3f535a",
        "404953",
        "344351",
        "61666a",
    ]
    for side in [-1, 1]:
        for j in range(16):
            y = -20 + j * 5.6
            facade = side * (6.7 + rng.uniform(-0.4, 0.55))
            wall = facade + side * 1.8
            floors = rng.integers(4, 9)
            h = floors * 2.69 + 2.6
            shade = ["675f59", "746b62", "645f59", "746e62", "5d6466"][j % 5]
            s.box((wall, y, h / 2), (3.6, 5.5, h), shade, 20)
            s.box((facade - side * 0.12, y, 2.74), (0.46, 5.65, 0.31), "544f48", 1)
            # Downpipe elbows, damp sill and projecting canvas over asymmetric storefronts.
            pipe_x = facade - side * 0.25
            s.path(
                [
                    (pipe_x, y - 2.32, 0.14),
                    (pipe_x, y - 2.32, 2.65),
                    (pipe_x - side * 0.20, y - 2.32, 2.91),
                    (pipe_x - side * 0.20, y - 2.32, h - 0.18),
                ],
                0.053,
                "535d59",
                2,
            )
            if j % 3 != 1:
                inner = facade - side * 0.23
                lip = facade - side * (1.05 + 0.15 * (j % 3))
                s.quad(
                    (inner, y - 2.12, 3.15),
                    (inner, y + 0.70, 3.15),
                    (lip, y + 0.70, 2.80),
                    (lip, y - 2.12, 2.80),
                    ["64554b", "525d56", "705e52"][j % 3],
                    17,
                )
            for level in range(1, floors + 1):
                z = level * 2.64 + 1.42
                s.box(
                    (facade - side * 0.08, y, z - 0.92),
                    (0.27, 5.60, 0.11),
                    "817b70",
                    11,
                )
                for k in range(3):
                    wy = y + (k - 1) * 1.65
                    win = windows[rng.integers(0, len(windows))]
                    s.box((facade - side * 0.045, wy, z), (0.125, 1.04, 1.38), "352f30")
                    s.box(
                        (facade - side * 0.117, wy, z),
                        (0.04, 0.89, 1.18),
                        win,
                        28 if win in windows[:4] else 22,
                    )
                    s.box((facade - side * 0.142, wy, z), (0.04, 0.035, 1.19), "514a45")
                if level % 3 == 1:
                    s.box(
                        (facade - side * 0.28, y + 1.8, z - 0.60),
                        (0.55, 0.83, 0.45),
                        "5e6663",
                        2,
                    )
            for k in [-1, 1]:
                s.box(
                    (facade - side * 0.08, y + k * 1.25, 1.34),
                    (0.16, 2.05, 2.30),
                    "8e8d76",
                    22,
                )
                s.box(
                    (facade - side * 0.19, y + k * 1.25, 2.32),
                    (0.08, 1.83, 0.17),
                    "82d5cc" if (j + k) % 3 else "f4b462",
                    4,
                )
            if j % 3 == 1:
                s.box((facade - side * 0.66, y, 4.85), (1.25, 0.20, 2.24), "324044", 2)
                for k in range(4):
                    s.box(
                        (facade - side * 0.64, y - 0.112, 4.22 + k * 0.39),
                        (0.78, 0.027, 0.064),
                        "d58c62",
                        4,
                    )
            if j % 3 == 0:
                s.rod((side * 4.67, y, 0), (side * 4.67, y, 4.95), 0.072, "505856", 2)
                s.path(
                    [
                        (side * 4.67, y, 4.86),
                        (side * 4.44, y, 5.2),
                        (side * 3.74, y, 5.22),
                    ],
                    0.053,
                    "4b504e",
                    2,
                )
                s.ell((side * 3.7, y, 5.15), (0.23, 0.14, 0.09), "ffd59b", 4)
    for j in range(7):
        yy = -13 + j * 4.3
        s.box((-5.18, yy, 1.70), (0.44, 0.42, 3.40), "4e6566", 11)
        s.box((-5.18, yy, 3.20), (0.60, 0.60, 0.25), "607476", 11)
    s.box((-5.92, -0.2, 3.60), (2.25, 31, 0.30), "414a46", 11)
    for xx in [-1.2, 1.65]:
        s.rod((xx, -46, 5.6), (xx, 100, 5.6), 0.025, "323435", 2)
    for yy in np.arange(-16, 101, 9.0):
        s.path([(-6.0, yy, 6.5), (0, yy, 5.56), (6.5, yy, 6.5)], 0.025, "343837", 2)

    def tram(t):
        # Reset behind the camera at the near end. Far terminus is lost in the rain.
        phase = (0.34 - t) % 1
        return transform((1.70, -22 + 130 * phase, 0.02))

    car = s.group(tram)
    car_start = len(s.vertices)
    car_first = s.vcount
    paint = "315d53"
    gold = "c0a373"
    s.box((0, 0, 0.88), (2.11, 6.50, 0.87), paint, 2, car)
    s.box((0, 0, 2.34), (2.14, 6.48, 0.46), paint, 2, car)
    s.box((0, 0, 3.86), (2.17, 6.55, 0.29), "e0d4b6", 2, car)
    s.box((0, 0, 4.08), (2.22, 6.68, 0.16), "545a55", 2, car)
    for side in [-1, 1]:
        s.box((side * 1.03, 0, 2.64), (0.09, 6.38, 0.22), gold, 2, car)
        for y in np.linspace(-2.70, 2.70, 7):
            for z in [1.65, 3.18]:
                s.box((side * 1.015, y, z), (0.10, 0.72, 0.89), "b38b55", 28, car)
                s.box((side * 1.085, y - 0.39, z), (0.07, 0.075, 1.02), paint, 2, car)
                s.box((side * 1.075, y, z + 0.14), (0.04, 0.75, 0.051), gold, 2, car)
                if int((y + 3) * 10 + z) % 3:
                    s.ell(
                        (side * 1.079, y + 0.15, z - 0.32),
                        (0.025, 0.18, 0.14),
                        "5f5544",
                        0,
                        car,
                        sides=8,
                        rings=6,
                    )
                    s.ell(
                        (side * 1.081, y + 0.15, z - 0.13),
                        (0.019, 0.083, 0.101),
                        "696052",
                        0,
                        car,
                        sides=10,
                        rings=6,
                    )
        for y in [-2.21, 2.21]:
            s.rod(
                (side * 0.86, y, 0.40),
                (side * 1.11, y, 0.40),
                0.36,
                "363b3c",
                2,
                car,
                sides=18,
            )
    for sd in [-1, 1]:
        yy = sd * 3.25
        for z in [1.65, 3.18]:
            for xx in [-0.49, 0.49]:
                s.box(
                    (xx, yy, z),
                    (0.87, 0.085, 0.91),
                    "b7c3b9" if z < 2 else "d9b785",
                    22 if z < 2 else 28,
                    car,
                )
                s.box(
                    (xx, yy + sd * 0.053, z + 0.18), (0.87, 0.035, 0.047), gold, 2, car
                )
        s.box((0, yy + sd * 0.07, 3.83), (1.13, 0.08, 0.28), "3c422f", 2, car)
        for xx in [-0.56, 0.56]:
            s.ell(
                (xx, yy + sd * 0.08, 0.89),
                (0.116, 0.055, 0.116),
                "ffcc83" if sd < 0 else "d65439",
                4,
                car,
            )
        s.box((0, yy + sd * 0.06, 0.58), (1.73, 0.09, 0.09), "bab9a9", 2, car)
    s.path(
        [(0, -0.78, 4.18), (0, 0.67, 5.0), (0, -0.32, 5.56)], 0.043, "37393c", 2, car
    )
    # Route numerals, ventilation grilles, an impact bar and conductor's door.
    for offset in [-0.22, 0.07]:
        bars = [
            (-0.05, 0.084, 0.10, 0.016),
            (0.05, 0.04, 0.014, 0.088),
            (-0.05, 0, 0.10, 0.015),
            (-0.104, -0.042, 0.014, 0.084),
            (-0.05, -0.084, 0.10, 0.015),
        ]
        if offset > 0:
            bars += [(-0.104, 0.04, 0.014, 0.088), (0.05, -0.042, 0.014, 0.084)]
        for bx, bz, bw, bh in bars:
            s.box((offset + bx, -3.337, 3.83 + bz), (bw, 0.009, bh), "e7bc66", 4, car)
    for i in range(9):
        s.box((0, -3.32, 0.90 + i * 0.037), (0.44, 0.018, 0.012), "3c4744", 2, car)
    for row in [1.22, 2.24, 2.52, 3.70]:
        for sd in [-1, 1]:
            s.box((sd * 1.085, 0, row), (0.045, 6.5, 0.028), gold, 2, car)
    for xx in [-0.56, 0.56]:
        s.rod((xx, -3.28, 0.89), (xx, -3.33, 0.89), 0.146, "907e59", 2, car, sides=24)
    s.ell((-0.46, -3.303, 1.61), (0.18, 0.021, 0.22), "484b43", 0, car)
    s.box((0, -3.319, 1.18), (1.93, 0.054, 0.048), gold, 2, car)

    for side in [-1, 1]:
        for x in [-0.49, 0.49]:
            y = side * 3.325
            s.path(
                [
                    (x - 0.23, y, 1.28),
                    (x - 0.05, y + side * 0.013, 1.52),
                    (x + 0.19, y + side * 0.016, 1.80),
                ],
                0.012,
                "404442",
                2,
                car,
            )
        for y in [-2.2, 1.85]:
            s.path(
                [
                    (side * 1.09, y, 1.10),
                    (side * 1.14, y, 1.15),
                    (side * 1.14, y, 1.51),
                    (side * 1.09, y, 1.54),
                ],
                0.020,
                "a39071",
                2,
                car,
            )
    for y in [-1.82, 1.47]:
        s.ell((0, y, 4.17), (0.42, 0.35, 0.092), "777972", 2, car)
        for i in range(5):
            s.box(
                (0, y + (i - 2) * 0.085, 4.24), (0.48, 0.027, 0.020), "393f40", 2, car
            )

    def returning(t):
        return transform((-1.24, -22 + 130 * ((t + 0.16) % 1), 0.02), (0, 0, np.pi))

    car2 = s.group(returning)
    shift = s.vcount - car_first
    first = list(zip(s.vertices[car_start:], s.indices[car_start:]))
    for vertices, indices in first:
        v = vertices.copy()
        v[:, 10] = car2
        s.vertices.append(v)
        s.indices.append(indices + shift)
        s.vcount += len(v)
    # Fine slanting rain falls in independent phase bands.
    for j in range(9):

        def drops(t, j=j):
            return transform(
                (0.48 * ((t * 13 + j / 9) % 1), 0, -3.4 * ((t * 13 + j / 9) % 1))
            )

        g = s.group(drops)
        for i in range(46):
            x = rng.uniform(-5, 6)
            y = rng.uniform(-8, 30)
            z = rng.uniform(0.4, 11)
            s.rod((x, y, z), (x - 0.016, y, z + 0.17), 0.0051, "637a80", 2, g, sides=3)
    s.camera = lambda t: (
        (
            -3.98 + 0.80 * np.sin(TAU * t),
            -12 + 0.75 * np.cos(TAU * t),
            1.37 + 0.085 * np.sin(TAU * t),
        ),
        (0.82, 8.2, 2.25),
        46,
        17,
    )
    return s
