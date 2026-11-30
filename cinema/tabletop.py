"""Build and photograph two original mechanical miniatures in Blender Cycles.

blender -b --factory-startup -P cinema/tabletop.py -- BrassCalibre frames
Add --proof for a single JPEG. The 12-second animations close at frame 289.
"""

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

TAU = math.tau
sin, cos = math.sin, math.cos
parser = argparse.ArgumentParser()
parser.add_argument("scene", choices=["BrassCalibre", "VelvetGroove"])
parser.add_argument("out", type=Path)
parser.add_argument("--proof", action="store_true")
parser.add_argument(
    "--resume",
    action="store_true",
    help="Skip frames already rendered in the output directory",
)
parser.add_argument("--percent", type=int, default=100)
parser.add_argument("--samples", type=int, default=16)
parser.add_argument(
    "--gpu-denoise", action="store_true", help="Use a supported GPU denoiser"
)
parser.add_argument(
    "--cpu", action="store_true", help="Use CPU even if a Metal device is present"
)
parser.add_argument("--start", type=int, default=1)
parser.add_argument("--end", type=int, default=288)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
args.out = args.out.resolve()
args.out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "METAL"
    if not args.cpu and any(d.use for d in prefs.devices):
        scene.cycles.device = "GPU"
except (TypeError, RuntimeError):
    pass
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.denoising_use_gpu = args.gpu_denoise and not args.cpu
scene.cycles.max_bounces = 5
scene.render.use_persistent_data = True
scene.render.use_overwrite = not args.resume
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = args.percent
scene.render.fps = 24
if not 1 <= args.start <= args.end <= 288:
    parser.error("Frame range must be within 1 to 288")
scene.frame_start, scene.frame_end = args.start, args.end
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Studio ambient")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
    0.25,
    0.31,
    0.42,
    1,
)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.12


