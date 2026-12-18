"""Approval poses. From repo root run blender -b -P film/shots/hero.py -- rest /tmp/rest.png"""
import sys
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

FILM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILM))
from shots import drone_launch
from forest import sc, mat, col


def separate():
    frame = bpy.data.objects['Wigand | mm']
    for obj in frame.children:
        name = obj.name
        if name.startswith('Boom'):
            for child in obj.children:
                if child.type == 'EMPTY':
                    child.location.z += 46
        elif name.startswith(('Upper', 'TPU | camera', 'TPU | accessory', 'Socket screw', 'Hex recess')):
            obj.location.z += 193
        elif name.startswith(('FPV', 'Status', 'Data |')):
            obj.location += Vector((0, -62, 157))
        elif name.startswith(('GPS |', 'TPU | GPS', 'TPU | tail', 'VTX aerial')):
            obj.location += Vector((0, 65, 87))
        elif name.startswith(('Video module', 'Cooling')):
            obj.location += Vector((0, 35, 118))
        elif name.startswith(('XT60', 'Battery lead')):
            obj.location.z += 45
        elif name.startswith(('Camera loom', 'GPS loom')):
            obj.location.z += 136
        elif name.startswith(('4 in', 'Flight', 'Isolation', 'Isolator', 'PCB', 'Solder', 'FET', 'IC', 'USB')):
            obj.location.z += 145 if obj.location.z > 0 else 99


def studio(pose):
    drone_launch.STILL_SWEEP = pose == 'lift'
    bird = drone_launch.drone()
    bird.location.z = .155 if pose == 'lift' else .0324
    if pose == 'exploded':
        separate()
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(mat('Seamless', (.45,.52,.46)))
    target = Vector((0,0,dict(rest=.078, exploded=.15, lift=.184)[pose]))
    offset = dict(rest=(.56,-.81,.38), exploded=(1.11,-.49,.257), lift=(.72,-.88,.285))[pose]
    cam = sc.camera
    cam.location = target + Vector(offset)
    cam.rotation_euler = (-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = 57
    cam.data.shift_x = -.115 if pose == 'rest' else 0
    for loc, power, size in [((.55,-.6,1),22,1.2), ((-.6,.5,.75),17,.85)]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        lamp = bpy.context.object
        lamp.rotation_euler = (-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy = power * .37
        lamp.data.size = size


def render(pose, path):
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 8
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 1280,720
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new('Day')
    sc.world.color = (.64,.68,.73)
    bpy.ops.object.camera_add()
    sc.camera = bpy.context.object
    (swarm if pose == 'swarm' else studio)(pose)
    sc.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)


def swarm(_):
    data = json.loads((FILM.parent / 'assets/sortie.json').read_text())
    xy, parents, channels, jammer, jammed, squads, attached, alive = data['frames'][7]
    cam = sc.camera
    cam.location = (2.5, 2.5, 10)
    cam.rotation_euler = (0,0,0)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 9.65

    def pigment(code):
        rgb = tuple(((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(code))
        m = mat(code, (0,0,0))
        bsdf = m.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Specular IOR Level'].default_value = 0
        bsdf.inputs['Emission Color'].default_value = (*rgb,1)
        bsdf.inputs['Emission Strength'].default_value = 1
        return m

    land, grid, ink, blue, pink, yellow = map(pigment,
        ['d3e2cb','b7cab0','14263a','134b93','a01860','f4dc5c'])

    def line(points, width, color, z=.01):
        curve = bpy.data.curves.new('Trace','CURVE')
        curve.dimensions = '3D'
        curve.bevel_depth = width/2
        curve.bevel_resolution = 1
        path = curve.splines.new('POLY')
        path.points.add(len(points)-1)
        for p, xy in zip(path.points, points):
            p.co = (*xy,z,1)
        curve.materials.append(color)
        col.objects.link(bpy.data.objects.new('Trace',curve))

    def dot(p, radius, color, sides=32, z=.04):
        bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius,
            depth=.016, location=(*p,z), rotation=(0,0,math.pi/4 if sides==4 else 0))
        bpy.context.object.data.materials.append(color)

    def km(p):
        return Vector(p)*.001

    def pairs(raw):
        return [km(raw[i:i+2]) for i in range(0,len(raw),2)]

    bpy.ops.mesh.primitive_plane_add(size=30)
    bpy.context.object.data.materials.append(land)
    for i in range(-6,17):
        t = i*.5
        line([(t,-1),(t,6)],.006,grid)
        line([(-3,t),(8,t)],.006,grid)
    j = km(jammer)
    line([j + Vector((math.cos(i*math.pi/128),math.sin(i*math.pi/128)))*data['r']*.001
          for i in range(257)],.021,pink,.021)
    dot(j,.085,pink)
    dot(j,.039,land,z=.06)
    cp = km(data['cp'])
    dot(cp,.078,blue)
    for axis in (Vector((.135,0)),Vector((0,.135))):
        line([cp-axis,cp+axis],.022,blue,.035)
    u = pairs(xy)
    for i,p in enumerate(pairs(squads)+list(map(km,data['shelters']))):
        dot(p,.05 if i<4 else .099,ink,4 if i<4 else 3)
        if i>=4:
            dot(p,.073,yellow,3,.06)
        k = attached[i]
        if k>=0 and alive[k]:
            n = max(1,round((p-u[k]).length/.063))
            for a in range(n):
                line([p.lerp(u[k],a/n),p.lerp(u[k],(a+.55)/n)],.009,ink,.029)
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    sun.rotation_euler = (.4,-.4,0)
    sun.data.energy = 2
    bird = drone_launch.drone()
    group = bpy.data.collections.new('Wigand symbol')
    for obj in [bird,*bird.children_recursive]:
        group.objects.link(obj)
        col.objects.unlink(obj)
    for i,p in enumerate(u):
        if not alive[i]:
            continue
        symbol = bpy.data.objects.new('UAV',None)
        col.objects.link(symbol)
        symbol.instance_type = 'COLLECTION'
        symbol.instance_collection = group
        symbol.location = (*p,.14)
        symbol.scale = (1.24,)*3
        k = parents[i]
        if k>=0:
            q = cp if k==6 else u[k]
            color = pink if channels[i] in jammed else blue
            line([p,q],.02,color,.041)
            dot(p.lerp(q,.42),.032,color,z=.058)


if __name__ == '__main__':
    render(*sys.argv[sys.argv.index('--')+1:])
