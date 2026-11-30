"""High oblique aerial over asymmetrical dune slip faces and a walking caravan."""

import math

import numpy as np
from geometry import TAU, Scene, rgb, transform


def ridge(x):
    return 3.1 * np.sin(x * TAU / 48) + 1.14 * np.sin(2 * x * TAU / 48 + 0.6)


def height(x, y):
    q = (y - ridge(x)) / 28 + 0.29 * np.sin(y * 0.068) * np.sin(
        x * TAU / 48 + y * 0.035
    )
    # Unequal windward and lee slopes culminate in a narrow, rounded crest.
    f = np.mod(q + 0.58, 1.0)
    d = np.where(f < 0.58, (0.58 - f) / 0.58, (f - 0.58) / 0.42)
    lift = (
        8.8 + 1.6 * np.sin(TAU * x / 48 + 0.6) + 1.2 * np.sin(0.044 * y - TAU * x / 48)
    )
    return (
        lift * np.maximum(0, 1 - np.sqrt(d * d + 0.0007)) ** 1.45
        + 0.8 * np.sin(TAU * x / 48 + 0.041 * y)
        + 0.52 * np.sin(0.087 * y + TAU * x / 48)
    )


def build():
    s = Scene(
        4,
        20,
        (-0.86, -0.34, 0.24),
        (2.65, 1.34, 0.57),
        (0.24, 0.235, 0.32),
        (0.59, 0.42, 0.35),
        0.0029,
        (0, 7, 5, 52),
        1.12,
        0.3,
    )
    x, y = np.meshgrid(np.arange(-192, 241, 0.6), np.linspace(-130, 260, 645))
    z = height(x, y)
    color = rgb("c99060") * (0.94 + 0.065 * np.sin(x * TAU / 48 + y * 0.028))[..., None]
    s.grid(x, y, z, color.reshape(-1, 3), 6)
    for i in range(8):
        start = -10 + i * 2.72
        offs = i * 0.81

        def travel(t, start=start, offs=offs):
            t * TAU
            xx = start + 48 * t
            yy = ridge(xx) - 0.24 + 0.14 * np.sin(offs)
            return transform(
                (xx, yy, height(xx, yy) + 0.02),
                (0, 0, np.arctan((ridge(xx + 0.01) - ridge(xx - 0.01)) / 0.02)),
            )

        group = s.group(travel)
        fur = ["815235", "936844", "76513b", "aa7545"][i % 4]
        # A body with a raised hump, two knees per side and a recurved neck.
        s.ell((0, 0, 0.99), (0.65, 0.26, 0.32), fur, 17, group)
        s.ell(
            (-0.13, 0, 1.25), (0.32, 0.245, 0.34), fur, 17, group, angles=(0, -0.12, 0)
        )
        s.path(
            [(0.43, 0, 1.0), (0.68, 0, 1.07), (0.78, 0, 1.37), (0.9, 0, 1.58)],
            0.113,
            fur,
            17,
            group,
        )
        s.ell((0.99, 0, 1.57), (0.214, 0.113, 0.115), fur, 17, group)
        s.ell((1.11, 0, 1.53), (0.14, 0.096, 0.07), "634130", 17, group)
        for side in [-1, 1]:
            s.ell(
                (0.87, 0.074 * side, 1.67),
                (0.032, 0.034, 0.075),
                fur,
                17,
                group,
                angles=(0, -0.35, 0),
                sides=8,
                rings=5,
            )
            s.ell((1.01, 0.106 * side, 1.61), (0.024, 0.014, 0.02), "231d1c", 0, group)
            s.box(
                (-0.11, side * 0.254, 1.09),
                (0.39, 0.091, 0.24),
                ["84594a", "717263", "926244"][i % 3],
                17,
                group,
            )
            for j, xx in enumerate([-0.41, 0.34]):

                def leg(t, xx=xx, side=side, j=j, offs=offs):
                    swing = 0.22 * np.cos(
                        TAU * 4 * t + offs + (j + (side == 1)) * math.pi
                    )
                    return transform((xx, side * 0.17, 0.92), (0, swing, 0))

                g = s.group(leg, group)
                knee = (0.04 if j else -0.07, 0, -0.43)
                foot = (0.01 if j else -0.17, 0, -0.87)
                s.rod((0, 0, 0), knee, 0.074, fur, 17, g, r2=0.046)
                s.rod(knee, foot, 0.048, fur, 17, g, r2=0.033)
                s.ell(
                    (foot[0] + 0.035, 0, -0.874), (0.099, 0.052, 0.048), "50392f", 17, g
                )
        s.path(
            [(-0.55, 0, 1.03), (-0.69, 0.03, 0.79), (-0.68, 0.06, 0.54)],
            0.026,
            fur,
            17,
            group,
        )
        if i == 7:
            s.rod((1.05, 0, 1.52), (2.04, 0.04, 0.92), 0.012, "544834", 0, group)
            s.ell((2.12, 0.04, 1.17), (0.11, 0.11, 0.13), "69432d", 0, group)
            s.rod(
                (2.10, 0.05, 0.34),
                (2.1, 0.05, 1.06),
                0.17,
                "584f45",
                17,
                group,
                r2=0.11,
            )
            for k in [-1, 1]:
                s.rod(
                    (2.1, 0.05 + k * 0.06, 0.40),
                    (2.1 + k * 0.10, 0.05 + k * 0.045, 0.01),
                    0.047,
                    "544335",
                    17,
                    group,
                )

    def cam(t):
        a = t * TAU
        return (
            (
                48 * t - 15 + 5.3 * np.sin(a),
                -31 + 1.6 * np.cos(a),
                21.5 + 1.05 * np.cos(a),
            ),
            (48 * t + 2, 6.7, 7.0),
            42,
            42,
        )

    s.shadow = lambda t: (48 * t, 7, 5, 52)
    s.camera = cam
    return s