def mat(name, rgb, metal=0, rough=0.35, texture=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*rgb, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if texture:
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = texture
        noise.inputs["Detail"].default_value = 2
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.13
        bump.inputs["Distance"].default_value = 0.0009
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return m


def coat(obj, m, bevel=0, smooth=False):
    obj.data.materials.append(m)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    if bevel:
        mod = obj.modifiers.new("Edge glints", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod = obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
    return obj


def mesh(name, verts, faces, material, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return coat(obj, material, bevel)


def box(name, xyz, size, m, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return coat(o, m, bevel)


def disc(name, x, y, z, r, h, m, bevel=0.008):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=r, depth=h, location=(x, y, z)
    )
    o = bpy.context.object
    o.name = name
    return coat(o, m, bevel, True)


def ball(name, xyz, size, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=16, location=xyz)
    o = bpy.context.object
    o.name = name
    o.scale = size
    return coat(o, m, smooth=True)


def tube(name, points, r, m):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for pt, vec in zip(spline.points, points):
        pt.co = (*vec, 1)
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.data.materials.append(m)
    return obj


def rod(name, start, end, r, m):
    a, b = Vector(start), Vector(end)
    mid = (a + b) / 2
    o = disc(name, *mid, r, (b - a).length, m, r * 0.15)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


def orbit_ring(name, x, y, z, r, t, m):
    return tube(
        name,
        [
            (x + r * cos(i * TAU / 180), y + r * sin(i * TAU / 180), z)
            for i in range(181)
        ],
        t,
        m,
    )


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(name, loc, energy, color, width, height, target):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.energy = energy
    data.color = color
    data.size = width
    data.size_y = height
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    o.location = loc
    aim(o, target)


def empty(name, loc):
    o = bpy.data.objects.new(name, None)
    scene.collection.objects.link(o)
    o.location = loc
    return o


def attach(o, parent):
    o.parent = parent
    return o


def text_object(label, loc, size, m, align="CENTER"):
    c = bpy.data.curves.new(label, "FONT")
    c.body = label
    c.align_x = align
    c.size = size
    c.extrude = 0.0003
    o = bpy.data.objects.new(label, c)
    scene.collection.objects.link(o)
    o.location = loc
    o.data.materials.append(m)
    return o


gold = mat("Satin gold", (0.83, 0.46, 0.14), 0.89, 0.26, 240)
rim = mat("Polished chamfer", (0.82, 0.66, 0.40), 0.94, 0.16)
steel = mat("Hardened steel", (0.32, 0.39, 0.46), 0.92, 0.22, 300)
silver = mat("Nickel silver", (0.57, 0.60, 0.58), 0.86, 0.29, 185)
blued = mat("Blued screws", (0.036, 0.073, 0.12), 0.86, 0.24)
base = mat("Anthracite", (0.023, 0.033, 0.042), 0.75, 0.34, 185)
ruby = mat("Synthetic ruby", (0.30, 0.006, 0.036), 0.29, 0.16)
ruby.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.65
camera_data = bpy.data.cameras.new("Film gate")
cam = bpy.data.objects.new("Camera", camera_data)
scene.collection.objects.link(cam)
scene.camera = cam
camera_data.dof.use_dof = True
camera_data.dof.aperture_blades = 9
rotors = []


def wheel(name, location, n, phase, speed):
    # Rings carry modeled teeth and bevels on both flanks. Pitch radius scales with tooth count.
    r = n * 0.036
    rotor = empty(name, location)
    contour = []
    for i in range(n):
        for frac, delta in [
            (-0.5, -0.029),
            (-0.32, -0.029),
            (-0.18, 0.034),
            (0.15, 0.034),
            (0.31, -0.029),
        ]:
            a = TAU * (i + frac) / n
            contour.append(((r + delta) * cos(a), (r + delta) * sin(a), a))
    v = []
    f = []
    for x, y, a in contour:
        v.extend(
            [
                (x, y, -0.038),
                (x, y, 0.038),
                ((r - 0.105) * cos(a), (r - 0.105) * sin(a), 0.038),
                ((r - 0.105) * cos(a), (r - 0.105) * sin(a), -0.038),
            ]
        )
    for j in range(len(contour)):
        for k in range(4):
            i = j * 4
            h = (j + 1) % len(contour) * 4
            f.append((i + k, h + k, h + (k + 1) % 4, i + (k + 1) % 4))
    attach(mesh("Toothed rim", v, f, gold, 0.007), rotor)
    spokes = 4 if n == 16 else 6
    for i in range(spokes):
        a = i * TAU / spokes
        spoke = box(
            "Radial spoke",
            ((r * 0.52) * cos(a), (r * 0.52) * sin(a), 0),
            (r * 0.90, 0.068, 0.059),
            gold,
            0.014,
        )
        spoke.rotation_euler.z = a
        attach(spoke, rotor)
    for edge in [r - 0.095, r - 0.082, r - 0.036]:
        attach(orbit_ring("Rim tool marks", 0, 0, 0.039, edge, 0.0025, rim), rotor)
    for i in range(spokes):
        a = i * TAU / spokes
        for d in [0.49, 0.69]:
            attach(
                disc(
                    "Spoke oil recess",
                    d * r * cos(a),
                    d * r * sin(a),
                    0.033,
                    0.012,
                    0.004,
                    blued,
                    0.001,
                ),
                rotor,
            )
    for rad, height, z, material in [
        (0.21, 0.095, 0.005, gold),
        (0.115, 0.18, 0.022, steel),
        (0.079, 0.035, 0.123, rim),
    ]:
        attach(disc("Arbor", 0, 0, z, rad, height, material), rotor)
    rotors.append((rotor, phase, speed))
    return rotor


def jewel(x, y, z):
    disc("Gold jewel setting", x, y, z, 0.117, 0.046, rim)
    ball("Polished ruby bearing", (x, y, z + 0.036), (0.086, 0.086, 0.032), ruby)
    ball("Steel pivot", (x, y, z + 0.061), (0.025, 0.025, 0.012), steel)


def screw(x, y, z, r=0.096):
    disc("Screw head", x, y, z, r, 0.047, blued)
    o = box("Screw slot", (x, y, z + 0.024), (r * 1.52, 0.016, 0.005), base, 0.002)
    o.rotation_euler.z = 0.43


def watch():
    ruthenium = mat("Brushed ruthenium", (0.082, 0.096, 0.106), 0.86, 0.32, 380)
    bronze = mat("Smoked bronze", (0.30, 0.15, 0.062), 0.85, 0.33, 420)
    etch = mat("Dark engraving", (0.036, 0.030, 0.026), 0.58, 0.47)
    disc("Movement plate", 0, 0, -0.54, 3.65, 0.28, ruthenium, 0.055)
    # Lower barrel and winding train remain visible through the wheel spokes.
    for x, y, r in [
        (-1.19, 0.12, 0.87),
        (0.87, 0.24, 0.57),
        (-0.17, 0.80, 0.49),
        (-1.12, -1.26, 0.40),
        (1.8, 0.71, 0.39),
    ]:
        disc("Sunburst barrel", x, y, -0.267, r, 0.19, bronze)
        for i in range(11):
            orbit_ring(
                "Turned barrel finish",
                x,
                y,
                -0.167,
                r * (0.35 + 0.056 * i),
                0.003,
                steel if i % 3 else rim,
            )
        for i in range(26):
            a = i * TAU / 26
            rod(
                "Ratchet flute",
                (x + r * 0.88 * cos(a), y + r * 0.88 * sin(a), -0.161),
                (x + r * 0.98 * cos(a + 0.037), y + r * 0.98 * sin(a + 0.037), -0.161),
                0.009,
                rim,
            )
        screw(x, y, -0.145, 0.09)
        for i in range(3):
            a = i * TAU / 3 + 0.23
            disc(
                "Service bore",
                x + r * 0.59 * cos(a),
                y + r * 0.59 * sin(a),
                -0.162,
                0.041,
                0.008,
                base,
            )
    for x, y in [
        (-2, -0.61),
        (-0.12, -0.59),
        (0.88, 0.96),
        (1.63, -0.38),
        (-1.93, 0.8),
    ]:
        disc("Bushing surround", x, y, -0.358, 0.16, 0.07, bronze)
        screw(x, y, -0.298, 0.079)

    for i in range(14):
        orbit_ring("Lathe marks", 0, 0, -0.395, 2.62 + i * 0.049, 0.0022, steel)
    for i in range(15):
        a = i * TAU / 15
        screw(3.22 * cos(a), 3.22 * sin(a), -0.372, 0.074)
    specs = [(-1.27, -0.18, 35), (0.67, 0.18, 20), (1.23, 1.36, 16)]
    # Set adjacent tooth/gap phases from the line joining their centres.
    phase = 0
    last = None
    for i, (x, y, n) in enumerate(specs):
        if last:
            lx, ly, ln = last
            t = math.atan2(y - ly, x - lx)
            phase = (((t - phase) * ln + (t + math.pi) * n) / TAU - 0.5) % 1 * TAU / n
        wheel("Wheel " + str(n), (x, y, 0.01), n, phase, [4, -7, 8.75][i])
        jewel(x, y, 0.136)
        last = (x, y, n)
    for x, y, angle, l in [
        (-1.62, 1.19, 0.38, 2.2),
        (0.98, -1.33, -0.15, 2.1),
        (2.27, 0.15, 1.34, 1.15),
        (-2.61, 0.62, 1.1, 1.35),
    ]:
        o = box("Bridge", (x, y, 0.135), (l, 0.41, 0.19), silver, 0.084)
        o.rotation_euler.z = angle
        for side in [-1, 1]:
            xx = x + side * 0.36 * l * cos(angle)
            yy = y + side * 0.36 * l * sin(angle)
            screw(xx, yy, 0.252)
        for j in range(4):
            offset = (j - 1.5) * 0.052
            p = [
                (
                    x + v * l * cos(angle) - offset * sin(angle),
                    y + v * l * sin(angle) + offset * cos(angle),
                    0.232,
                )
                for v in [-0.30, 0.3]
            ]
            tube("Fine bridge finish", p, 0.0023, steel)
    label = text_object("CAL. 035   /   TRAIN III", (-1.46, 1.20, 0.236), 0.056, etch)
    label.rotation_euler.z = 0.38
    bx, by = -0.17, 1.77
    balance = empty("Oscillating balance", (bx, by, 0.34))
    attach(orbit_ring("Balance rim", 0, 0, 0, 0.68, 0.046, rim), balance)
    for i in range(3):
        a = i * TAU / 3
        attach(
            rod(
                "Balance arm", (0, 0, 0), (0.66 * cos(a), 0.66 * sin(a), 0), 0.027, gold
            ),
            balance,
        )
    for i in range(14):
        a = i * TAU / 14
        attach(
            disc(
                "Poising screw",
                0.665 * cos(a),
                0.665 * sin(a),
                0.037,
                0.024,
                0.025,
                blued,
            ),
            balance,
        )
    pts = []
    for i in range(220):
        a = i * TAU / 42
        r = 0.052 + 0.012 * a
        pts.append((r * cos(a), r * sin(a), 0.054))
    attach(tube("Hairspring", pts, 0.009, blued), balance)
    jewel(bx, by, 0.41)
    light(
        "Long gold reflection", (-2, -1, 4.4), 260, (1, 0.79, 0.50), 4.5, 0.8, (0, 0, 0)
    )
    light(
        "Cool studio panel", (1.3, 2.0, 3.0), 125, (0.61, 0.80, 1), 3.3, 1.9, (0, 0, 0)
    )
    light("Grazing strip", (3.1, -1.5, 1.0), 145, (1, 0.89, 0.72), 2.7, 0.32, (0, 0, 0))
    camera_data.lens = 61
    camera_data.dof.aperture_fstop = 0.84

    def pose(t):
        a = t * TAU
        for obj, off, rate in rotors:
            obj.rotation_euler.z = off + a * rate
        balance.rotation_euler.z = 0.62 * sin(15 * a)
        cam.location = (
            1.63 + 0.32 * sin(a),
            -4.67 + 0.16 * cos(a),
            3.34 + 0.22 * cos(a),
        )
        target = (-0.12 + 0.18 * sin(a), 0.34 + 0.09 * cos(a), 0.055)
        aim(cam, target)
        camera_data.dof.focus_distance = (
            Vector((0.02 + 0.55 * cos(a), 0.06 + 0.30 * cos(a), 0.09)) - cam.location
        ).length

    return pose


def turntable():
    lacquer = mat("Black vinyl", (0.014, 0.011, 0.020), 0.36, 0.22)
    shell = mat("Burgundy enamel", (0.16, 0.009, 0.018), 0.29, 0.21)
    paper = mat("Printed merlot label", (0.25, 0.025, 0.043), 0.0, 0.60, 160)
    ink = mat("Buff ink", (0.86, 0.65, 0.39), 0, 0.51)
    wood = mat("Oiled walnut", (0.16, 0.061, 0.033), 0.02, 0.32, 80)
    black = mat("Black rubber", (0.018, 0.023, 0.026), 0.07, 0.57)
    cx, cy = -0.43, 0.13
    box("Walnut plinth", (0, 0, -0.42), (6.33, 5.17, 0.67), wood, 0.13)
    box("Recessed top plate", (0, 0, -0.095), (6.10, 4.98, 0.12), base, 0.085)
    disc("Die-cast platter", cx, cy, 0.055, 2.24, 0.18, silver)
    for i in range(4):
        orbit_ring("Platter band", cx, cy, 0.008 + i * 0.029, 2.24, 0.011, blued)
    disc("Platter mat", cx, cy, 0.165, 2.22, 0.045, black)
    record = empty("Record spindle axis", (cx, cy, 0.217))
    attach(disc("Record", 0, 0, 0, 2.20, 0.049, lacquer, 0.009), record)
    tree = lacquer.node_tree
    bs = tree.nodes.get("Principled BSDF")
    wave = tree.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 82
    coord = tree.nodes.new("ShaderNodeTexCoord")
    tree.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0017
    bump.inputs["Strength"].default_value = 0.23
    tree.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Anisotropic"].default_value = 0.66
    # Microscopic concentric groove walls catch the moving strips at grazing angles.
    verts = []
    faces = []
    steps = 384
    for band in range(212):
        radius = 0.691 + band * 0.00698
        for offset, z in [(0, 0.0251), (0.0024, 0.0261), (0.0042, 0.0251)]:
            for j in range(steps):
                angle = j * TAU / steps
                verts.append(
                    ((radius + offset) * cos(angle), (radius + offset) * sin(angle), z)
                )
        for row in range(2):
            k = (band * 3 + row) * steps
            for j in range(steps):
                jj = (j + 1) % steps
                faces.append((k + j, k + jj, k + steps + jj, k + steps + j))
    attach(mesh("Modulated groove walls", verts, faces, lacquer), record)
    for r in [0.77, 1.00, 1.32, 1.61, 1.91, 2.16]:
        attach(orbit_ring("Track gap", 0, 0, 0.025, r, 0.0035, black), record)
    attach(disc("Centre label", 0, 0, 0.027, 0.673, 0.007, paper, 0.002), record)
    for r in [0.602, 0.615, 0.624, 0.18]:
        attach(orbit_ring("Pressed label detail", 0, 0, 0.032, r, 0.002, ink), record)
    for label, y, size in [
        ("NOCTURNE", 0.26, 0.106),
        ("STEREO   /   45 RPM", 0.17, 0.044),
        ("SIDE   B", -0.27, 0.057),
    ]:
        attach(text_object(label, (0, y, 0.032), size, ink), record)
    disc("Spindle", cx, cy, 0.27, 0.036, 0.115, steel)
    rnd = random.Random(431)
    for _ in range(32):
        a = rnd.random() * TAU
        r = rnd.uniform(0.70, 2.17)
        x, y = r * cos(a), r * sin(a)
        attach(
            tube(
                "Paper fibre",
                [
                    (x, y, 0.027),
                    (x + 0.004, y + 0.002, 0.027),
                    (x + 0.010, y + 0.009, 0.028),
                ],
                0.0007,
                silver,
            ),
            record,
        )
    px, py = 2.08, 1.36
    disc("Tonearm mount", px, py, 0.12, 0.40, 0.25, black)
    disc("Gimbal tower", px, py, 0.39, 0.225, 0.42, steel)
    ball("Gimbal housing", (px, py, 0.59), (0.28, 0.22, 0.19), silver)
    arm = [
        (2.26, 1.94, 0.62),
        (2.08, 1.36, 0.61),
        (1.90, 0.78, 0.595),
        (1.80, 0.36, 0.56),
        (1.72, 0.04, 0.54),
        (1.62, -0.27, 0.51),
        (1.48, -0.52, 0.475),
        (1.34, -0.72, 0.456),
    ]
    tube("Tonearm tube", arm, 0.047, steel)
    rod("Counterweight", (2.15, 1.61, 0.625), (2.27, 2.0, 0.63), 0.16, steel)
    head = box("Headshell", (1.31, -0.76, 0.446), (0.282, 0.44, 0.072), base, 0.028)
    head.rotation_euler.z = -0.54
    pickup = box("Cartridge", (1.23, -0.87, 0.375), (0.207, 0.275, 0.13), shell, 0.019)
    pickup.rotation_euler.z = -0.54
    for x, y in [(1.19, -0.78), (1.36, -0.86)]:
        disc("Headshell fastener", x, y, 0.484, 0.023, 0.016, silver)
    for i, col in enumerate(
        [(0.14, 0.025, 0.02), (0.04, 0.10, 0.12), (0.12, 0.13, 0.07)]
    ):
        x = 1.33 + 0.028 * i
        lead = mat("Insulated lead " + str(i), col, 0.15, 0.32)
        tube(
            "Pickup lead",
            [(x, -0.55, 0.443), (x + 0.03, -0.60, 0.412), (x + 0.037, -0.71, 0.389)],
            0.009,
            lead,
        )
        rod(
            "Gold terminal",
            (x + 0.037, -0.72, 0.389),
            (x + 0.037, -0.69, 0.390),
            0.013,
            rim,
        )
    rod("Headshell socket", (1.48, -0.52, 0.475), (1.35, -0.74, 0.461), 0.054, blued)
    tube(
        "Finger lift",
        [(1.43, -0.77, 0.47), (1.53, -0.80, 0.55), (1.61, -0.85, 0.56)],
        0.017,
        steel,
    )
    rod("Cantilever", (1.23, -0.92, 0.318), (1.15, -1.02, 0.252), 0.010, rim)
    ball("Stylus", (1.15, -1.02, 0.247), (0.012, 0.012, 0.009), ruby)
    light("Warm strip", (-2.8, 1.5, 2.8), 310, (1, 0.53, 0.22), 4.0, 0.33, (0, 0, 0))
    light("Blue rim", (2.7, 0.6, 2.65), 240, (0.38, 0.64, 1), 2.8, 0.6, (1, -0.6, 0.3))
    light(
        "Cartridge softbox",
        (-0.3, -3.4, 2.3),
        120,
        (1, 0.86, 0.70),
        1.3,
        2.1,
        (1.2, -0.7, 0.4),
    )
    light(
        "Magenta kicker",
        (-0.8, 2.8, 0.96),
        68,
        (0.80, 0.19, 0.34),
        1.9,
        0.25,
        (-0.3, 0, 0.2),
    )
    camera_data.lens = 62
    camera_data.dof.aperture_fstop = 1.1

    def pose(t):
        a = t * TAU
        record.rotation_euler.z = 9 * a
        cam.location = (
            2.83 + 0.19 * sin(a),
            -3.94 + 0.12 * cos(a),
            1.47 + 0.07 * sin(a),
        )
        target = (0.79 + 0.06 * cos(a), -0.57, 0.28)
        aim(cam, target)
        camera_data.dof.focus_distance = (
            Vector((1.15 - 0.18 * (1 - cos(a)), -1.02 + 0.21 * (1 - cos(a)), 0.29))
            - cam.location
        ).length

    return pose


pose = watch() if args.scene == "BrassCalibre" else turntable()


def on_frame(s, *_):
    pose((s.frame_current - 1) / 288)


bpy.app.handlers.frame_change_pre.append(on_frame)
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 96
if args.proof:
    scene.frame_set(61)
    scene.render.filepath = str(args.out / "proof.jpg")
    bpy.ops.render.render(write_still=True)
else:
    scene.render.filepath = str(args.out / "frame-")
    scene.frame_set(args.start)
    bpy.ops.render.render(animation=True)
