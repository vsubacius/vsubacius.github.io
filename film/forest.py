"""The shared night forest for the Overwatch film. Units are metres, z is up.

Every shot uses this one set, so light, fog and trees match when the clips are cut together.
Build it with build_set(), then add what the shot needs. See shots/ for examples.
"""
import bpy, math, random, numpy as np
from mathutils import Vector, noise

SCANNER_TREE = (0.0, 0.0)          # the scanner is strapped to this trunk at z = 1.36
PERSON = (0.46, 11.4)              # where the detected person walks
CLEARING = (14.0, 14.0, 3.6)       # x, y, radius: the drone's launch spot
MOON = (-1.5, 26, 15)              # the moon shines from here towards the origin

random.seed(7); rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection
R=random.uniform
def mesh(name,v,f,mat=None,smooth=True,link=True):
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if mat: m.materials.append(mat)
    o=bpy.data.objects.new(name,m)
    if link: col.objects.link(o)
    return o
def mat(name,base,rough=.8,metal=0,bump=None,var=None,trans=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=n.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*base,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    tc=n.new('ShaderNodeTexCoord')
    if bump:
        scale,strength,stretch=bump; mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; l.new(tc.outputs['Object'],mp.inputs[0])
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=9; l.new(mp.outputs[0],t.inputs['Vector'])
        bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=strength; bp.inputs['Distance'].default_value=.02; l.new(t.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
    if var:
        c2,sc2=var; t2=n.new('ShaderNodeTexNoise'); t2.inputs['Scale'].default_value=sc2; t2.inputs['Detail'].default_value=6; l.new(tc.outputs['Object'],t2.inputs['Vector'])
        r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.38; r.color_ramp.elements[1].position=.64; r.color_ramp.elements[0].color=(*base,1); r.color_ramp.elements[1].color=(*c2,1); l.new(t2.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color'])
    if trans: b.inputs['Transmission Weight'].default_value=trans
    return m

# ---- materials
bark=mat('bark',(.055,.038,.026),.92,bump=(22,.9,(1,1,.25)),var=((.12,.10,.082),5))
barkfar=mat('barkfar',(.04,.03,.022),.95,bump=(9,1,(1,1,.15)))
soil=mat('soil',(.018,.013,.009),.95,bump=(30,1,(1,1,1)),var=((.03,.04,.012),1.3))
litter=mat('litter',(.10,.052,.022),.75,var=((.035,.02,.011),9))
fern=mat('fern',(.035,.085,.018),.5,var=((.06,.12,.03),4)); fern.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.0
needle=mat('needle',(.018,.045,.018),.6)
poly=mat('poly',(.022,.027,.024),.48,bump=(420,.12,(1,1,1)))
rad=mat('radome',(.006,.007,.008),.16)
steel=mat('steel',(.35,.36,.37),.32,1)
web=mat('web',(.012,.013,.012),.85,bump=(260,.6,(1,1,6)))
rubber=mat('rubber',(.008,.008,.009),.55)
cloth=mat('cloth',(.02,.02,.024),.9)
led=bpy.data.materials.new('led'); led.use_nodes=True; nt=led.node_tree; nt.nodes.clear(); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(.25,.85,1,1); e.inputs[1].default_value=9; o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0],o.inputs[0])

# ---- helpers
def gh(x,y): return .16*noise.noise(Vector((x*.22,y*.22,0)))*2+.05*noise.noise(Vector((x*1.1,y*1.1,3)))+.018*noise.noise(Vector((x*5,y*5,9)))
def cube(sx,sy,sz):
    v=[(a*sx/2,b*sy/2,c*sz/2) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    return mesh('c',v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],None,False)
def cyl(r,h,n=48,r2=None):
    r2=r if r2 is None else r2; v=[(q*math.cos(6.2832*i/n),q*math.sin(6.2832*i/n),z) for z,q in((-h/2,r),(h/2,r2)) for i in range(n)]
    return mesh('y',v,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))],None)
def cone(v,f,a,b,r0,r1,n=6):
    a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.cross(Vector((0,0,1)) if abs(d.z)<.9 else Vector((1,0,0))).normalized(); w=d.cross(u); s=len(v)
    for i in range(n): t=6.283*i/n; q=u*math.cos(t)+w*math.sin(t); v+=[tuple(a+q*r0),tuple(b+q*r1)]
    for i in range(n): k=(i+1)%n; f.append((s+2*i,s+2*k,s+2*k+1,s+2*i+1))
