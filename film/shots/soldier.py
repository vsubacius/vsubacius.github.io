"""A helmeted observer. Only the optics, cloth edges and helmet rim catch light."""
import math
import bpy
from mathutils import Vector
import forest as F
from shots.staging import aim, box, key, node, oval, point

FRAMES = 72
EXPOSURE = -3.33


def piping(parent, points, thickness, material, name='Binding'):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = thickness
    data.bevel_resolution = 2
    line = data.splines.new('POLY')
    line.points.add(len(points)-1)
    for p, v in zip(line.points, points):
        p.co = (*v, 1.)
    obj = bpy.data.objects.new(name, data)
    obj.parent = parent
    data.materials.append(material)
    F.col.objects.link(obj)


def panel(parent, name, grid, material, thickness):
    n = len(grid[0])
    faces = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i)
             for j in range(len(grid)-1) for i in range(n-1)]
    obj = F.mesh(name, [p for row in grid for p in row], faces, material)
    obj.parent = parent
    obj.modifiers.new('Edge thickness', 'SOLIDIFY').thickness = thickness
    return obj


def helmet(head, finish_mat):
    dome = []
    for j in range(19):
        lat = (.003+.497*j/18)*math.pi
        row = []
        for i in range(81):
            a = math.tau*i/80
            s, c = math.sin(a), math.cos(a)
            # The sides sweep up around the ear cups. The neck skirt dips at the back.
            z = .066+.142*math.cos(lat) + (.034*abs(s)**4-.087*max(0, -c))*math.sin(lat)**5
            row.append((.156*s*math.sin(lat), .009-.191*c*math.sin(lat), z))
        dome.append(row)
    panel(head, 'Composite shell', dome, finish_mat, .008)
    piping(head, dome[-1], .007, F.rubber, 'Helmet lip')
    for s in (-1, 1):
        piping(head, [row[10*s] for row in dome[3:]], .0022, F.web)
        oval(head, 'Ear seal', (.127*s, .016, .004), (.027, .057, .079), F.rubber)
        oval(head, 'Headset', (.146*s, .014, .005), (.027, .049, .067), F.poly)
        box(head, 'Ear cup plate', (.168*s, .016, .006), (.013, .055, .076), F.rubber, .006)
        box(head, 'ARC rail', (.149*s, .011, .105), (.013, .125, .031), F.poly, .006,
            (-.1, 0, 0))
        for i in range(6):
            box(head, 'Rail recess', (.156*s, .047-.015*i, .104+.0015*i),
                (.003, .007, .014), F.rubber, .001)
        for y in (-.04, .039):
            piping(head, [(.15*s, .009, .106), (.165*s, y, .058),
                          (.161*s, y, .012)], .004, F.poly)
        piping(head, [(.119*s, -.026, -.009), (.10*s, -.052, -.082),
                      (.062*s, -.096, -.139)], .0095, F.web)
    box(head, 'Shroud base', (0, -.172, .119), (.092, .024, .081), F.poly, .011,
        (-.35, 0, 0))
    box(head, 'Mount', (0, -.19, .116), (.055, .022, .048), F.rubber, .006, (-.35, 0, 0))
    box(head, 'Counterweight', (0, .187, .064), (.154, .052, .082), F.web, .015)


