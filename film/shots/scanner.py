"""The scanner, a passing walker, then a change in focus."""
import math

import bpy
from mathutils import Vector
import forest as F
from shots.staging import (aim, alpha_scene, ease, key, position_at, project, walker)

FRAMES = 192
EXPOSURE = 1.
START, SPEED = (-3.95, 11.65), (.77, -.046)
BEATS = (5, 53, 101)
HIT = 141
ORIGIN = Vector((0, 0, 0))


def radius(frame):
    beat = max((f for f in BEATS if f <= frame), default=frame)
    return (frame-beat) * (position_at(HIT, START, SPEED).xy-ORIGIN.xy).length / (HIT-BEATS[-1])


def bark_echo():
    # A narrow return on the real bark when the moving front intersects a trunk.
    nt = F.barkfar.node_tree
    xyz = nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    dist = nt.nodes.new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    nt.links.new(xyz, dist.inputs[0])
    dist.inputs[1].default_value = ORIGIN
    diff = nt.nodes.new('ShaderNodeMath')
    diff.operation = 'SUBTRACT'
    nt.links.new(dist.outputs['Value'], diff.inputs[0])
    for f in range(1, FRAMES+1):
        key(diff.inputs[1], f, default_value=radius(f))
    ab = nt.nodes.new('ShaderNodeMath')
    ab.operation = 'ABSOLUTE'
    nt.links.new(diff.outputs[0], ab.inputs[0])
    fall = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(ab.outputs[0], fall.inputs[0])
    fall.inputs[2].default_value = .108
    fall.inputs[3].default_value = .026
    fall.inputs[4].default_value = 0
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Emission Color'].default_value = (.12, .73, 1, 1)
    nt.links.new(fall.outputs[0], bsdf.inputs['Emission Strength'])


def build():
    F.build_set()
    root = F.scanner()
    bpy.context.view_layer.update()
    ORIGIN[:] = root.matrix_world @ Vector((0, -.058, 0))
    bark_echo()
    actor = walker(FRAMES, START, SPEED)
    F.light('AREA', (2.6, .9, 2.9), (0, -.2, 1.35), 48, (.6, .78, 1), .5)
    F.light('AREA', (2.2, -2.6, 3), (.1, -.3, 1.3), 19, (.58, .74, 1), .9)
    for src, dest, watts in [((-3.2, 19), (-1.6, 7), 11400), ((.6, 21), (.2, 10.5), 15400),
                             ((4.2, 19), (2.9, 7.5), 11400), ((-7, 20), (-4.2, 8), 8400)]:
        F.shaft(src, dest, watts)
    cam = F.camera((1.42, -2.1, 1.40), (.72, 0, 1.25), 30)
    emitter = next(n for n in F.led.node_tree.nodes if n.type == 'EMISSION')
    for frame, color, power in [(1, (.13, .74, 1, 1), 1.55), (HIT-1, (.13, .74, 1, 1), 1.55),
                                (HIT+3, (1, .23, .025, 1), 7), (FRAMES, (1, .23, .025, 1), 7)]:
        key(emitter.inputs[0], frame, default_value=color)
        key(emitter.inputs[1], frame, default_value=power)
    for f in range(1, FRAMES+1):
        t = ease(f, 1, FRAMES)
        pos = Vector((1.42, -2.1, 1.40)).lerp(Vector((1.2, -1.6, 1.36)), t)
        key(cam, f, location=pos, rotation_euler=aim(pos, (.71-.09*t, 0, 1.25)))
        distance = (pos-position_at(f, START, SPEED)-Vector((0, 0, 1))).length
        rack = ease(f, HIT-12, HIT+2)*(1-ease(f, HIT+20, HIT+34))
        near = (pos-ORIGIN).length
        # Linear in dioptres.
        key(cam.data.dof, f, focus_distance=1/((1-rack)/near+rack/distance),
            aperture_fstop=3.2-.75*rack)
    alpha_scene(actor, cam)


def layers(f):
    root = bpy.data.objects['scan'].matrix_world
    pts = []
    r = radius(f)
    if .01 < r < 14:
        cam = F.sc.camera
        sight = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        drop = .96*(1-math.exp(-r*.68))
        # Back semicircle only. Occlusion and haze weighting are applied in post.
        for i in range(193):
            a = math.pi*i/192
            p = ORIGIN + Vector((r*math.cos(a), r*math.sin(a), -drop))
            if (p-cam.location).dot(sight) > .08:
                pts.append(project(p))
    t = ease(f, HIT+31, HIT+47)
    return dict(shot='scanner', frame=f, arc=pts, radius=r, hit=HIT,
                mask=HIT-2 <= f <= HIT+23,
                led=project(root @ Vector((.04, -.061, -.066))),
                pulse=project(root @ Vector((.038, -.034, .106 + .33*t))))
