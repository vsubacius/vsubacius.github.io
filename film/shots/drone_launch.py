"""Shot 3. Wigand lifting off from the clearing, posed for still approval.

From film/ run
    python render.py drone_launch --still drone_launch.png --save drone_launch.blend

DRONE moves the whole aircraft in metres. Its nose points along local -Y.
The four Rotor empties turn about their own Z axes.

Animation (added after the still was approved, see _animate at the end):
  0-1 s    the drone rests on the pad, props still
  1-2.5 s  props spin up, the downwash mist and needles lift
  2.3-4 s  lift-off to a low hover
  5.4-8 s  climbs away through the clearing while the camera follows
"""
import math
import random

import bpy
from mathutils import Vector

from forest import (
    CLEARING, build_set, camera, cloth, col, cube, cyl, gh, inst, led,
    light, litter, mat, mesh, needle, poly, rad, rubber, shaft,
    steel, web,
)

FRAMES = 156  # Cut at 6.5 s, preserving the original flight timing.
EXPOSURE = -.48
STILL_SWEEP = True  # Switch off when using Cycles motion blur with animated rotors.
PI = math.pi
TAU = math.tau


def _group(name, parent=None, xyz=(0, 0, 0), angles=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    col.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = .018
    obj.parent = parent
    obj.location = xyz
    obj.rotation_euler = angles
    return obj


def _part(obj, parent, name, xyz, material, bevel=0, angles=(0, 0, 0)):
    obj.name = name
    obj.parent = parent
    obj.location = xyz
    obj.rotation_euler = angles
    if material:
        obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new('Edge radius', 'BEVEL')
        mod.width, mod.segments = bevel, 3
        mod.limit_method = 'ANGLE'
        mod.harden_normals = True
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def _box(parent, name, xyz, size, material, bevel=0, angles=(0, 0, 0)):
    return _part(cube(*size), parent, name, xyz, material, bevel, angles)


def _round(parent, name, xyz, radius, height, material, bevel=0,
           angles=(0, 0, 0), sides=36, top=None):
    obj = cyl(radius, height, sides, top)
    for p in obj.data.polygons:
        p.use_smooth = sides > 12 and len(p.vertices) == 4
    return _part(obj, parent, name, xyz, material, bevel, angles)


def _scout(at):
    """A faceless figure stepping through the distant light, facing local +Y."""
    x, y = at
    walker = _group('Scout | silhouette', xyz=(x, y, gh(x, y)),
                    angles=(0, 0, math.radians(115)))
    verts, faces = [], []

    def mass(p, radii):
        n = len(verts)
        for j in range(11):
            lat = PI*j/10
            for k in range(16):
                a = TAU*k/16
                verts.append((p[0]+radii[0]*math.sin(lat)*math.cos(a),
                              p[1]+radii[1]*math.sin(lat)*math.sin(a),
                              p[2]+radii[2]*math.cos(lat)))
                if j:
                    i = n+j*16+k
                    h = n+j*16+(k+1)%16
                    faces.append((i-16, i, h, h-16))

    def limb(a, b, r1, r2):
        for k in range(8):
            u = k/7
            r = r1*(1-u) + r2*u
            mass(Vector(a).lerp(Vector(b), u), (r, r, r))

    mass((0, .15, 1.57), (.112, .121, .147))
    mass((0, .115, 1.44), (.118, .13, .12))
    mass((0, .062, 1.229), (.212, .157, .319))
    mass((0, 0, .97), (.188, .15, .2))
    for s, knee, ankle in [(-1, (.234, .528), (.31, .129)),
                           (1, (-.032, .51), (-.347, .186))]:
        limb((s*.094, 0, .917), (s*.127, *knee), .121, .088)
        limb((s*.127, *knee), (s*.141, *ankle), .094, .068)
        limb((s*.141, *ankle), (s*.141, ankle[0]+.122, .07), .089, .066)
    for s, elbow, wrist in [(-1, (-.11, 1.095), (.007, .855)),
                            (1, (.204, 1.056), (.339, 1.196))]:
        limb((s*.193, .095, 1.375), (s*.253, *elbow), .105, .081)
        limb((s*.253, *elbow), (s*.246, *wrist), .083, .056)
        mass((s*.246, wrist[0]+.031, wrist[1]-.046), (.066, .076, .092))
    suit = mesh('Scout | fatigues', verts, faces, cloth)
    suit.parent = walker
    remesh = suit.modifiers.new('Uniform', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = .016
    remesh.use_smooth_shade = True
    _round(walker, 'Helmet rim', (0, .149, 1.635), .16, .075, cloth, .018,
           (-.11, 0, 0)).scale.y = 1.08
    _round(walker, 'Helmet crown', (0, .141, 1.691), .159, .123, cloth, .038,
           (-.11, 0, 0), top=.108).scale.y = 1.06
    _box(walker, 'Helmet mount', (0, .322, 1.65), (.087, .069, .081), rubber, .012)
    _box(walker, 'Collar', (0, .071, 1.421), (.31, .32, .125), cloth, .044)
    _box(walker, 'Vest', (0, .075, 1.238), (.41, .334, .42), cloth, .058, (-.17, 0, 0))
    _box(walker, 'Field pack', (0, -.177, 1.266), (.398, .229, .485), web, .058,
         (-.17, 0, 0))
    _box(walker, 'Pack pocket', (0, -.28, 1.29), (.321, .124, .259), web, .036,
         (-.17, 0, 0))
    _round(walker, 'Roll', (0, -.16, 1.471), .079, .414, cloth, .023, (0, PI/2, 0))
    for s in (-1, 1):
        _box(walker, 'Headset', (.12*s, .13, 1.586), (.063, .126, .137), rubber, .025)
        _box(walker, 'Belt pouch', (.185*s, -.05, .977), (.124, .215, .176), web, .025)
        _box(walker, 'Vest pouch', (.089*s, .253, 1.174), (.146, .11, .187), web, .018)
    return walker


def _plate(parent, name, xyz, shape, thickness, material, bevel=.4,
           holes=(), angles=(0, 0, 0)):
    """Extrude a milled outline and through cuts, preserving the edge bevels."""
    from mathutils.geometry import tessellate_polygon

    loops = []
    for loop in [shape, *holes]:
        points = [Vector((x, y, 0)) for x, y in loop]
        area = sum(a.cross(b).z for a, b in zip(points, points[1:]+points[:1]))
        if (area < 0) == (not loops):
            points.reverse()
        loops.append(points)
    outline = [p for loop in loops for p in loop]
    n = len(outline)
    verts = [(p.x, p.y, z) for z in (-thickness/2, thickness/2) for p in outline]
    faces = []
    for a, b, c in tessellate_polygon(loops):
        if (outline[b]-outline[a]).cross(outline[c]-outline[a]).z < 0:
            b, c = c, b
        faces.extend(((a+n, b+n, c+n), (c, b, a)))
    start = 0
    for loop in loops:
        for k in range(len(loop)):
            i, j = start+k, start+(k+1) % len(loop)
            faces.append((i, j, j+n, i+n))
        start += len(loop)
    obj = mesh(name, verts, faces, smooth=False)
    return _part(obj, parent, name, xyz, material, bevel, angles)


def _wire(parent, name, coords, radius, material):
    path = bpy.data.curves.new(name, 'CURVE')
    path.dimensions = '3D'
    path.bevel_depth = radius
    path.bevel_resolution = 3
    path.resolution_u = 8
    path.use_fill_caps = True
    spline = path.splines.new('BEZIER')
    spline.bezier_points.add(len(coords)-1)
    for pt, co in zip(spline.bezier_points, coords):
        pt.co = co
        pt.handle_left_type = pt.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, path)
    col.objects.link(obj)
    return _part(obj, parent, name, (0, 0, 0), material)


def _finish():
    # The model's local coordinates are in millimetres.
    carbon = mat('Carbon | twill', (.012, .016, .020), .32, .38)
    nt = carbon.node_tree
    u = nt.nodes.new('ShaderNodeTexCoord')
    rot = nt.nodes.new('ShaderNodeMapping')
    rot.inputs['Rotation'].default_value[2] = PI / 4
    nt.links.new(u.outputs['Object'], rot.inputs['Vector'])
    checks = nt.nodes.new('ShaderNodeTexChecker')
    checks.inputs['Scale'].default_value = .62
    checks.inputs['Color1'].default_value = (.010, .013, .018, 1)
    checks.inputs['Color2'].default_value = (.029, .033, .038, 1)
    nt.links.new(rot.outputs[0], checks.inputs['Vector'])
    nt.links.new(checks.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    return dict(
        carbon=carbon, alu=mat('Black anodising', (.023, .028, .033), .255, .68),
        lime=mat('Printed lime TPU', (.103, .82, .009), .45, bump=(.65, .34, (1, 1, 6))),
        gold=mat('Brass', (.55, .295, .061), .31, .72),
        copper=mat('Windings', (.37, .094, .023), .28, .68),
        yellow=mat('Isolators', (.95, .58, .016), .39),
        blue=mat('Blue tape', (.018, .051, .42), .33),
        red=mat('Power jacket', (.44, .017, .012), .35),
        pcb=mat('Solder mask', (.017, .044, .035), .38, .14),
        tin=mat('Solder', (.47, .49, .52), .29, .7),
        pale=mat('Ceramic patch', (.43, .4, .31), .45),
        glass=mat('FPV | coated glass', (.006, .038, .065), .09, .5),
    )


def _bolt(parent, x, y, z, metal=steel):
    _round(parent, 'Socket screw', (x, y, z+.55), 2.48, 1.1, metal, .28, sides=20)
    _round(parent, 'Hex recess', (x, y, z+1.1), 1.28, .05, rubber, sides=6)


def _chassis(frame, m):
    c = m['carbon']
    edge = [(16, -92), (22, -86), (22, -66), (17, -57), (18, -39),
            (26, -26), (21, 0), (26, 26), (16, 47), (15, 68),
            (20, 78), (19, 89)]
    border = edge + [(-x, y) for x, y in reversed(edge)]
    ports = []
    for y in (-58, -35, -12, 11, 34):
        half = 13 if y < -36 or y > 28 else 16
        for side in (-1, 1):
            ports.append([(side*2, y), (side*half, y+9), (side*2, y+18)])
            if -35 <= y < 30:
                ports.append([(side*half, y+13), (side*half, y+28), (side*5, y+20)])
    ports.append([(-11, 56), (11, 56), (0, 73)])
    _plate(frame, 'Upper deck | open truss', (0, 0, 18.5), border, 3, c, .32, ports)
    _plate(frame, 'Keel', (0, 0, -13), border, 3.5, c, .36,
           [[(-10, 42), (10, 42), (9, 67), (-9, 67)]])
    _plate(frame, 'Lower arm clamp', (0, 0, -22.5),
           [(-23, -37), (23, -37), (31, -25), (20, 0), (31, 25),
            (23, 37), (-23, 37), (-31, 25), (-20, 0), (-31, -25)], 3, c)
    for s in (-1, 1):
        for x, y in ((18, -82), (14, -51), (21, -25), (21, 25), (13, 44), (15, 81)):
            _round(frame, 'Standoff', (s*x, y, 3), 2.65, 28.55, m['alu'], .22, sides=12)
            for z in (-10, 15.75):
                _round(frame, 'Shoulder', (s*x, y, z), 3.04, 2.5, steel, .19)
            _bolt(frame, s*x, y, 20, m['alu'])
        _box(frame, 'Keel runner', (s*17, 0, -25.7), (5, 59, 3.5), rubber, 1.3)


def _electronics(frame, m):
    for z, name in [(-5.8, '4 in 1 ESC'), (6.8, 'Flight controller')]:
        _box(frame, name, (0, 0, z), (39, 42, 1.65), m['pcb'], .65)
        for side in (-1, 1):
            for y in (-16, 16):
                _round(frame, 'Isolation bobbin', (15.5*side, y, z-2.55),
                       3.6, 4.7, m['yellow'], .75)
                _round(frame, 'Isolator lip', (15.5*side, y, z+1.3),
                       3.45, 1.15, m['yellow'], .42)
                if z > 0:
                    _round(frame, 'PCB spacer', (15.5*side, y, 0), 2.2, 8, m['gold'], .25)
                    _bolt(frame, 15.5*side, y, z+1.9)
            for i in range(10):
                _box(frame, 'Solder pad', (18.7*side, i*3.6-16.2, z+.72),
                     (2.5, 1.95, 1.03), m['tin'], .26)
            for i in range(4):
                _box(frame, 'FET', (10*side, i*7.8-11.7, z+1.93), (6.1, 6.2, 2.36),
                     rubber, .32)
        _box(frame, 'IC', (0, 0, z+2.1), (11.7, 11.7, 2.7), m['alu'], .4,
             (0, 0, PI/4))
    _box(frame, 'USB socket', (18.5, 0, 9.5), (6, 9.2, 4), m['tin'], 1.05)
    _box(frame, 'USB insert', (21.43, 0, 9.5), (.3, 7.4, 2.35), rubber, .13)
    _box(frame, 'Video module', (0, 56, -4), (26, 32, 13), m['alu'], 1.6)
    for x in range(-11, 13, 3):
        _box(frame, 'Cooling fins', (x, 56, 3.6), (1.2, 29, 3.2), m['alu'], .3)
    for i, color in enumerate((m['red'], rubber, m['yellow'], m['blue'], m['pale'])):
        x = 7.7 + i*1.5
        _wire(frame, 'Camera loom', [(x, -20, 7), (x+1, -29, i-2), (x-2, -47, -5),
                                     (x-1, -64, 2)], .71, color)
        _wire(frame, 'GPS loom', [(18, 4+i*1.7, 7), (24, 15+i, 1-i*1.3),
                                  (19+i*.7, 33, 4), (13+i, 53, 9),
                                  (14+i, 82, 9), (8+i, 101, 18)], .71, color)


def _nose(frame, m):
    lime = m['lime']
    _box(frame, 'TPU | camera base', (0, -75, 22.2), (41, 33, 4.5), lime, 2.15)
    for x in (-13, 13):
        _bolt(frame, x, -86, 24.45, m['alu'])
        _box(frame, 'FPV | cheek plate', (x, -76, 2), (2.65, 28, 26), m['carbon'], .9)
        _round(frame, 'FPV | tilt pin', (x*1.15, -76, 4), 4.3, 2.2, steel, .5,
               (0, PI/2, 0))
    # The two slotted lugs project above the green shoe in the reference.
    eye = [(3.6*math.cos(t*TAU/24), 3.6*math.sin(t*TAU/24)) for t in range(24)]
    arch = [(-13, -10), (13, -10), (8, 3), (5, 7.5), (0, 9), (-5, 7.5), (-8, 3)]
    for x in (-4.6, 4.6):
        _plate(frame, 'TPU | accessory lug', (x, -77, 34), arch, 4.2, lime, .8,
               [eye], (PI/2, 0, PI/2))
    cam = _group('FPV | pitch', frame, (0, -78, 3), (-.20, 0, 0))
    _box(cam, 'FPV | case', (0, 0, 0), (23.5, 22, 22.5), poly, 3.7)
    for y, radius, depth, color in [
        (-11.6, 10.3, 6, rubber), (-15.2, 8.8, 4, m['alu']),
        (-17.4, 9.6, 2.6, m['alu']), (-19, 8.7, .95, rubber),
        (-19.6, 7.45, .8, m['glass']),
    ]:
        _round(cam, 'FPV | lens cell', (0, y, 0), radius, depth, color, .35, (PI/2, 0, 0))
    _round(cam, 'Iris', (0, -20.06, 0), 4.28, .38, rad, .18, (PI/2, 0, 0))
    _box(frame, 'Status bezel', (15, -84, -3.4), (3.5, 10, 7.8), rubber, 1)
    _round(frame, 'Data | cyan diode', (16.9, -84, -3.4), 1.72, 1, led, .28,
           (0, PI/2, 0))


def _tail(frame, m):
    for s in (-1, 1):
        _box(frame, 'TPU | GPS fork', (s*14, 101, 11), (7.5, 52, 11),
             m['lime'], 2.3)
        _box(frame, 'TPU | GPS ear', (s*14, 117, 16), (7.5, 15, 7),
             m['lime'], 1.7)
    _box(frame, 'TPU | tail bridge', (0, 89, 3), (36, 19, 26), m['lime'], 3)
    # Seat the loose, wired GPS patch in the rear cradle for flight.
    _box(frame, 'GPS | case', (0, 109, 19), (29, 30, 8), m['alu'], 1.85)
    _box(frame, 'GPS | shield', (0, 109, 23), (26, 27, 1.5), m['copper'], .68)
    _box(frame, 'GPS | patch', (0, 109, 24.9), (22, 22, 3.1), m['pale'], 1.1)
    _round(frame, 'GPS | feed', (0, 109, 26.5), 1, .32, m['tin'])
    for i, color in enumerate((m['red'], rubber)):
        _wire(frame, 'Battery lead', [(-9+i*4, 27, -6), (-17+i*4, 54, 2),
                                      (-20+i*4, 69, 19), (-19+i*4, 89, 35),
                                      (-17+i*4, 98, 46)], 1.8, color)
    plug = _group('XT60', frame, (-15, 99, 47), (-.63, 0, 0))
    _box(plug, 'Strain relief', (0, 0, 0), (14, 8.4, 10), rubber, 1.35)
    _box(plug, 'Keyed housing', (0, 0, 10), (15, 8.6, 14), m['yellow'], 1.7)
    for x in (-3.5, 3.5):
        _round(plug, 'Contact', (x, 0, 17), 2.8, .6, m['gold'], .23)
        _round(plug, 'Socket', (x, 0, 17.32), 1.95, .1, rubber)

    aerial = _group('VTX aerial', frame, (0, 77, 20), (-.138, 0, 0))
    _round(aerial, 'SMA', (0, 0, 5), 5, 10, m['gold'], .5, sides=6)
    _round(aerial, 'Boot', (0, 0, 16), 4.35, 13.5, rubber, 1)
    _round(aerial, 'Whip', (0, 0, 86), 1.93, 136, rubber, .2, top=1.65)
    _round(aerial, 'Blue sleeve', (0, 0, 27), 6.5, 12.6, m['blue'], 1.6, top=5)
    _box(aerial, 'Tape tab', (2, 4.4, 27), (9.5, 12.4, 9.5), m['blue'], 1.3,
         (.1, -.23, .11))
    _round(aerial, 'Radome stem', (0, 0, 154), 3.4, 7, m['red'], .95)
    _round(aerial, 'Radome', (0, 0, 164), 10.35, 18.2, m['red'], 3.2)
    _round(aerial, 'Radome seam', (0, 0, 164), 10.6, 1.3, m['red'], .4)


def _arm(frame, m, theta, label):
    """Each boom points along local +X. Its motor axis lies on a 150 mm circle."""
    boom = _group('Boom ' + label, frame, angles=(0, 0, theta))
    edge = [(16, 8), (42, 11), (61, 8.3), (122, 7.8), (145, 17),
            (154, 17), (170, 7), (173, 2)]
    shape = edge + [(x, -y) for x, y in reversed(edge)]
    _plate(boom, 'Carbon spar', (0, 0, -17.875), shape, 6.25, m['carbon'], .72)
    _plate(boom, 'TPU | motor shoe', (0, 0, -24.25),
           [(123, -8), (144, -18), (155, -18), (175, -5), (175, 5),
            (155, 18), (144, 18), (123, 8)], 6.5, m['lime'], 2.1)
    _box(boom, 'Landing foot', (151, 0, -29.8), (26, 16, 5), rubber, 2.3)
    for i in (-1, 0, 1):
        _wire(boom, 'Motor phase', [(24, i*2.6, -5.2), (41, i*2.6, -10),
                                    (64, i*2.6, -13.35), (121, i*2.6, -13.35),
                                    (139, i*2.6, -9.5)], 1.32, rubber)
    for x in (56, 109):
        _box(boom, 'Cable tie', (x, 0, -16), (4.6, 18.4, 11.6), poly, 2.25)
        _box(boom, 'Tie head', (x, 6, -11), (4.7, 4.1, 3.1), rubber, .69)

    motor = _group('Motor ' + label, boom, (150, 0, 0))
    _round(motor, 'Motor base', (0, 0, -12.6), 15, 4.4, m['alu'], .65)
    _round(motor, 'Stator', (0, 0, -6), 13.7, 10, rubber, .4)
    for i in range(12):
        a = TAU*i/12
        _round(motor, 'Coil', (11*math.cos(a), 11*math.sin(a), -2.2),
               2.56, 14, m['copper'], .81, sides=14)
    return motor


def _bell(motor, m, label, phase):
    rotor = _group('Rotor ' + label, motor, angles=(0, 0, phase))
    rotor.empty_display_size = 21
    _round(rotor, 'Bell', (0, 0, -1.65), 16.8, 11.1, m['alu'], 1.15, top=16.3)
    _round(rotor, 'Turned edge', (0, 0, -6.55), 16.85, .62, steel, .18)
    _round(rotor, 'Cap', (0, 0, 6.53), 8.2, 5.6, m['alu'], .92, top=6.5)
    for i in range(6):
        a = TAU*i/6
        _box(rotor, 'Bell spoke', (10.38*math.cos(a), 10.38*math.sin(a), 5.21),
             (11.9, 4.8, 3.1), m['alu'], .95, (0, .33, a+.15))
    _round(rotor, 'Prop hub', (0, 0, 12.2), 8.6, 6.4, rad, 1.4)
    _round(rotor, 'Flange', (0, 0, 15.7), 6.05, 1.4, m['alu'], .46)
    _round(rotor, 'Lock nut', (0, 0, 18), 4.7, 4, steel, .49, sides=6)
    _round(rotor, 'Shaft', (0, 0, 20.3), 2.55, 1.45, m['alu'], .25)
    return rotor


def _smoke(name, opacity, base, rough):
    plastic = mat(name, base, rough, .18)
    nt = plastic.node_tree
    mix = nt.nodes.new('ShaderNodeMixShader')
    if opacity is None:
        attr = nt.nodes.new('ShaderNodeAttribute')
        attr.attribute_name = 'coverage'
        nt.links.new(attr.outputs['Fac'], mix.inputs[0])
    else:
        mix.inputs[0].default_value = opacity
    nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return plastic


def _prop(rotor, direction, blade, blur):
    """Three pitched blades with a static shutter sweep for the still."""
    # Radius, angular sweep of the centreline, half chord and twist.
    stations = [(6, 0, 4, .59), (13, .02, 6, .55), (24, .04, 8.4, .44),
                (38, .02, 10, .33), (57, -.023, 10.2, .26), (74, -.09, 8, .2),
                (84, -.15, 5.6, .16), (88, -.18, 3, .13), (89, -.19, .1, .12)]
    verts, faces = [], []
    for k in range(3):
        for j, (r, angle, w, twist) in enumerate(stations):
            for i in range(9):
                v = i/4 - 1
                a = TAU*k/3 + angle*direction + v*w/r
                z = v*w*twist*direction + (1-v*v)*w*.14
                verts.append((r*math.cos(a), r*math.sin(a), z))
                if i and j:
                    n = len(verts)-1
                    faces.append((n-10, n-1, n, n-9))
    p = _part(mesh('Prop', verts, faces), rotor, '7 inch | tri-blade', (0, 0, 12.4), blade)
    p.modifiers.new('Moulded edge', 'SOLIDIFY').thickness = .82

    if not STILL_SWEEP:
        return

    # Approximate the blurred portion over a short arc, with a soft leading and
    # trailing edge. No scene motion blur, animation data or external textures.
    verts, faces, weights = [], [], []
    for k in range(3):
        for j, (r, angle, w, twist) in enumerate(stations):
            for i in range(41):
                v = i/20 - 1
                a = TAU*k/3 + (angle+v*.89)*direction
                verts.append((r*math.cos(a), r*math.sin(a), 0))
                weights.append((1-v*v)**1.7 * min(.42, 1.26*w/r+.077))
                if i and j:
                    n = len(verts)-1
                    faces.append((n-42, n-1, n, n-41))
    sweep = mesh('Shutter', verts, faces)
    coverage = sweep.data.attributes.new('coverage', 'FLOAT', 'POINT')
    coverage.data.foreach_set('value', weights)
    _part(sweep, rotor, 'Shutter | static sweep', (0, 0, 11.2), blur)


def drone():
    """Return a unit-scale flight pivot at the motor diagonal intersection."""
    root = _group('DRONE')
    frame = _group('Wigand | mm', root)
    frame.scale = (.001,) * 3
    m = _finish()
    _chassis(frame, m)
    _electronics(frame, m)
    _nose(frame, m)
    _tail(frame, m)
    blade = _smoke('Smoke polycarbonate', .29 if STILL_SWEEP else .74, (.062, .074, .082), .2)
    sweep = _smoke('Shutter | smoke', None, (.19, .219, .245), .29)
    for x, y, label, phase in ((-1, -1, 'FL', .15), (1, -1, 'FR', -.32),
                               (-1, 1, 'RL', .81), (1, 1, 'RR', -.04)):
        motor = _arm(frame, m, math.atan2(100*y, 112*x), label)
        rotor = _bell(motor, m, label, phase)
        _prop(rotor, x*y, blade, sweep)
    return root


def _arc(parent, radius, width, z, start, span, color):
    steps = max(4, int(160*span/TAU))
    verts, faces = [], []
    for i in range(steps+1):
        a = start + span*i/steps
        for r in (radius-width, radius):
            verts.append((r*math.cos(a), r*math.sin(a), z))
        if i:
            n = 2*i
            faces.append((n-2, n-1, n+1, n))
    return _part(mesh('Arc', verts, faces, smooth=False), parent, 'Marking',
                 (0, 0, 0), color)


def _pad(x, y, g):
    root = _group('Landing pad', xyz=(x, y, g + .062))
    fabric = mat('Pad | textured rubber', (.006, .007, .008), .89,
                 bump=(340, .26, (1, 1, 1)), var=((.014, .018, .022), 14))
    ink = mat('Pad | worn print', (.112, .134, .135), .67, var=((.043, .051, .05), 90))
    trim = mat('Pad | binding', (.038, .043, .044), .48)
    _round(root, 'Base', (0, 0, -.023), .356, .046, rubber, .005, sides=160)
    _round(root, 'Binding', (0, 0, -.0034), .36, .01, trim, .0032, sides=160)
    _round(root, 'Mat', (0, 0, .001), .348, .004, fabric, .0017, sides=160)
    _arc(root, .338, .0032, .0032, 0, TAU, ink)
    _arc(root, .242, .004, .0032, 0, TAU, trim)
    for i in range(12):
        start = i*TAU/12
        _arc(root, .305, .013, .0032, start+.025, TAU/12-.05, ink)
        x, y = .323*math.cos(start), .323*math.sin(start)
        _round(root, 'Eyelet', (x, y, .0035), .006, .002, steel, .00066, sides=24)
        _round(root, 'Inset', (x, y, .0045), .0039, .0004, rubber, sides=24)
    for x in (-.064, .064):
        _box(root, 'H | stroke', (x, 0, .0032), (.034, .21, .0002), ink)
    _box(root, 'H | bridge', (0, 0, .0032), (.094, .034, .0002), ink)
    return root


def _mist(pad):
    """A low, broken annulus of mist rolling up at the edge of the downwash."""
    fog = bpy.data.materials.new('Downwash | suspended mist')
    fog.use_nodes = True
    nt = fog.node_tree
    nt.nodes.clear()

    def node(kind):
        return nt.nodes.new('ShaderNode' + kind)

    def op(kind, a, b=0):
        n = node('Math')
        n.operation = kind
        for i, arg in enumerate((a, b)):
            if isinstance(arg, (float, int)):
                n.inputs[i].default_value = arg
            else:
                nt.links.new(arg, n.inputs[i])
        return n.outputs[0]

    coords = node('TexCoord').outputs['Object']
    split = node('SeparateXYZ')
    nt.links.new(coords, split.inputs[0])
    x, y, z = split.outputs
    r = op('SQRT', op('ADD', op('MULTIPLY', x, x), op('MULTIPLY', y, y)))
    stretch = node('VectorMath')
    stretch.operation = 'MULTIPLY'
    nt.links.new(coords, stretch.inputs[0])
    stretch.inputs[1].default_value = (1, 1.26, 4.3)
    wisps = node('TexNoise')
    wisps.inputs['Scale'].default_value = 5.6
    wisps.inputs['Detail'].default_value = 4
    wisps.inputs['Distortion'].default_value = .72
    nt.links.new(stretch.outputs[0], wisps.inputs['Vector'])
    # The inner air is clear. Density rises and falls across the lateral roll.
    offset = op('MULTIPLY', op('SUBTRACT', wisps.outputs[0], .5), .21)
    dr = op('MULTIPLY', op('SUBTRACT', op('ADD', r, offset), .444), 2.86)
    dz = op('MULTIPLY', op('SUBTRACT', op('ADD', z, offset), .098), 7.35)
    falloff = op('ADD', op('MULTIPLY', dr, dr), op('MULTIPLY', dz, dz))
    profile = op('MAXIMUM', 0, op('SUBTRACT', 1, falloff))
    detail = op('MAXIMUM', 0, op('SUBTRACT', wisps.outputs[0], .455))
    back = op('MAXIMUM', .09, op('ADD', .56, y))
    density = op('MULTIPLY', op('MULTIPLY', detail, profile), op('MULTIPLY', back, 4.1))
    scatter = node('VolumeScatter')
    scatter.inputs['Color'].default_value = (.76, .87, 1, 1)
    scatter.inputs['Anisotropy'].default_value = .47
    nt.links.new(density, scatter.inputs['Density'])
    nt.links.new(scatter.outputs[0], node('OutputMaterial').inputs['Volume'])
    _box(pad, 'Rotor wash | mist', (0, 0, 0), (1.85, 1.85, .68), fog)


def _wash(pad):
    _mist(pad)
    rng = random.Random(721)
    dry = mat('Airborne needles', (.31, .21, .11), .45)
    for color in (dry, litter, needle):
        verts, faces = [], []
        for i in range(74):
            a = rng.uniform(0, TAU)
            r = rng.uniform(.19, .70)
            rise = rng.random()**1.27
            z = .013 + rise*(.108 + .59*(r-.19))
            h = rng.uniform(.009, .038) if i < 27 else rng.uniform(.0015, .006)
            w = h*rng.uniform(.038, .082) if i < 27 else h*.37
            along = a + rng.uniform(-.32, .69)
            tip = Vector((math.cos(along), math.sin(along), rng.uniform(-.48, .9)))*h
            p = Vector((r*math.cos(a), r*math.sin(a), z))
            across = Vector((-math.sin(along), math.cos(along), .61))*w
            n = len(verts)
            verts.extend((p-tip, p+across, p+tip, p-across, p+Vector((0, 0, w))))
            for k in range(4):
                faces.append((n+k, n+(k+1)%4, n+4))
        spray = mesh('Rotor wash | needles', verts, faces, color, False)
        spray.parent = pad


def _understory(x, y):
    """Continue the shared set's own pine and fern instances into the camera margins."""
    r = random.Random(128)
    for dx, dy, size in [
        (-1.52, .59, 1.16), (.97, .69, .90), (-1.81, 2.11, .73),
        (-2.69, 2.54, 1.07), (1.63, 3.6, .82), (-1.70, 3.84, .71),
        (-3.22, 7.64, .64), (-2.65, 8.82, .68), (-.49, 11.28, .48),
        (-4.5, 14.6, .69), (-2.91, 13.3, .74), (2.49, 14.47, .68),
        (3.19, 16.37, .77), (-6.19, 9.73, .88), (-4.84, 10.1, .62),
    ]:
        trunk = _group('Pine', xyz=(x+dx, y+dy, gh(x+dx, y+dy)-.055),
                       angles=(0, r.uniform(-.05, .05), r.random()*TAU))
        trunk.instance_type = 'COLLECTION'
        trunk.instance_collection = bpy.data.collections['tree' + str(r.randrange(5))]
        trunk.scale = (size,) * 3

    for i in range(85):
        dx, dy = r.uniform(-3.3, 2.1), r.uniform(.65, 3.9)
        if abs(dx + .27*dy) < .29*dy and dy < 1.6:
            continue
        size = r.uniform(.68, 1.15)
        frond = bpy.data.meshes['fern' + str(r.randrange(5))]
        inst(frond, (x+dx, y+dy, gh(x+dx, y+dy)-.015),
             (r.uniform(-.16, .16), 0, r.random()*TAU), size)
    for dx, dy, size in [(-.77, -.23, .81), (.81, -.003, .83), (-.85, .18, 1.15)]:
        inst(bpy.data.meshes['fern3'], (x+dx, y+dy, gh(x+dx, y+dy)-.008),
             (.05, -.1, r.random()*TAU), size)

    # Low boughs at the edges of the opening.
    for i, (dx, dy, height, turn, pitch, scale) in enumerate([
        (-3.21, 3.88, 1.58, .22, .10, .79),
        (-4.54, 6.57, 1.93, -.18, .09, 1.03),
        (-3.25, 7.6, 2.17, .54, .12, .89),
        (1.99, 7.8, 2.23, 2.77, .09, .9),
        (3.08, 9.51, 2.55, 3.45, .16, 1.05),
    ]):
        bough = _group('Bough', xyz=(x+dx, y+dy, height),
                       angles=(.12, pitch, turn))
        bough.instance_type = 'COLLECTION'
        bough.instance_collection = bpy.data.collections['br' + str(i%4)]
        bough.scale = (scale,) * 3


def _organize(bird, pad, scout, cam):
    """Make the saved scene easy to inspect and pose in Blender."""
    for title, root in [('03 | Wigand', bird), ('03 | Pad and wash', pad),
                        ('03 | Scout', scout)]:
        group = bpy.data.collections.new(title)
        col.children.link(group)
        for obj in [root, *root.children_recursive]:
            group.objects.link(obj)
            col.objects.unlink(obj)
    # Volume containers should not occlude the model in solid view.
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and obj.active_material and obj.active_material.name in (
                'fog', 'Downwash | suspended mist'):
            obj.display_type = 'WIRE'
    bird.empty_display_size = .068
    bird.select_set(True)
    bpy.context.view_layer.objects.active = bird
    cam.name = 'Camera | Launch'
    cam.data.clip_start = .01
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_camera_zoom = 4


def build():
    build_set()
    x, y, _ = CLEARING
    x += .245  # Line up the distant walker with the opening between trunks.
    g = gh(x, y)
    _understory(x, y)
    scout = _scout((14.825, 28.47))
    pad = _pad(x, y, g)
    _wash(pad)
    bird = drone()
    bird.location = (x, y, g + .347)
    bird.rotation_euler = (.122, .47, -.978)

    light('AREA', (x + .16, y + .81, g + .49), bird.location, 4.9, (.66, .79, 1), .51)
    light('AREA', (x - .55, y + .89, g + .83), bird.location, 16, (.65, .80, 1), .45)
    light('AREA', (x + .55, y - .79, g + .96), bird.location, 11, (.70, .82, 1), .75)
    # A thin reflection along the two near booms and the tips of the props.
    strip = bpy.data.lights.new('Moon | strip', 'AREA')
    strip.shape, strip.size, strip.size_y = 'RECTANGLE', .85, .156
    strip.energy, strip.color = 4.85, (.69, .84, 1)
    rim = bpy.data.objects.new(strip.name, strip)
    col.objects.link(rim)
    rim.location = (x - .053, y + .345, g + 1.22)
    rim.rotation_euler = (bird.location-rim.location).to_track_quat('-Z', 'Y').to_euler()
    rim.rotation_euler.rotate_axis('Z', .47)
    for src, aim, watts in [
        ((9, 30), (10.85, 22.7), 4600),
        ((16.7, 34), (16.4, 26.6), 8900),
        ((15, 27), (13.3, 20.6), 3300),
    ]:
        shaft(src, aim, watts)
    cam = camera((x + .304, y - 1.046, g + .435),
                 (x + .057, y, g + .309), 33, focus=bird.location, fstop=8.0)
    cam.data.dof.focus_object = bird
    _organize(bird, pad, scout, cam)


# ---- animation ---------------------------------------------------------------
_build_still = build


def _ease(t):
    t = min(1, max(0, t))
    return t*t*(3 - 2*t)


def _ramp(f, a, b):
    return _ease((f - a) / (b - a))


def _scaled(socket_owner, nt, name, frames_values):
    """Multiply what feeds socket_owner by a keyframed factor."""
    link = socket_owner.links[0]
    k = nt.nodes.new('ShaderNodeMath')
    k.operation, k.name = 'MULTIPLY', name
    nt.links.new(link.from_socket, k.inputs[0])
    nt.links.new(k.outputs[0], socket_owner)
    for f, v in frames_values:
        k.inputs[1].default_value = v
        k.inputs[1].keyframe_insert('default_value', frame=f)


def _animate():
    sc = bpy.context.scene
    prefs = bpy.context.preferences.edit
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .5
    bird = bpy.data.objects['DRONE']
    pad = bpy.data.objects['Landing pad']
    cam = sc.camera

    # The walker belongs to the next shot, where the drone finds them.
    walker = bpy.data.objects['Scout | silhouette']
    for o in [walker, *walker.children_recursive]:
        o.hide_render = True

    # Fly a world-aligned parent, so leaning is easy to reason about. Keep Astra's heading.
    hover = bird.location.copy()
    flight = _group('Flight', xyz=hover)
    for c in bird.users_collection:
        if flight.name not in c.objects:
            c.objects.link(flight)
    bird.parent, bird.location, bird.rotation_euler = flight, (0, 0, 0), (0, 0, bird.rotation_euler.z)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def lowest(objs):
        z = 1e9
        for o in objs:
            if o.type == 'MESH':
                e = o.evaluated_get(dg)
                z = min(z, min((e.matrix_world @ Vector(c)).z for c in e.bound_box))
        return z
    feet = lowest([o for o in bird.children_recursive if 'Landing foot' in o.name])
    mat_top = max((pad.matrix_world @ Vector(c)).z for o in pad.children
                  if o.name.startswith('Mat') for c in o.bound_box)
    rest = hover.z - (feet - mat_top) + .001

    x0, y0 = hover.x, hover.y
    away = Vector((x0 + .35, y0 + 1.7, rest + 2.5))

    def pose(f):
        lift = _ramp(f, 56, 98)
        climb = _ramp(f, 130, 192)**1.4
        p = Vector((x0, y0, rest + (hover.z - rest + .03)*lift))
        p = p.lerp(away, climb)
        bob = _ramp(f, 70, 100) * (1 - climb)
        p += Vector((.012*math.sin(f*.11), .01*math.sin(f*.083 + 1), .008*math.sin(f*.17)))*bob
        lean = (-.03*lift - .17*_ramp(f, 122, 150) + .07*_ramp(f, 160, 192),
                .025*math.sin(f*.07)*bob + .04*_ramp(f, 125, 150))
        return p, lean

    prefs.keyframe_new_interpolation_type = 'LINEAR'
    for f in range(1, FRAMES + 1):
        p, (rx, ry) = pose(f)
        flight.location, flight.rotation_euler = p, (rx, ry, 0)
        flight.keyframe_insert('location', frame=f)
        flight.keyframe_insert('rotation_euler', frame=f)

    # Props: still, then spinning up. A turn per frame of 0.75 rad keeps the blades readable.
    spin = [0.0]
    for f in range(2, FRAMES + 1):
        spin.append(spin[-1] + .75*_ramp(f, 24, 60))
    for label, direction in (('FL', 1), ('FR', -1), ('RL', -1), ('RR', 1)):
        rotor = bpy.data.objects['Rotor ' + label]
        phase = rotor.rotation_euler.z
        for f in range(1, FRAMES + 1):
            rotor.rotation_euler.z = phase + direction*spin[f - 1]
            rotor.keyframe_insert('rotation_euler', index=2, frame=f)

    # Solid blades at rest, blurred blades at speed.
    blade = bpy.data.materials['Smoke polycarbonate'].node_tree.nodes['Mix Shader'].inputs[0]
    for f, v in ((1, .8), (30, .8), (60, .29)):
        blade.default_value = v
        blade.keyframe_insert('default_value', frame=f)
    nt = bpy.data.materials['Shutter | smoke'].node_tree
    _scaled(nt.nodes['Mix Shader'].inputs[0], nt, 'Spin', ((1, 0), (30, 0), (60, 1)))
    nt = bpy.data.materials['Downwash | suspended mist'].node_tree
    _scaled(nt.nodes['Volume Scatter'].inputs['Density'], nt, 'Downwash',
            ((1, 0), (34, 0), (72, 1), (130, 1), (192, .35)))

    # Needles blown off the pad.
    prefs.keyframe_new_interpolation_type = 'BEZIER'
    swirl = _group('Wash swirl', pad)
    for o in [c for c in pad.children if c.name.startswith('Rotor wash | needles')]:
        o.parent = swirl
    swirl.hide_render = True
    swirl.keyframe_insert('hide_render', frame=1)
    swirl.hide_render = False
    swirl.keyframe_insert('hide_render', frame=44)
    for o in swirl.children:
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=1)
        o.hide_render = False
        o.keyframe_insert('hide_render', frame=44)
    for f, rot, xy, z in ((44, 0, .7, .45), (100, 1.1, 1.12, 1.15), (192, 2.6, 1.45, 1.7)):
        swirl.rotation_euler.z, swirl.scale = rot, (xy, xy, z)
        swirl.keyframe_insert('rotation_euler', index=2, frame=f)
        swirl.keyframe_insert('scale', frame=f)

    # Camera: aim at the drone with a little lag, and crane up as it climbs.
    aim = _group('Camera aim')
    track = cam.constraints.new('TRACK_TO')
    track.target, track.track_axis, track.up_axis = aim, 'TRACK_NEGATIVE_Z', 'UP_Y'
    start = cam.location.copy()
    end = start + Vector((.12, -.42, .38))
    look0 = Vector((x0 + .045, y0, rest + .09))
    for f in range(1, FRAMES + 1, 3):
        drone_then = pose(max(1, f - 8))[0]
        aim.location = look0 + (drone_then - Vector((x0, y0, rest)))*.82
        aim.keyframe_insert('location', frame=f)
        cam.location = start.lerp(end, _ramp(f, 60, 192))
        cam.keyframe_insert('location', frame=f)


def build():
    _build_still()
    _animate()