def optics(head):
    tint = F.mat('XR | smoked lens', (.003, .012, .017), .13, .74)
    trace = F.led.copy()
    trace.name = 'XR | internal reflection'
    emission = next(n for n in trace.node_tree.nodes if n.type == 'EMISSION')
    emission.inputs[0].default_value = (.16, .79, 1, 1)
    grid = []
    for j in range(7):
        v = j/6
        row = []
        for i in range(65):
            a = (i/32-1)*1.15
            z = .045 - v*(.061-.014*abs(a)**3-.015*math.exp(-a*a*48))
            row.append(((.143-.007*v)*math.sin(a), -(.168-.008*v)*math.cos(a)-.008, z))
        grid.append(row)
    panel(head, 'Wraparound waveguide', grid, tint, .003)
    piping(head, grid[0], .0055, F.poly, 'Brow')
    piping(head, grid[-1], .0022, F.rubber)
    def lip(row):
        return [(x*1.033, y*1.033, z) for x, y, z in row]
    piping(head, lip(grid[1][3:-3]), .00145, trace, 'Optical seam')
    for s in (-1, 1):
        piping(head, lip(grid[-2][4:22] if s < 0 else grid[-2][-22:-4]), .00094, trace)
        box(head, 'Display temple', (.132*s, -.066, .029), (.021, .078, .025), F.poly, .006)
        box(head, 'Power indicator', (.143*s, -.076, .032), (.001, .014, .002), trace)
    for f, strength in [(1, 0), (18, 0), (29, 14), (38, 7), (72, 8)]:
        key(emission.inputs[1], f, default_value=strength)
    for i, pos in enumerate([(-.10, -.126, -.027), (-.083, -.158, .063), (.076, -.14, -.009)]):
        lamp = point('XR | spill', pos, 0, (.19, .78, 1), .025)
        lamp.parent = head
        for f, energy in [(1, 0), (18, 0), (29, .97), (38, .45), (72, .52)]:
            key(lamp.data, f, energy=energy*(1.98 if i == 1 else 2.9))


def uniform(root):
    oval(root, 'Field jacket', (0, 0, 1.18), (.255, .18, .401), F.cloth)
    oval(root, 'Raised collar', (0, .003, 1.453), (.181, .173, .111), F.web)
    box(root, 'Plate carrier', (0, -.067, 1.212), (.412, .308, .423), F.web, .053)
    box(root, 'Pack', (0, .219, 1.243), (.435, .259, .608), F.web, .077)
    box(root, 'Top pouch', (0, .272, 1.474), (.412, .245, .165), F.cloth, .049)
    for s in (-1, 1):
        oval(root, 'Shoulder', (.242*s, -.009, 1.284), (.123, .156, .224), F.cloth,
             (0, -.21*s, 0))
        box(root, 'Upper pocket', (.341*s, -.014, 1.247), (.056, .19, .166), F.web, .021)
        box(root, 'Pack strap', (.174*s, -.047, 1.426), (.09, .361, .077), F.web, .022,
            (.33, 0, 0))
        box(root, 'Harness', (.169*s, -.2, 1.292), (.079, .046, .252), F.poly, .013,
            (.26, 0, 0))
        box(root, 'Buckle', (.166*s, -.235, 1.303), (.083, .03, .06), F.poly, .008)
        for j in range(4):
            box(root, 'Webbing', (.172*s, -.16+j*.067, 1.438+.022*j),
                (.087, .022, .014), F.cloth, .005, (.32, 0, 0))
    for i in range(3):
        box(root, 'Field pouch', (-.132+i*.132, -.229, 1.136), (.12, .079, .203), F.web, .019)


def build():
    F.build_set()
    g = F.gh(0, 1.70)
    root = node('Observer')
    root.location = (0, 1.70, g)
    root.rotation_euler.z = .97
    uniform(root)
    head = node('Helmet and glasses', root)
    head.location = (0, -.042, 1.627)
    head.rotation_euler = (.046, 0, .075)
    oval(head, 'Balaclava', (0, 0, -.01), (.121, .139, .176), F.cloth)
    oval(head, 'Face wrap', (0, -.068, -.074), (.103, .089, .094), F.web)
    helmet(head, F.mat('Helmet ceramic', (.019, .027, .031), .43, .22,
                       bump=(280, .21, (1, 1, 1))))
    optics(head)
    focus = Vector((.043, 1.592, g+1.64))
    F.light('AREA', (-.76, 2.67, g+2.36), focus, 101, (.47, .72, 1), .47)
    F.light('AREA', (1.2, 2.04, g+2.01), focus, 44, (.52, .74, 1), .39)
    F.shaft((-.3, 16), (.4, 8.1), 3000)
    pos = Vector((.14, .42, g+1.61))
    target = Vector((.128, 1.69, g+1.576))
    cam = F.camera(pos, target, 38, focus, 4.)
    for f, delta in [(1, 0), (FRAMES, .05)]:
        p = pos+Vector((delta*.3, delta, 0))
        key(cam, f, location=p, rotation_euler=aim(p, target))
        key(cam.data.dof, f, focus_distance=(p-focus).length)
