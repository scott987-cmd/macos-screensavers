"""Expedition camera crossing a glacial valley alongside a suspended gondola."""

import numpy as np
from geometry import TAU, Scene, rgb, transform


def relief(x, y):
    """Smooth deterministic noise for talus and the irregular glacial floor."""
    i, j = np.floor(x), np.floor(y)
    x, y = x - i, y - j
    x = x * x * (3 - 2 * x)
    y = y * y * (3 - 2 * y)

    def corner(i, j):
        h = np.sin(i * 127.1 + j * 311.7) * 43758.5453
        return 2 * (h - np.floor(h)) - 1

    lo = corner(i, j) * (1 - x) + corner(i + 1, j) * x
    hi = corner(i, j + 1) * (1 - x) + corner(i + 1, j + 1) * x
    return lo * (1 - y) + hi * y


def peaks(x, y):
    bank = 22 * (1 - np.exp(-((np.abs(x + 0.19 * y) / 25) ** 2)))
    z = -36 + bank + 0.050 * y
    for px, py, ht, sx, sy in [
        (-49, 60, 49, 27, 28),
        (52, 70, 71, 28, 27),
        (-23, 107, 77, 30, 29),
        (10, 119, 71, 29, 35),
        (66, 128, 86, 34, 34),
        (-84, 130, 74, 41, 40),
        (27, 155, 73, 33, 24),
        (-30, 16, 24, 12, 18),
    ]:
        a = np.arctan2((y - py) / sy, (x - px) / sx)
        q = np.sqrt(((x - px) / sx) ** 2 + ((y - py) / sy) ** 2) * (
            1 + 0.16 * np.sin(3 * a + px) + 0.08 * np.cos(5 * a + py)
        )
        z = np.maximum(z, -30 + 0.048 * y + ht * np.maximum(0, 1 - q / 1.43) ** 1.18)
    crags = (
        relief(0.15 * x, 0.17 * y)
        + 0.46 * relief(0.36 * x, 0.42 * y)
        + 0.19 * relief(0.88 * x, 0.91 * y)
    )
    shoulder = relief(0.038 * x, 0.044 * y)
    return z + crags * (1.3 + 0.036 * np.maximum(0, z + 18)) + 3.3 * shoulder


