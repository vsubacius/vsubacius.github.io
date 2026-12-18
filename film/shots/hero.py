"""Deterministic poses for the portfolio hero. Use film/render_hero.py."""

import json
import math
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from forest import col, mat, mesh, sc
from mathutils import Vector
from shots import drone_launch

FRAMES = 390
DATA = json.loads((Path(__file__).resolve().parents[2] / "assets/sortie.json").read_text())
HEIGHT = 0.38  # diagram height in map units (km), not telemetry
ANCHORS = [
    "Upper deck | open truss",
    "Flight controller",
    "4 in 1 ESC",
    "Iris",
    "Video module",
    "GPS | patch",
]


def ramp(f, start, stop):
    t = max(0, min(1, (f - start) / (stop - start)))
    return t * t * (3 - 2 * t)


def color(code):
    return tuple(((v / 255 + 0.055) / 1.055) ** 2.4 for v in bytes.fromhex(code))


def paint(code, diffuse=0.12):
    rgb = color(code)
    m = mat(code, tuple(v * diffuse for v in rgb))
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = 1 - diffuse
    return m


def offsets(obj):
    """Offsets in mm, in the original local axes. Keep hardware with its board."""
    name = obj.name
    z = obj.location.z
    if name.startswith("Motor ") and obj.type == "EMPTY":
        return (0, 0, 51)
    if name.startswith(("Socket screw", "Hex recess")):
        return (0, 0, 207 if z > 15 else 151)
    if name.startswith(("Upper", "TPU | camera", "TPU | accessory")):
        return (0, 0, 207)
    if name.startswith(("FPV", "Status", "Data |")):
        return (0, 0, 151)
    if name.startswith(("GPS |", "TPU | GPS", "TPU | tail", "VTX aerial")):
        return (0, 50, 87)
    if name.startswith(("Video module", "Cooling")):
        return (0, 22, 117)
    if name.startswith("XT60"):
        return (0, 0, 73)
    if name.startswith(
        ("4 in", "Flight", "Isolation", "Isolator", "PCB", "Solder", "FET", "IC", "USB")
    ):
        return (0, 0, 151 if z > 0 else 104)


def aircraft():
    drone_launch.STILL_SWEEP = True
    bird = drone_launch.drone()
    mm = bird.children[0]
    parts, wires, rotors, sweeps = [], [], [], []
    model = bpy.data.collections.new("Project Wigand")
    for obj in [bird, *bird.children_recursive]:
        model.objects.link(obj)
        col.objects.unlink(obj)
        if obj.parent == mm or (obj.parent and obj.parent.name.startswith("Boom ")):
            delta = offsets(obj)
            if delta:
                parts.append((obj, obj.location.copy(), Vector(delta)))
        if obj.name.startswith("Rotor "):
            sign = 1 if obj.name.endswith(("FL", "RR")) else -1
            rotors.append((obj, obj.rotation_euler.z, sign))
        if obj.name.startswith("Shutter |"):
            sweeps.append(obj)
        if obj.name.startswith(("Camera loom", "GPS loom", "Battery lead")):
            # Follow both connectors so the bundles never float between layers.
            a, b = (
                (151, 151)
                if obj.name.startswith("Camera")
                else (151, 87)
                if obj.name.startswith("GPS")
                else (104, 73)
            )
            pts = obj.data.splines[0].bezier_points
            for i, pt in enumerate(pts):
                t = i / (len(pts) - 1)
                wires.append(
                    (pt, pt.co.copy(), Vector((0, 50 * t if b == 87 else 0, a + (b - a) * t)))
                )
    assert len(rotors) == 4 and sum(obj.name.startswith("Motor ") for obj, _, _ in parts) == 4
    opacity = next(
        n
        for n in bpy.data.materials["Smoke polycarbonate"].node_tree.nodes
        if n.type == "MIX_SHADER"
    ).inputs[0]
    birds = []
    for i in range(6):
        instance = bpy.data.objects.new(f"UAV {i}", None)
        col.objects.link(instance)
        instance.instance_type = "COLLECTION"
        instance.instance_collection = model
        birds.append(instance)

    def pose(f):
        spread = ramp(f, 30, 100) - ramp(f, 120, 168)
        for obj, base, delta in parts:
            obj.location = base + spread * delta
        for pt, base, delta in wires:
            pt.co = base + spread * delta
        spin = ramp(f, 165, 188)
        for obj, phase, sign in rotors:
            obj.rotation_euler.z = phase + sign * max(0, f - 165) * spin * 0.69
        for obj in sweeps:
            obj.hide_render = spin < 0.35
        opacity.default_value = 0.74 - 0.4 * spin

    return birds, pose