def inst(me,loc,rot=(0,0,0),s=1):
    o=bpy.data.objects.new('i',me); o.location=loc; o.rotation_euler=rot; o.scale=(s,)*3; col.objects.link(o); return o
def light(t,loc,tgt,energy,c,size):
    d=bpy.data.lights.new('l',t); d.energy=energy; d.color=c
    if t=='SUN': d.angle=size
    else: d.shape='DISK'; d.size=size
    o=bpy.data.objects.new('l',d); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); col.objects.link(o)

# ---- the set
def build_set():
    """Trees, ground, ferns, fog, moon and sky."""
    # hero trunk, real displaced bark
    A,Z=420,760; ht=4.6; v=[]
    for j in range(Z+1):
        z=-.15+ht*j/Z
        for i in range(A):
            a=2*math.pi*i/A; ca,sa=math.cos(a),math.sin(a)
            w=noise.noise(Vector((ca*2.2,sa*2.2,z*1.7)))
            p=Vector((ca*4.6+w*.5,sa*4.6+w*.5,z*1.55+.5*w))
            d,_=noise.voronoi(p); plate=min(1,max(0,(d[1]-d[0])*3.0))
            r=.30-.018*z+.10*math.exp(-max(z,0)*3.2)*(1+.6*math.cos(a*5+1))+.017*(plate-.5)+.006*noise.fractal(Vector((ca*14,sa*14,z*6)),.8,2,4)
            v.append((r*ca,r*sa,z))
    f=[(j*A+i,j*A+(i+1)%A,(j+1)*A+(i+1)%A,(j+1)*A+i) for j in range(Z) for i in range(A)]
    mesh('hero',v,f,bark)
    # ground
    N=500; ext=34; xs=[(abs(t)**1.7)*(1 if t>0 else -1)*ext for t in np.linspace(-1,1,N)]
    mesh('ground',[(x,y+6,gh(x,y+6)) for y in xs for x in xs],[(j*N+i,j*N+i+1,(j+1)*N+i+1,(j+1)*N+i) for j in range(N-1) for i in range(N-1)],soil)
    # leaf and needle litter
    v=[];f=[]
    for k in range(46000):
        near=k<30000; x,y=(rng.normal(.4,1.5),rng.normal(.2,1.9)) if near else (rng.uniform(-11,11),rng.uniform(-2,20))
        z=gh(x,y)+R(.002,.02); a=R(0,6.28); s=R(.012,.034) if k%3 else R(.03,.06); w=s*(.45 if k%3 else .05); c,d=math.cos(a),math.sin(a); t1,t2=R(-.6,.6)*s,R(-.4,.9)*s; b=len(v)
        v+=[(x-c*s,y-d*s,z),(x-d*w,y+c*w,z+t1*.5+.004),(x+c*s,y+d*s,z+abs(t2)),(x+d*w,y-c*w,z+.004)]; f.append((b,b+1,b+2,b+3))
    mesh('litter',v,f,litter,False)
    # ferns
    def fernmesh(i):
        v=[];f=[]
        for fr in range(random.randint(8,12)):
            a=fr*6.28/10+R(-.3,.3); L=R(.35,.62); lift=R(.7,1.15); n=26; prev=None
            for k in range(1,n):
                t=k/n; r=L*t; z=L*lift*(t-.85*t*t)*1.1; px,py=r*math.cos(a),r*math.sin(a); wd=.17*L/.5*math.sin(math.pi*min(1,t*.93+.07))**.8*(1-t*.45)
                for s in (-1,1):
                    ax,ay=-math.sin(a)*s,math.cos(a)*s; fx,fy=math.cos(a)*.35,math.sin(a)*.35; b=len(v); h=L/n*.46; dr=-wd*.28+R(-.01,.01)
                    v+=[(px-math.cos(a)*h,py-math.sin(a)*h,z),(px+math.cos(a)*h,py+math.sin(a)*h,z+.002),(px+ax*wd*.65+fx*wd*.6,py+ay*wd*.65+fy*wd*.6,z+dr*.4),(px+ax*wd+fx*wd,py+ay*wd+fy*wd,z+dr)]
                    f+=[(b,b+1,b+2),(b+1,b+3,b+2)]
        o=mesh('fern%d'%i,v,f,fern,False,False); return o.data
    FM=[fernmesh(i) for i in range(5)]
    for (x,y,s) in [(-1.0,-.45,.95),(1.35,.55,1.15),(-.75,.75,1),(1.9,-.35,.8),(.75,1.4,1),(-1.7,.6,1.2),(2.5,1.5,1.1)]: inst(random.choice(FM),(x,y,gh(x,y)-.01),(0,0,R(0,6)),s)
    for k in range(420):
        x,y=R(-11,12),R(1.2,20)
        if abs(x-(1.2-.057*(y+1.6)))<.55 and y<13: continue
        inst(random.choice(FM),(x,y,gh(x,y)-.02),(R(-.1,.1),R(-.1,.1),R(0,6)),R(.55,1.35))
    # needle sprays, branches, trees
    v=[];f=[]
    for k in range(900):
        t=R(.05,1); side=R(0,6.28); L=R(.05,.085)*(1.15-t*.5); b=len(v); px=t*.5
        dx,dy,dz=.6*L,math.cos(side)*L,math.sin(side)*L*.7; w=.0016
        v+=[(px,-w,0),(px,w,0),(px+dx,dy,dz)]; f.append((b,b+1,b+2))
    spray=mesh('spray',v,f,needle,False,False).data
    branches=[]
    for i in range(4):
        c=bpy.data.collections.new('br%d'%i); v=[];f=[]; cone(v,f,(0,0,0),(2.3,0,-.25),.022,.004)
        for k in range(34):
            t=R(.12,1); s=random.choice((-1,1)); L=(1.05-t*.75)*R(.6,1); p=Vector((2.3*t,0,-.25*t)); q=p+Vector((L*.6,s*L*.8,R(-.16,.02))); cone(v,f,p,q,.007,.002,4)
            for g in range(3):
                o=bpy.data.objects.new('s',spray); pt=p.lerp(q,.15+.3*g); o.location=pt; o.rotation_euler=(R(0,6),R(-.1,.25),math.atan2(s*.8,.6)+R(-.35,.35)); o.scale=(R(.8,1.2),)*3; c.objects.link(o)
        c.objects.link(mesh('b',v,f,barkfar,True,False)); branches.append(c)
    trees=[]
    for i in range(5):
        c=bpy.data.collections.new('tree%d'%i); v=[];f=[]; n=28; h=19; rr=R(.13,.25); off=R(0,90)
        for j in range(80):
            z=-.2+h*j/79
            for k in range(n):
                a=6.283*k/n; r=rr*(1-z/h*.8)+.09*math.exp(-max(z,0)*3)+.02*noise.noise(Vector((math.cos(a)*3+off,math.sin(a)*3,z*1.6))); bx=.12*noise.noise(Vector((off,z*.14,0))); v.append((r*math.cos(a)+bx,r*math.sin(a),z))
        f=[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(79) for k in range(n)]
        for k in range(34):
            z=R(1.7,8); a=R(0,6.28); L=R(.3,1.5); m=Vector((math.cos(a)*(rr+L*.55),math.sin(a)*(rr+L*.55),z-R(0,.2))); cone(v,f,(math.cos(a)*rr*.6,math.sin(a)*rr*.6,z),m,.012,.007,5)
            cone(v,f,m,m+Vector((math.cos(a+R(-.5,.5))*L*.5,math.sin(a)*L*.5,R(-.25,.1))),.007,.002,4)
        c.objects.link(mesh('t',v,f,barkfar,True,False))
        for k in range(46):
            z=R(5.2,18.5); o=bpy.data.objects.new('bi',None); o.instance_type='COLLECTION'; o.instance_collection=random.choice(branches); o.location=(0,0,z); o.rotation_euler=(R(-.3,.3),R(.05,.4),R(0,6.28)); o.scale=((1.25-z/19*.95)*R(.8,1.15),)*3; c.objects.link(o)
        trees.append(c)
    placed=[]
    for (x,y) in [(-2.6,3.4),(4.6,4.6),(-1.2,7.5),(2.75,8.6),(5.0,9.4),(-4.6,6)]: placed.append((x,y))
    while len(placed)<120:
        x,y=R(-20,22),R(5,36)
        if abs(x-(1.2-.057*(y+1.6)))<(1.0 if y<12.5 else 1.5) and y<25 or any((x-a)**2+(y-b)**2<1.7 for a,b in placed): continue
        placed.append((x,y))
    for x,y in placed:
        if math.hypot(x-CLEARING[0],y-CLEARING[1])<CLEARING[2]: R(0,1); continue
        o=bpy.data.objects.new('tr',None); o.instance_type='COLLECTION'; o.instance_collection=random.choice(trees); o.location=(x,y,gh(x,y)-.05); o.rotation_euler=(R(-.03,.03),R(-.03,.03),R(0,6)); o.scale=(R(.8,1.2),)*3; col.objects.link(o)

    # clearing: its own random stream, so editing it never moves the rest of the forest
    q=random.Random(2); cx,cy,cr=CLEARING; v=[];f=[]
    for k in range(26000):
        a=q.uniform(0,6.28); d=cr*1.7*q.random()**.6; x,y=cx+d*math.cos(a),cy+d*math.sin(a); z=gh(x,y)+q.uniform(.004,.024); a=q.uniform(0,6.28); s=q.uniform(.012,.05); w=s*(.45 if k%3 else .06); c,e=math.cos(a),math.sin(a); b=len(v)
        v+=[(x-c*s,y-e*s,z),(x-e*w,y+c*w,z+.006),(x+c*s,y+e*s,z+q.uniform(0,.5)*s),(x+e*w,y-c*w,z+.004)]; f.append((b,b+1,b+2,b+3))
    mesh('litter_clearing',v,f,litter,False)
    for k in range(150):
        a=q.uniform(0,6.28); d=cr*q.uniform(.62,2.3); x,y=cx+d*math.cos(a),cy+d*math.sin(a); o=bpy.data.objects.new('i',q.choice(FM)); o.location=(x,y,gh(x,y)-.02); o.rotation_euler=(0,0,q.uniform(0,6.28)); o.scale=(q.uniform(.5,1.2),)*3; col.objects.link(o)
    # moon, sky glow and fog
    light('SUN',MOON,(0,0,1),11,(.62,.78,1),.012)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.035,.06,.10,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
    fog=cube(60,46,24); fog.location=(0,18.5,11); fm=bpy.data.materials.new('fog'); fm.use_nodes=True; nt=fm.node_tree; nt.nodes.clear(); vs=nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value=.042; vs.inputs['Anisotropy'].default_value=.55; vs.inputs['Color'].default_value=(.8,.9,1,1); om=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vs.outputs[0],om.inputs['Volume']); fog.data.materials.append(fm)

