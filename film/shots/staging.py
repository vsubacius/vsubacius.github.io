"""Shot-local staging. Distances are metres, +Z is up, bearings run from +Y to +X."""
import math
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import forest as F
from timeline import FPS

MASK = 'Walker alpha'


def ease(frame, start, end):
    t = min(1., max(0., (frame-start) / (end-start)))
    return t*t*(3-2*t)


def key(obj, frame, **values):
    for attr, value in values.items():
        setattr(obj, attr, value)
        obj.keyframe_insert(attr, frame=frame)


def aim(pos, target):
    return (Vector(target)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def node(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    F.col.objects.link(obj)
    obj.empty_display_size = .07
    obj.parent = parent
    return obj


def finish(obj, name, parent, xyz, material, bevel=0, angles=(0, 0, 0)):
    obj.name, obj.parent = name, parent
    obj.location, obj.rotation_euler = xyz, angles
    obj.data.materials.append(material)
    if bevel:
        b = obj.modifiers.new('Edges', 'BEVEL')
        b.width, b.segments = bevel, 4
        b.harden_normals = True
        obj.modifiers.new('Normals', 'WEIGHTED_NORMAL')
    return obj


def box(parent, name, pos, size, material, bevel=0, angles=(0, 0, 0)):
    return finish(F.cube(*size), name, parent, pos, material, bevel, angles)


def oval(parent, name, pos, radii, material, angles=(0, 0, 0), n=20):
    verts, faces = [], []
    for j in range(13):
        lat = math.pi*j/12
        for i in range(n):
            a = math.tau*i/n
            verts.append((radii[0]*math.sin(lat)*math.cos(a),
                          radii[1]*math.sin(lat)*math.sin(a), radii[2]*math.cos(lat)))
            if j:
                p, q = j*n+i, j*n+(i+1)%n
                faces.append((p-n, p, q, q-n))
    return finish(F.mesh(name, verts, faces), name, parent, pos, material, angles=angles)


def point(name, xyz, power, color, size):
    data = bpy.data.lights.new(name, 'POINT')
    data.energy, data.color, data.shadow_soft_size = power, color, size
    obj = bpy.data.objects.new(name, data)
    F.col.objects.link(obj)
    obj.location = xyz
    return obj


def project(point):
    # Store normalized screen coordinates. Composite at any output resolution.
    p = world_to_camera_view(F.sc, F.sc.camera, Vector(point))
    return (p.x, 1-p.y)


def alpha_scene(actor, camera, only=False):
    """Isolated Blender view layer with the animated actor and the same camera.

    The second scene lets the beauty retain the shared scattering volume while
    the matte has neither fog nor cover. Only the alpha channel is needed.
    """
    mask = bpy.data.scenes.new(MASK)
    mask.view_layers[0].name = MASK
    mask.render.engine = 'CYCLES'
    mask.render.film_transparent = True
    mask.render.image_settings.color_mode = 'RGBA'
    mask.cycles.use_denoising = False
    mask.cycles.max_bounces = 0
    mask.cycles.samples = 4
    mat = bpy.data.materials.new('Matte | white')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.links.new(nt.nodes.new('ShaderNodeEmission').outputs[0],
                 nt.nodes['Material Output'].inputs['Surface'])
    mask.view_layers[0].material_override = mat
    clone = camera.copy()
    clone.data = camera.data.copy()
    clone.data.dof.use_dof = False
    mask.collection.objects.link(clone)
    mask.camera = clone
    for obj in [actor, *actor.children_recursive]:
        mask.collection.objects.link(obj)
        if only:
            F.col.objects.unlink(obj)
    return mask


def position_at(f, start, velocity):
    x = start[0] + velocity[0]*(f-1)/FPS
    y = start[1] + velocity[1]*(f-1)/FPS
    return Vector((x, y, F.gh(x, y)))


def walker(frames, start, velocity):
    """Two-link legs with ground-locked feet, toe clearance and opposing arms.

    Local +Y is forward. The planted portion of each step uses a constant
    world-space foothold, including its terrain height, as the pelvis passes.
    """
    root = node('Walker')
    heading = -math.atan2(velocity[0], velocity[1])
    forward = Vector((velocity[0], velocity[1], 0)).normalized()
    right, up = Vector((forward.y, -forward.x, 0)), Vector((0, 0, 1))
    coat = F.mat('Canvas | walker', (.009, .012, .014), .88)
    chest = node('Chest', root)
    oval(chest, 'Jacket', (0, 0, .29), (.217, .152, .324), coat)
    oval(chest, 'Waist', (0, 0, .065), (.194, .134, .177), coat)
    oval(chest, 'High collar', (0, .02, .536), (.145, .129, .119), coat)
    oval(chest, 'Hood', (0, .056, .699), (.117, .132, .163), coat)
    box(chest, 'Day pack', (0, -.167, .308), (.335, .17, .39), F.web, .065)
    box(chest, 'Pack flap', (0, -.25, .32), (.25, .078, .262), coat, .034)

    limbs = {}
    for side in (-1, 1):
        # The long axes of these soft tapered segments run down local Z.
        for label, r, length in [('Thigh', .105, .454), ('Calf', .08, .452),
                                 ('Sleeve', .088, .323), ('Forearm', .067, .29)]:
            joint = node(label, root)
            oval(joint, label+' fabric', (0, 0, -length*.49),
                 (r, r*1.04, length*.5+r*.82), coat)
            limbs[side, label] = joint
        shoe = node('Ankle', root)
        box(shoe, 'Boot', (0, .047, -.026), (.142, .279, .118), F.rubber, .045)
        oval(shoe, 'Boot collar', (0, -.008, .028), (.073, .09, .088), F.rubber)
        limbs[side, 'Boot'] = shoe
        oval(limbs[side, 'Forearm'], 'Glove', (0, 0, -.312), (.057, .063, .089), F.rubber)

    def segment(joint, a, b, frame):
        key(joint, frame, location=a, rotation_euler=(b-a).to_track_quat('-Z', 'Y').to_euler())

    period = 30  # two steps
    for f in range(1, frames+1):
        pos = position_at(f, start, velocity)
        phase = math.tau*(f-1)/period
        lift = .935 - .025*math.cos(2*phase)
        pelvis = pos + up*lift + right*(.022*math.sin(phase))
        key(chest, f, location=pelvis, rotation_euler=(-.096, .034*math.sin(phase),
                                                       heading+.09*math.cos(phase)))
        for s in (-1, 1):
            t = (f-1)/period + (0 if s > 0 else .5)
            u = t % 1
            mid = f + (.28-u)*period
            a = position_at(mid, start, velocity)
            b = position_at(mid+period, start, velocity)
            foot = a.lerp(b, ease(u, .56, 1.)) + right*(s*.102)
            swing = math.sin(math.pi*max(0, (u-.56)/.44))**2
            foot.z = F.gh(foot.x, foot.y) + .088 + .13*swing
            key(limbs[s, 'Boot'], f, location=foot, rotation_euler=(-.28*swing, 0, heading))
            hip = pelvis + right*(s*.102)
            axis = foot-hip
            # Analytic IK in the plane of travel, knee bending forward.
            bend = right.cross(axis).normalized()
            knee = (hip+foot)*.5 + bend*math.sqrt(max(0, .457**2-axis.length_squared/4))
            segment(limbs[s, 'Thigh'], hip, knee, f)
            segment(limbs[s, 'Calf'], knee, foot, f)
            shoulder = pelvis + right*(s*.205) + up*.46 + forward*.046
            arm = -.42*s*math.cos(phase-.13)
            elbow = shoulder + .323*(forward*math.sin(arm)-up*math.cos(arm)) + right*(s*.036)
            hand = elbow + .29*(forward*math.sin(arm+.41)-up*math.cos(arm+.41))
            segment(limbs[s, 'Sleeve'], shoulder, elbow, f)
            segment(limbs[s, 'Forearm'], elbow, hand, f)
    return root