def studio(origin):
    sc.world = bpy.data.worlds.new("Soft sky")
    sc.world.color = (0.85, 0.9, 0.94)
    # A radial cyclorama allows the product camera to orbit without seeing an edge.
    profile = [(0, 0), (1, 0)]
    for i in range(1, 33):
        a = i * math.pi / 64
        profile.append((1 + 0.7 * math.sin(a), 0.7 * (1 - math.cos(a))))
    profile.append((1.7, 4))
    circle = [i * math.tau / 96 for i in range(96)]
    vertices = [(r * math.cos(a), r * math.sin(a), z) for r, z in profile for a in circle]
    faces = [
        (i * 96 + j, i * 96 + (j + 1) % 96, (i + 1) * 96 + (j + 1) % 96, (i + 1) * 96 + j)
        for i in range(len(profile) - 1)
        for j in range(96)
    ]
    floor = paint("e8efe6", 0.32)
    cyc = mesh("Cyclorama", vertices, faces, floor)
    cyc.location = origin
    lights = []
    for pos, power, size in [((0.5, -0.65, 1), 5, 1.25), ((-0.6, 0.4, 0.85), 4, 0.9)]:
        bpy.ops.object.light_add(type="AREA", location=origin + Vector(pos))
        lamp = bpy.context.object
        lamp.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        lamp.data.size = size
        lights.append((lamp, power))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = (0.46, -0.54, 0)
    sun.data.angle = 0.24
    ground = floor.node_tree.nodes["Principled BSDF"].inputs

    def set_light(f):
        t = ramp(f, 193, 238)
        cyc.scale = (1 + 49 * ramp(f, 186, 216),) * 2 + (1,)
        for lamp, power in lights:
            lamp.data.energy = power * (1 - t)
        sun.data.energy = 2 * t
        rgb = [a * (1 - t) + b * t for a, b in zip(color("e8efe6"), color("d3e2cb"))]
        ground["Base Color"].default_value = (*(v * (0.32 + 0.26 * t) for v in rgb), 1)
        ground["Emission Color"].default_value = (*rgb, 1)
        ground["Emission Strength"].default_value = 0.68 - 0.06 * t

    return set_light


def rod(name, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1, depth=1)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    obj.visible_shadow = False
    return obj


def connect(obj, a, b, radius):
    delta = b - a
    obj.location = (a + b) * 0.5
    obj.scale = (radius, radius, delta.length)
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()


def block(size, material):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.scale = size
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Edge", "BEVEL")
    bevel.width = 0.045
    bevel.segments = 2
    return obj


def km(pair, z=0):
    return Vector((pair[0] / 1000, pair[1] / 1000, z))