def shaft(src, aim, watts):
    """A narrow beam of moonlight through the fog. src and aim are (x, y)."""
    d=bpy.data.lights.new('shaft','SPOT'); d.energy=watts; d.color=(.66,.81,1); d.spot_size=math.radians(11); d.spot_blend=.6; d.shadow_soft_size=.06
    o=bpy.data.objects.new('shaft',d); o.location=(*src,15); o.rotation_euler=(Vector((*aim,0))-o.location).to_track_quat('-Z','Y').to_euler(); col.objects.link(o); return o

def camera(loc, look, lens=30, focus=None, fstop=3.2):
    cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); col.objects.link(co); sc.camera=co
    co.location=loc; co.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.lens=lens
    cam.dof.use_dof=True; cam.dof.focus_distance=(Vector(loc)-Vector(focus or look)).length; cam.dof.aperture_fstop=fstop
    return co

# ---- actors
def person(at=PERSON, heading=200):
    """A walking adult with a backpack, meant to be seen as a silhouette."""
    # person: jacket, hood and pack as one remeshed silhouette
    v=[];f=[]
    def ball(c,s):
        b=len(v); n,m=16,10
        for j in range(m+1):
            for i in range(n): a=6.283*i/n; p=math.pi*j/m; v.append((c[0]+s[0]*math.sin(p)*math.cos(a),c[1]+s[1]*math.sin(p)*math.sin(a),c[2]+s[2]*math.cos(p)))
        for j in range(m):
            for i in range(n): f.append((b+j*n+i,b+j*n+(i+1)%n,b+(j+1)*n+(i+1)%n,b+(j+1)*n+i))
    def limb(a,b,r0,r1):
        for k in range(9): t=k/8; r=r0+(r1-r0)*t; ball([a[i]+(b[i]-a[i])*t for i in range(3)],(r,r,r))
    ball((0,0,1.66),(.095,.115,.135)); ball((-.02,0,1.69),(.115,.125,.135)); limb((0,0,1.5),(0,0,1.6),.08,.07)
    ball((.01,0,1.28),(.15,.215,.27)); ball((0,0,1.02),(.145,.19,.2)); ball((-.19,0,1.27),(.13,.165,.25)); limb((0,-.19,1.43),(0,.19,1.43),.085,.085)
    limb((0,-.09,.93),(.17,-.1,.5),.1,.072); limb((.17,-.1,.5),(.10,-.1,.09),.07,.05); ball((.15,-.1,.05),(.14,.05,.05))
    limb((0,.09,.93),(-.05,.1,.5),.1,.072); limb((-.05,.1,.5),(-.33,.1,.17),.07,.05); ball((-.31,.1,.10),(.1,.05,.08))
    limb((0,-.24,1.4),(-.13,-.28,1.12),.068,.056); limb((-.13,-.28,1.12),(.03,-.27,.9),.054,.04)
    limb((0,.24,1.4),(.10,.28,1.12),.068,.056); limb((.10,.28,1.12),(.28,.25,.96),.054,.04)
    p=mesh('person',v,f,cloth); md=p.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.018; md.use_smooth_shade=True; sm=p.modifiers.new('s','SMOOTH'); sm.iterations=4
    p.location=(*at,gh(*at)); p.rotation_euler=(0,0,math.radians(heading))
    return p

