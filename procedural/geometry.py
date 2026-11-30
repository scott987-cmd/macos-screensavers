"""Indexed mesh construction and camera coordinates. World axes are east, north, up."""

import itertools
import math
from functools import cache

import numpy as np

TAU = math.tau
IDENTITY = np.eye(4)


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


@cache
def rgb(hexcode):
    c = np.array(list(bytes.fromhex(hexcode.lstrip("#")))) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def transform(pos=(0, 0, 0), angles=(0, 0, 0), scale=(1, 1, 1)):
    a, b, c = np.cos(angles)
    d, e, f = np.sin(angles)
    r = np.array(
        [
            [c * b, c * e * d - f * a, c * e * a + f * d],
            [f * b, f * e * d + c * a, f * e * a - c * d],
            [-e, b * d, b * a],
        ]
    )
    m = IDENTITY.copy()
    m[:3, :3] = r * np.asarray(scale)
    m[:3, 3] = pos
    return m


def quad_indices(rows, cols):
    a = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).ravel()
    return np.stack((a, a + 1, a + cols + 1, a, a + cols + 1, a + cols), axis=1).ravel()


def normals(p, idx):
    faces = idx.reshape(-1, 3)
    tri = p[faces]
    face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n = np.zeros_like(p, dtype=float)
    for j in range(3):
        np.add.at(n, faces[:, j], face)
    return unit(n)


@cache
def sphere_shape(rings, sides):
    a, b = np.meshgrid(
        np.linspace(-np.pi / 2, np.pi / 2, rings + 1),
        np.linspace(0, TAU, sides + 1),
        indexing="ij",
    )
    n = np.stack(
        (np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)), axis=-1
    ).reshape(-1, 3)
    return n, quad_indices(rings + 1, sides + 1), n