def build():
    s = Scene(
        7,
        20,
        (-0.76, -0.32, 0.70),
        (1.85, 1.67, 1.42),
        (0.26, 0.34, 0.50),
        (0.35, 0.49, 0.64),
        0.0042,
        (0, 26, 4, 74),
        1.04,
        0.6,
    )
    rng = s.rng
    x, y = np.meshgrid(np.linspace(-138, 150, 496), np.linspace(-74, 207, 490))
    z = peaks(x, y)
    col = rgb("494e53") * (0.92 + 0.26 * relief(x * 0.19, y * 0.19))[..., None]
    s.grid(x, y, z, col.reshape(-1, 3), 12)
    # The lateral moraine and a pale braided glacial stream are visible far below.
    yy = np.linspace(-54, 130, 180)
    xx = -0.19 * yy + 2.7 * np.sin(yy * 0.085)
    verts = []
    for vx, vy in zip(xx, yy):
        verts.extend(
            [
                (vx - 1.1, vy, peaks(vx - 1.1, vy) + 0.13),
                (vx + 1.1, vy, peaks(vx + 1.1, vy) + 0.13),
            ]
        )
    from geometry import quad_indices

    s.mesh(verts, quad_indices(len(yy), 2), "799a9c")
    for _ in range(235):
        xx = rng.uniform(-68, 58)
        yy = rng.uniform(-16, 78)
        zz = peaks(xx, yy)
        if zz > -12:
            continue
        h = rng.uniform(1.0, 2.85)
        for k in range(2):
            s.rod(
                (xx, yy, zz + k * h * 0.31),
                (xx, yy, zz + h * (0.77 + 0.23 * k)),
                h * (0.21 - 0.055 * k),
                "344b49",
                0,
                r2=0.012,
                sides=6,
            )

    def cable(x):
        return (x, 0.24 * x + 3, 8.0 + 0.0034 * x * x + 0.105 * x)

    coords = [cable(x) for x in np.linspace(-68, 66, 92)]
    for off in [-0.27, 0.27]:
        s.path([(x, y + off, z) for x, y, z in coords], 0.033, "545a5a", 2, sides=7)

    def travel(t):
        a = t * TAU
        x = 13.0 * np.sin(a - 0.22)
        xx, yy, zz = cable(x)
        return transform((xx, yy, zz), (0.028 * np.sin(a * 2), 0.03 * np.cos(a), 0.23))

    g = s.group(travel)
    for x in [-0.38, 0.38]:
        for y in [-0.25, 0.25]:
            s.ell((x, y, 0.07), (0.15, 0.085, 0.13), "3c4248", 2, g)
    s.box((0, 0, -0.05), (1.14, 0.65, 0.13), "707779", 2, g)
    s.path(
        [(0.34, 0, -0.05), (0.41, 0, -0.6), (-0.27, 0, -1.21), (-0.27, 0, -1.56)],
        0.115,
        "4d5358",
        2,
        g,
    )
    s.box((0, 0, -1.65), (2.75, 2.07, 0.24), "bfb9af", 2, g)
    s.box((0, 0, -3.11), (2.58, 1.93, 0.73), "bc352f", 2, g)
    for side in [-1, 1]:
        for x in [-0.92, 0, 0.92]:
            s.box((x, side * 0.95, -2.25), (0.83, 0.08, 0.99), "526e79", 22, g)
            s.box((x + 0.44, side * 0.99, -2.26), (0.058, 0.061, 1.08), "544b4b", 2, g)
        s.box((0, side * 0.99, -2.78), (2.62, 0.075, 0.13), "df5440", 2, g)
        for j, y in enumerate([-0.49, 0.49]):
            s.box((side * 1.27, y, -2.26), (0.08, 0.89, 0.98), "617784", 22, g)
        s.box((side * 1.31, 0, -2.24), (0.09, 0.06, 1.06), "a6a6a0", 2, g)
    s.box((0, 0, -3.51), (2.41, 1.81, 0.10), "434e54", 2, g)
    for side in [-1, 1]:
        for xx in [-1.27, -0.45, 0.45, 1.27]:
            s.box((xx, side * 1.005, -2.24), (0.039, 0.032, 0.98), "3b4549", 2, g)
        s.box((0, side * 1.014, -2.68), (2.53, 0.024, 0.028), "e5b498", 2, g)
        s.box((0, side * 1.018, -3.06), (2.53, 0.025, 0.042), "9c2625", 2, g)
        s.box((0.27, side * 1.025, -2.74), (0.16, 0.029, 0.029), "535757", 2, g)
        for xx in [-0.76, 0.31]:
            s.ell((xx, side * 0.995, -2.48), (0.114, 0.019, 0.19), "455256", 0, g)
            s.ell((xx, side * 0.998, -2.27), (0.078, 0.019, 0.084), "545550", 0, g)
    # A near granite spur sometimes grazes the left edge of the lens.
    x, y = np.meshgrid(np.linspace(-39, -13, 82), np.linspace(-28, 4, 95))
    z = (
        -15
        + 25 * np.exp(-(((x + 24) / 8) ** 2) - ((y + 12) / 11) ** 2)
        + 1.4 * np.sin(0.78 * x + 0.56 * y)
        + 0.65 * np.sin(1.75 * x - 0.86 * y)
    )
    s.grid(x, y, z, "525053", 12)
    s.camera = lambda t: (
        (
            -8 + 10.8 * np.sin(t * TAU - 0.43),
            -21 + 2.1 * np.cos(t * TAU),
            9.0 + 1.25 * np.sin(t * TAU),
        ),
        (4.0 + 9.5 * np.sin(t * TAU - 0.22), 15.8, 3.7),
        53,
        31,
    )
    return s
