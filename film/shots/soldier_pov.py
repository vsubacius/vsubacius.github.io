"""Head-height XR view. A real granite ledge separates the observer and walker."""
import math
import random

import bpy
from mathutils import Vector, noise

import forest as F
from shots.staging import aim, alpha_scene, ease, key, position_at, project, walker

FRAMES = 240
EXPOSURE = .44
START, SPEED = (-4.73, 11.87), (.62, -.05)


def outcrop():
    granite = F.mat('Fissured granite', (.032, .036, .039), .86,
                    bump=(14, .91, (1.4, 1.1, 2.3)), var=((.112, .115, .12), 3.8))
    moss = F.mat('Lichen and moss', (.022, .04, .009), .84,
                 bump=(64, .85, (1, 1, 2)), var=((.083, .108, .044), 11.5))
    rock = F.mat('Wet stone', (.028, .033, .039), .52,
                 bump=(46, .59, (1, 1, 1)), var=((.088, .094, .091), 3))

    def block(label, base, length, depth, height, slope, seed):
        # Superellipsoid fractured into a steep face, a shoulder and a mossy crown.
        def power(v, p):
            return math.copysign(abs(v)**p, v)
        nx, nz = 124, 60
        verts, faces, patches = [], [], []
        for j in range(nz+1):
            a = math.pi*(j/nz-.5)
            r = power(math.cos(a), .42)
            for k in range(nx):
                b = math.tau*k/nx
                x = r*power(math.cos(b), .57)
                y = r*power(math.sin(b), .63)
                z = power(math.sin(a), .54)
                p = Vector((x*length, y*depth, z*height*.5))
                q = Vector((seed, .8, 1.41))+p
                n = noise.fractal(q*1.33, .83, 2, 5)
                crack = abs(noise.noise(q*2.75))
                chip = .104*n - .058*max(0, 1-14*crack)
                p.x += x*chip+.19*z*depth
                p.y += y*chip+.13*z*depth
                p.z += .5*height + slope*x + chip
                verts.append(p)
                if j:
                    u, v = j*nx+k, j*nx+(k+1)%nx
                    faces.append((u-nx, v-nx, v, u))
                    patches.append(1 if z+.68*n > .59 else 2 if n < -.19 else 0)
        obj = F.mesh(label, verts, faces, granite)
        obj.data.materials.append(moss)
        obj.data.materials.append(rock)
        obj.data.polygons.foreach_set('material_index', patches)
        obj.location = base
        return obj

    block('Cover | granite bluff', (-.04, 7.72, -.32), 2.39, 1.03, 2.59, -.19, 3)
    block('Cover | left slab', (-2.06, 7.39, -.21), 1.19, .86, 1.86, .31, 22)
    block('Cover | toe', (.81, 6.96, -.26), 1.32, .72, 1.03, .31, 8)
    block('Cover | split', (1.85, 7.98, -.24), 1.16, 1.19, 1.59, -.32, -3)
    rng = random.Random(420)
    # Smaller pieces of scree, low ferns and tufts emerging from the seams.
    for k in range(6):
        block('Scree', (-2.1+.7*k, rng.uniform(6.05, 6.44), -.11),
              rng.uniform(.33, .85), .36, rng.uniform(.31, .68), .12, k*1.7)
    for k in range(15):
        dx = rng.uniform(-1.65, 1.38)
        F.inst(bpy.data.meshes['fern'+str(k%5)], (dx, 7.61, 2.22-.09*dx),
               (.08, 0, rng.random()*math.tau), rng.uniform(.36, .77))
    for k in range(24):
        x, y = rng.uniform(-3.05, 3.03), rng.uniform(5.62, 6.9)
        F.inst(bpy.data.meshes['fern'+str(k%5)], (x, y, F.gh(x, y)-.015),
               (0, 0, rng.random()*math.tau), rng.uniform(.7, 1.55))


def forest_edge():
    # The set originally looks north. Continue its silhouettes along the
    # western edge reached by the opening head turn.
    rng = random.Random(25)
    for i, (x, y) in enumerate([(-3.1, 1.04), (-5.7, 2.9), (-6.6, .86), (-9, 2),
                                (-12.3, .57), (-11, 3.5), (-13.7, 2.5), (-17, 1),
                                (-19.4, 3.76), (-14, 4), (-18, 5.5), (-21, .38)]):
        trunk = bpy.data.objects.new('Western edge', None)
        F.col.objects.link(trunk)
        trunk.instance_type = 'COLLECTION'
        trunk.instance_collection = bpy.data.collections['tree'+str(i%5)]
        trunk.location = (x, y, F.gh(x, y)-.06)
        trunk.rotation_euler = (0, rng.uniform(-.04, .04), rng.uniform(0, math.tau))
        trunk.scale = (rng.uniform(.78, 1.13),)*3
    F.shaft((-14, 11), (-11, 2.3), 9400)


def eye(f):
    turn = ease(f, 73, 145)
    angle = math.radians(-66+64.3*turn+2.1*ease(f, 148, 240))
    angle += .003*math.sin(.059*f)
    pos = Vector((.085*math.sin(angle)+.007*math.sin(f*.041), 1.62+.085*math.cos(angle),
                  F.gh(0, 1.7)+1.642+.011*math.sin(.051*f)))
    look = pos+Vector((math.sin(angle), math.cos(angle),
                       -.083+.022*math.sin(math.pi*turn)+.004*math.sin(f*.082)))*10
    return pos, look


def build():
    F.build_set()
    outcrop()
    forest_edge()
    actor = walker(FRAMES, START, SPEED)
    F.shaft((-11, 23), (-9, 9), 11200)
    F.shaft((-6, 21), (-5.6, 9.4), 8600)
    F.shaft((-2, 19), (.3, 10.4), 12800)
    F.shaft((3, 18), (2.9, 7.5), 11400)
    F.light('AREA', (-2, 6.6, 5.1), (0, 7.65, 1), 43, (.56, .72, 1), 2.1)
    F.light('AREA', (3.3, 5.17, 3.85), (-1, 7.4, 1), 64, (.55, .69, .90), 1.55)
    cam = F.camera(*eye(1), lens=29, fstop=5.6)
    for f in range(1, FRAMES+1):
        pos, look = eye(f)
        rot = aim(pos, look)
        rot.rotate_axis('Z', .006*math.sin(.048*f)+.018*math.sin(math.pi*ease(f, 73, 145)))
        key(cam, f, location=pos, rotation_euler=rot)
    alpha_scene(actor, cam, only=True)


def layers(f):
    center = position_at(f, START, SPEED)
    return dict(shot='soldier_pov', frame=f, mask=f >= 140,
                anchor=project(center+Vector((0, 0, 1.81))),
                distance=(F.sc.camera.location-center-Vector((0, 0, .91))).length)
