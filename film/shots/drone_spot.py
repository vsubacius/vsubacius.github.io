"""A hover at the canopy break followed by a cut to the downward gimbal."""
import math

import bpy
from mathutils import Vector
import forest as F
from shots.drone_launch import drone
from shots.staging import aim, alpha_scene, ease, key, position_at, project, walker
from timeline import CUT

FRAMES = 168
EXPOSURE = -.35
START, SPEED = (-2.76, 11.58), (.655, -.07)


def flight(f):
    if f >= CUT:
        return Vector((.60+.042*math.sin(f*.055), 6.47+.0007*f, 3.94+.033*math.cos(.064*f)))
    return Vector((1.08+.057*math.sin(f*.061), 1.78+.0008*f,
                   10.64+.053*math.sin(f*.121)))


def build():
    F.build_set()
    quad = drone()
    actor = walker(FRAMES, START, SPEED)
    cam = F.camera((0, 4, 13.4), flight(1), 17, fstop=5.6)
    # Cut forward in time to a lower hover inside the break in the boughs.
    # Keep the gimbal just under the airframe for the whole downward view.
    F.light('AREA', (.43, 2.87, 11.67), flight(1), 17, (.63, .79, 1), .65)
    F.light('AREA', (2.08, .50, 12.01), flight(1), 11, (.65, .79, 1), 1.08)
    F.shaft((-3.1, 19), (-.5, 9.5), 9400)
    F.shaft((3, 22), (2.2, 13), 14500)
    F.light('AREA', (1.45, 11.85, 4.05), (0, 11, 0), 410, (.62, .8, 1), 4.1)
    for label, direction in [('FL', 1), ('FR', -1), ('RL', -1), ('RR', 1)]:
        rotor = bpy.data.objects['Rotor '+label]
        phase = rotor.rotation_euler.z
        for f in range(1, CUT+1):
            key(rotor, f, rotation_euler=(0, 0, phase+direction*f*.75))
    for f in range(1, FRAMES+1):
        p = flight(f)
        key(quad, f, location=p, rotation_euler=(.094+math.sin(f*.13)*.025,
                                               .174+.035*math.cos(f*.15), -.86+.0018*f))
        if f < CUT:
            t = (f-1)/(CUT-2)
            pos = Vector((1.73-.78*t, -.37+.34*t, 11.32+.24*t))
            look = Vector((1.19-.1*t, 1.78, 10.65))
            lens = 43
        else:
            t = ease(f, CUT, CUT+63)
            pos = p-Vector((0, 0, .12))
            ground = position_at(f, START, SPEED)
            # Ease from a wider establishing view into the walking lane.
            look = Vector((ground.x*(.46+.4*t)+.37*(1-t), 11.25, .88))
            lens = 18+5*t
        key(cam, f, location=pos, rotation_euler=aim(pos, look))
        key(cam.data, f, lens=lens)
        key(cam.data.dof, f, focus_distance=(pos-(p if f < CUT else look)).length,
            aperture_fstop=5.6 if f < CUT else 10.)
    alpha_scene(actor, cam)


def layers(f):
    info = dict(shot='drone_spot', frame=f, mask=f >= CUT)
    if f >= CUT:
        center = position_at(f, START, SPEED)+Vector((0, 0, .91))
        info.update(anchor=project(center), distance=(F.sc.camera.location-center).length)
    return info