def dome(pink):
    # Use transparent rays for the shell, with stronger colour at grazing angles.
    m = bpy.data.materials.new("Sensing range")
    m.use_nodes = True
    nt = m.node_tree
    nodes = nt.nodes
    layer = nodes.new("ShaderNodeLayerWeight")
    curve = nodes.new("ShaderNodeMapRange")
    curve.inputs["To Min"].default_value = 0.048
    curve.inputs["To Max"].default_value = 0.34
    mix = nodes.new("ShaderNodeMixShader")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs[0].default_value = (*color("a01860"), 1)
    nt.links.new(layer.outputs["Facing"], curve.inputs[0])
    nt.links.new(curve.outputs[0], mix.inputs[0])
    nt.links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    nt.links.new(emission.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nodes["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64)
    shell = bpy.context.object
    shell.data.materials.append(m)
    shell.visible_shadow = False
    for face in shell.data.polygons:
        face.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.005, major_segments=192)
    rim = bpy.context.object
    rim.data.materials.append(pink)
    rim.visible_shadow = False
    return shell, rim


def network():
    ink, blue, pink, yellow = map(paint, ["14263a", "134b93", "a01860", "f4dc5c"])
    grid = paint("8fa98a")
    lines = []
    for i in range(-18, 29):
        for a, b in [
            ((i / 2, -10, 0.001), (i / 2, 15, 0.001)),
            ((-10, i / 2, 0.001), (15, i / 2, 0.001)),
        ]:
            obj = rod("Grid", grid)
            connect(obj, Vector(a), Vector(b), 0.003)
            lines.append(obj)
    cp = km(DATA["cp"], HEIGHT)
    mast = rod("Command post", blue)
    foot = block((0.19, 0.19, 0.05), blue)
    beacon = rod("Beacon", blue)
    houses = [
        (
            block((0.19, 0.15, 0.1), yellow),
            block((0.21, 0.17, 0.03), ink),
            block((0.19, 0.15, 0.032), yellow),
        )
        for _ in DATA["shelters"]
    ]
    squads = [block((0.09, 0.09, 0.09), ink) for _ in range(4)]
    shells = dome(pink)
    jammer = rod("Jammer", pink)
    links = [(rod("Radio", blue), rod("Pulse", blue)) for _ in range(6)]
    ground = [rod("Access", ink) for _ in range(7)]
    objects = [
        mast,
        foot,
        beacon,
        *squads,
        *shells,
        jammer,
        *ground,
        *(o for group in houses + links for o in group),
    ]
    sizes = [
        (obj, obj.scale.copy()) for obj in [foot, *squads, *(o for group in houses for o in group)]
    ]

    def pose(f):
        # One recorded interval per twelve frames. Switch discrete data only at boundaries.
        elapsed = min(9, max(0, f - 280) / 12)
        k = int(elapsed)
        a, b = DATA["frames"][k : k + 2]
        _, parents, channels, _, jammed, _, attached, alive = a

        def sample(index, i=0, z=0):
            sl = slice(2 * i, 2 * i + 2)
            return km(a[index][sl], z).lerp(km(b[index][sl], z), ramp(elapsed - k, 0, 1))

        u = [sample(0, i, HEIGHT) for i in range(6)]
        for obj in lines:
            obj.hide_render = f <= 212
            obj.scale.x = obj.scale.y = 0.004 * ramp(f, 212, 246)
        show = ramp(f, 228, 265)
        for obj in objects:
            obj.hide_render = show == 0
        if show == 0:
            return u, alive
        for obj, size in sizes:
            obj.scale = size * show
        foot.location = km(DATA["cp"], 0.025)
        connect(mast, km(DATA["cp"]), cp, 0.024 * show)
        connect(beacon, cp - Vector((0, 0, 0.03)), cp + Vector((0, 0, 0.03)), 0.08 * show)
        j = sample(3)
        connect(jammer, j, j + Vector((0, 0, 0.15)), 0.078 * show)
        for obj in shells:
            obj.location = j
            obj.scale = (DATA["r"] / 1000 * ramp(f, 241, 278),) * 3
            obj.hide_render = f <= 241
        for i, (walls, trim, roof) in enumerate(houses):
            for obj, z in [(walls, 0.05), (trim, 0.115), (roof, 0.146)]:
                obj.location = km(DATA["shelters"][i], z)
        for i, obj in enumerate(squads):
            obj.location = sample(5, i, 0.045)
        for obj, unit, target in zip(ground, squads + [h[2] for h in houses], attached):
            obj.hide_render = target < 0 or not alive[target]
            if not obj.hide_render:
                connect(obj, unit.location, u[target], 0.0045 * show)
        for i, (link, pulse) in enumerate(links):
            p = parents[i]
            pulse.hide_render = link.hide_render = p < 0 or not alive[i]
            if link.hide_render:
                continue
            dest = cp if p == 6 else u[p]
            pulse.data.materials[0] = link.data.materials[0] = (
                pink if channels[i] in jammed else blue
            )
            connect(link, u[i], dest, 0.011 * show)
            phase = (f / 27 + i * 0.37) % 1
            point = u[i].lerp(dest, phase)
            d = (dest - u[i]).normalized() * 0.034
            connect(pulse, point - d, point + d, 0.03 * show)
        return u, alive

    return pose


def camera(cam, f, bird, phone):
    exploded = ramp(f, 22, 104) - ramp(f, 121, 176)
    lift = ramp(f, 169, 213)
    pull = ramp(f, 192, 280)
    orbit = ramp(f, 252, 378)
    settle = ramp(f, 365, 389)
    azimuth = 0.61 + 0.72 * exploded + 0.12 * lift - 1.12 * pull + 0.39 * orbit
    elev = 0.36 - 0.19 * exploded - 0.13 * lift + 0.64 * pull + (math.pi / 2 - 0.87) * settle
    target = bird.copy()
    target.z += 0.044 + 0.077 * exploded - 0.037 * lift
    target = target.lerp(Vector((2.5, 2.48, 0.17)), pull)
    # Blend logarithmically to avoid losing the product in the first frames of the climb.
    close = 1.17 + 0.08 * exploded + 0.09 * lift
    far = 15.8 - 1.8 * settle
    if phone:
        close *= 1.33
        far = 19 - 2.1 * settle
    distance = close ** (1 - pull) * far**pull
    cam.location = target + distance * Vector(
        (math.sin(azimuth) * math.cos(elev), -math.cos(azimuth) * math.cos(elev), math.sin(elev))
    )
    cam.rotation_euler = (math.pi / 2 - elev, 0, azimuth)
    intro = 1 - ramp(f, 30, 82)
    cam.data.shift_x = 0 if phone else -0.166 * intro - 0.132 * settle
    cam.data.shift_y = 0.06 * intro if phone else 0


def build(phone):
    birds, pose = aircraft()
    lighting = studio(km(DATA["frames"][0][0]))
    sortie = network()
    bpy.ops.object.camera_add()
    cam = sc.camera = bpy.context.object
    cam.data.lens = 54
    cam.data.clip_start = 0.01
    cam.data.clip_end = 200
    sc.view_settings.view_transform = "Standard"

    def frame(f):
        sc.frame_set(f + 1)
        pose(f)
        lighting(f)
        positions, alive = sortie(f)
        positions[0].z = 0.0324 + (HEIGHT - 0.0324) * ramp(f, 170, 226)
        for i, obj in enumerate(birds):
            obj.location = positions[i]
            scale = 1 + 0.42 * ramp(f, 214, 271)
            if i:
                scale *= ramp(f, 231, 269)
            obj.hide_render = not alive[i] or scale == 0
            obj.scale = (scale,) * 3
        camera(cam, f, positions[0], phone)
        bpy.context.view_layer.update()
        # Collection instances live outside the scene. Compose their local matrices explicitly.
        coords = []
        for name in ANCHORS:
            obj = bpy.data.objects[name]
            p = Vector()
            while obj:
                p = obj.matrix_basis @ p
                obj = obj.parent
            v = world_to_camera_view(sc, cam, birds[0].matrix_world @ p)
            coords.append([round(v.x, 5), round(1 - v.y, 5)])
        return coords

    return frame