class Scene:
    def __init__(
        self,
        number,
        duration,
        sun,
        light,
        ambient,
        fog,
        density,
        shadow,
        exposure=1.15,
        dof=0,
    ):
        self.number = number
        self.duration = duration
        self.sun = unit(sun)
        self.light = light
        self.ambient = ambient
        self.fog = fog
        self.density = density
        self.shadow = shadow
        self.exposure = exposure
        self.dof = dof
        self.vertices = []
        self.indices = []
        self.vcount = 0
        self.groups = [(-1, None)]
        self.rng = np.random.default_rng(2145 + number)

    def group(self, fn, parent=0):
        self.groups.append((parent, fn))
        return len(self.groups) - 1

    def mesh(self, positions, indices, color, mat=0, group=0, normal=None, uv=None):
        p = np.asarray(positions, dtype=float).reshape(-1, 3)
        idx = np.asarray(indices, dtype=np.uint32).ravel()
        n = normals(p, idx) if normal is None else np.broadcast_to(normal, p.shape)
        col = rgb(color) if isinstance(color, str) else color
        a = np.zeros((len(p), 13), np.float32)
        a[:, :3] = p
        a[:, 3:6] = n
        a[:, 6:9] = col
        a[:, 9] = mat
        a[:, 10] = group
        if uv is not None:
            a[:, 11:13] = uv
        if not np.isfinite(a).all():
            raise ValueError("Non-finite position, normal or colour in scene mesh")
        self.vertices.append(a)
        self.indices.append(idx + self.vcount)
        self.vcount += len(p)

    def grid(self, x, y, z, col, mat=0, group=0):
        x, y, z = np.broadcast_arrays(x, y, z)
        p = np.stack((x, y, z), -1).reshape(-1, 3)
        self.mesh(p, quad_indices(*z.shape), col, mat, group)

    def ell(
        self, pos, radii, col, mat=0, group=0, angles=(0, 0, 0), sides=18, rings=10
    ):
        p, idx, n = sphere_shape(rings, sides)
        m = transform(pos, angles, radii)
        self.mesh(
            p @ m[:3, :3].T + m[:3, 3],
            idx,
            col,
            mat,
            group,
            unit((n / np.asarray(radii)) @ transform(angles=angles)[:3, :3].T),
        )

    def quad(self, a, b, c, d, col, mat=0, group=0):
        self.mesh([a, b, c, d], [0, 1, 2, 0, 2, 3], col, mat, group)

    def box(self, pos, size, col, mat=0, group=0, angles=(0, 0, 0)):
        p = np.array(
            [
                [-1, -1, -1],
                [1, -1, -1],
                [1, 1, -1],
                [-1, 1, -1],
                [-1, -1, 1],
                [1, -1, 1],
                [1, 1, 1],
                [-1, 1, 1],
            ]
        )
        faces = [
            [0, 3, 2, 1],
            [4, 5, 6, 7],
            [0, 1, 5, 4],
            [1, 2, 6, 5],
            [2, 3, 7, 6],
            [3, 0, 4, 7],
        ]
        m = transform(pos, angles, np.asarray(size) * 0.5)
        p = p @ m[:3, :3].T + m[:3, 3]
        q = p[faces].reshape(-1, 3)
        self.mesh(
            q,
            (np.arange(6)[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])).ravel(),
            col,
            mat,
            group,
            uv=np.tile([(0, 0), (1, 0), (1, 1), (0, 1)], (6, 1)),
        )

    def rod(self, a, b, r1, col, mat=0, group=0, r2=None, sides=10):
        a, b = np.asarray(a), np.asarray(b)
        axis = unit(b - a)
        u = unit(np.cross(axis, (0, 0, 1) if abs(axis[2]) < 0.94 else (0, 1, 0)))
        v = np.cross(axis, u)
        angle = np.arange(sides + 1) * TAU / sides
        ring = np.cos(angle)[:, None] * u + np.sin(angle)[:, None] * v
        r2 = r1 if r2 is None else r2
        p = np.vstack([a + r1 * ring, b + r2 * ring])
        idx = quad_indices(2, sides + 1)
        n = unit(ring + (r1 - r2) / max(np.linalg.norm(b - a), 0.0001) * axis)
        self.mesh(p, idx, col, mat, group, np.vstack([n, n]))
        for center, rad, norm in ((a, r1, -axis), (b, r2, axis)):
            if rad > 0:
                self.mesh(
                    np.vstack([center, center + ring * rad]),
                    np.stack(
                        (
                            np.zeros(sides, int),
                            np.arange(1, sides + 1),
                            np.arange(2, sides + 2),
                        ),
                        1,
                    ),
                    col,
                    mat,
                    group,
                    norm,
                )

    def path(self, points, r, col, mat=0, group=0, sides=7):
        for a, b in itertools.pairwise(points):
            self.rod(a, b, r, col, mat, group, sides=sides)

    def frame(self, t, aspect, aperture=(0.0, 0.0)):
        eye, target, fov, focus = self.camera(t)
        eye = np.asarray(eye)
        fwd = unit(np.asarray(target) - eye)
        right = unit(np.cross(fwd, (0, 0, 1)))
        up = np.cross(right, fwd)
        # Off-axis thin-lens projection keeps the focus plane fixed across lens samples.
        lens_radius = (0.027, 0.041, 0.057, 0.028, 0.011, 0.018, 0.045, 0.044)[
            self.number - 1
        ]
        dx, dy = np.asarray(aperture) * lens_radius
        eye = eye + dx * right + dy * up
        h = math.tan(math.radians(fov) * 0.5)
        buf = np.array(
            [
                [*eye, t],
                [*right, h * aspect],
                [*up, h],
                [*fwd, self.number],
                [*self.sun, self.duration],
                [*self.ambient, self.density],
                [*self.light, self.exposure],
                [*self.fog, focus],
                self.shadow(t) if callable(self.shadow) else self.shadow,
                [self.dof, 0, dx / focus, dy / focus],
            ],
            np.float32,
        )
        mats = [IDENTITY]
        for parent, fn in self.groups[1:]:
            mats.append(mats[parent] @ fn(t))
        return (
            buf.tobytes()
            + np.asarray(mats, dtype=np.float32).transpose(0, 2, 1).copy().tobytes()
        )
