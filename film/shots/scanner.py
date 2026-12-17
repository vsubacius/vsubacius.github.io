"""Shots 1 and 2: the scanner on its tree, with a person walking in the distance. This is the reference look."""
from forest import *

FRAMES = 192      # 8 s at 24 fps
EXPOSURE = 1.0

def build():
    build_set(); person(); root = scanner()
    light('AREA', (2.6, .9, 2.9), (0, -.2, 1.35), 48, (.6, .78, 1), .5)       # rim on the trunk
    light('AREA', (2.2, -2.6, 3.0), (.1, -.3, 1.3), 19, (.58, .74, 1), .9)    # soft key on the scanner
    for src, aim, w in [((-3.2, 19), (-1.6, 7), 11400), ((.6, 21), (.2, 10.5), 15400), ((4.2, 19), (2.9, 7.5), 11400), ((-7, 20), (-4.2, 8), 8400)]:
        shaft(src, aim, w)
    cam = camera((1.2, -1.6, 1.36), (.62, 0, 1.25), 30, focus=root.location)
    # slow push in
    end = cam.location.copy(); cam.location = (1.42, -2.1, 1.40); cam.keyframe_insert('location', frame=1)
    cam.location = end; cam.keyframe_insert('location', frame=FRAMES)
    t = bpy.data.objects.new('focus', None); t.location = root.location; col.objects.link(t); cam.data.dof.focus_object = t