def scanner():
    """The ESP32-S3 sensor box, strapped to the trunk at the origin. Returns its parent object."""
    # scanner, built in a local frame: x right, y outward, z up
    root=bpy.data.objects.new('scan',None); col.objects.link(root)
    TH=math.radians(-52); RAD=.318; root.location=(RAD*math.cos(TH),RAD*math.sin(TH),1.36); root.rotation_euler=(0,0,TH+math.pi/2)
    def part(o,loc,m,bev=0,rot=(0,0,0)):
        o.parent=root; o.location=loc; o.rotation_euler=rot; o.data.materials.clear(); o.data.materials.append(m)
        if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.limit_method='ANGLE'
        for pl in o.data.polygons: pl.use_smooth=True
        return o
    # local -y is outward
    part(cube(.130,.052,.190),(0,-.030,0),poly,.011); part(cube(.134,.012,.194),(0,-.052,0),poly,.005)
    part(cube(.092,.006,.074),(0,-.0595,.030),rad,.0028)
    for i in range(5): part(cube(.060,.004,.0035),(0,-.0585,-.034-.009*i),rubber,.001)
    for x in(-.054,.054):
        for z in(-.083,.083):
            part(cyl(.0052,.004,32),(x,-.059,z),steel,.0008,(math.pi/2,0,0)); part(cube(.0065,.002,.0013),(x,-.0613,z),rubber,0,(0,R(0,3),0))
    part(cyl(.0032,.004,24),(.040,-.0590,-.066),led,.0006,(math.pi/2,0,0)); part(cyl(.0055,.0025,32),(.040,-.0585,-.066),rubber,.0006,(math.pi/2,0,0))
    part(cyl(.0075,.016,6),(.038,-.034,.103),steel,.001); part(cyl(.0068,.030,32),(.038,-.034,.124),rubber,.001); part(cyl(.0062,.150,32,.0046),(.038,-.034,.212),rubber,.002)
    part(cyl(.009,.018,6),(-.03,-.032,-.104),rubber,.001)
    for z in (1.36+.058,1.36-.058):
        v=[];f=[];n=180
        for i in range(n):
            a=6.2832*i/n; da=(a-TH+math.pi)%(2*math.pi)-math.pi; r=.312-.018*z+.010+(.012 if abs(da)<.19 else 0); zz=z+.004*math.sin(a*2)
            for q,dz in((0,-.0135),(.0028,-.0135),(.0028,.0135),(0,.0135)): v.append(((r+q)*math.cos(a),(r+q)*math.sin(a),zz+dz))
        for i in range(n):
            for k in range(4): j=(i+1)%n; f.append((i*4+k,j*4+k,j*4+(k+1)%4,i*4+(k+1)%4))
        mesh('strap',v,f,web,False)
        a=TH+.42; b=cube(.046,.012,.038); b.data.materials.append(steel); b.location=((.312-.018*z+.016)*math.cos(a),(.312-.018*z+.016)*math.sin(a),z); b.rotation_euler=(0,0,a+math.pi/2); m=b.modifiers.new('b','BEVEL'); m.width=.003; m.segments=3
    return root
