"""Build original Endurance-inspired miniature and flight deck, with transparent windows."""
import bpy, math, random, os, sys
from mathutils import Vector, Matrix
from math import sin, cos, pi
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
rng=random.Random(177)
def material(name,color,metal=0,rough=.4,emission=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*color,1)),('Emission Strength',emission)]:
        p.inputs[key].default_value=value
    return m
ivory=material('Thermal ceramic',(.64,.61,.52),.32)
ash=material('Oxidised titanium',(.23,.25,.26),.65)
black=material('Carbon graphite',(.045,.05,.056),.38)
ink=material('Deep rubber',(.016,.019,.024),.06,.74)
steel=material('Machined aluminium',(.53,.55,.56),.86,.28)
gold=material('Kapton foil',(.48,.25,.067),.77,.32)
glass=material('Smoked glass',(.018,.04,.05),.65,.16)
lamp=material('Cabin lights',(.7,.82,.76),.1,.3,2)
amber=material('Annunciator',(.95,.34,.065),.1,.3,2.2)
ice=material('Phosphor',(.27,.68,.72),.1,.3,1.2)
fabric=material('Flight suit',(.4,.37,.30),0,.83)
screen=material('Display black',(.012,.035,.043),.12,.23,.34)
# Surface roughness varies at two scales: brushed hull panels and woven canvas.
def surface(mat,scale,strength,distance,tint):
    tree=mat.node_tree;n=tree.nodes;L=tree.links
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3.5
    tex=n.new('ShaderNodeTexCoord');L.new(tex.outputs['Object'],noise.inputs['Vector'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=distance
    L.new(noise.outputs['Fac'],bump.inputs['Height'])
    p=n.get('Principled BSDF');L.new(bump.outputs['Normal'],p.inputs['Normal'])
    ramp=n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[1].position=.78
    base=mat.diffuse_color
    for e,k in zip(ramp.color_ramp.elements,(tint,1.08)):e.color=(*[v*k for v in base[:3]],1)
    L.new(noise.outputs['Fac'],ramp.inputs['Fac']);L.new(ramp.outputs['Color'],p.inputs['Base Color'])
surface(fabric,175,.36,.002,.28)
surface(ivory,52,.15,.005,.75)
surface(ash,82,.20,.003,.62)
surface(black,155,.21,.002,.69)
surface(gold,54,.56,.025,.31)
red=material('Oxide red markings',(.33,.066,.03),.34)
M=Matrix.Identity(4)
def assign(o,m):
    o.data.materials.append(m); o.matrix_world=M @ o.matrix_world
    return o
def box(name,pos,dims,mat,bevel=.0,angle=0):
    # Bevel in mesh units so the width is uniform on long parts.
    hx,hy,hz=[d*.5 for d in dims]
    v=[(x*hx,y*hy,z*hz) for x,y,z in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
    return mesh(name,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,pos,bevel,angle)
def mesh(name,verts,faces,mat,pos=(0,0,0),bev=0,angle=0):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); scene.collection.objects.link(o); me.materials.append(mat)
    o.matrix_world=M @ Matrix.Translation(pos) @ Matrix.Rotation(angle,4,'Z')
    if bev:
        b=o.modifiers.new('Machined corners','BEVEL'); b.width=bev;b.segments=2
        n=o.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return o
def cyl(name,start,end,r,mat,n=12,r2=None):
    A,B=Vector(start),Vector(end); direction=B-A
    axis=direction.normalized(); ex=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))).normalized(); ey=axis.cross(ex)
    verts=[p+(ex*cos(2*pi*i/n)+ey*sin(2*pi*i/n))*rad for p,rad in ((A,r),(B,r if r2 is None else r2)) for i in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,verts,faces,mat)
def sphere(name,p,sc,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,location=p)
    o=bpy.context.object;o.name=name;o.scale=sc
    bpy.context.view_layer.update()
    for f in o.data.polygons:f.use_smooth=True
    return assign(o,mat)
def light(p,target,power,col,size):
    data=bpy.data.lights.new('Softbox','AREA');data.energy=power;data.color=col;data.shape='DISK';data.size=size
    o=bpy.data.objects.new('Softbox',data);scene.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def label(words,x,y,z,size,mat):
    c=bpy.data.curves.new('Engraved legend','FONT');c.body=words;c.size=size;c.align_x='CENTER'
    o=bpy.data.objects.new(words,c);scene.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=(pi/2,0,0);c.materials.append(mat)
def camera(pos,target,lens):
    d=bpy.data.cameras.new('Camera');o=bpy.data.objects.new('Optics',d);scene.collection.objects.link(o)
    o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;scene.camera=o;return o
def setup(w,h,samples):
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.render.film_transparent=True
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.29,.34,.43,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.24
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.threads_mode='FIXED';scene.render.threads=8
def shot(name):
    scene.render.filepath=str(out/name);bpy.ops.render.render(write_still=True)
def shuttle():
    # Broad flat lifting body with sloping faceted wedge nose and dark windscreen.
    verts=[(-1.23,-1.8,0),(1.23,-1.8,0),(1.30,-.9,0),(.47,2.38,.05),(-.47,2.38,.05),(-1.30,-.9,0),
           (-.96,-1.70,.56),(.96,-1.70,.56),(.74,.35,.75),(.34,1.48,.30),(-.34,1.48,.30),(-.74,.35,.75)]
    mesh('Docked lifting body',verts,[(5,4,3,2,1,0),(6,7,8,11),(11,8,9,10)]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)],ivory,bev=.04)
    mesh('Cockpit glazing',[(-.67,.36,.765),(.67,.36,.765),(.33,1.39,.35),(-.33,1.39,.35)],[(0,1,2,3)],glass)
    for s in (-1,1):cyl('Dual exhaust',(s*.67,-1.5,.2),(s*.67,-2.03,.19),.23,black,16,.30)
if args[1]=='ship':
    setup(760,760,10)
    for k in range(12):
        a=2*pi*k/12;M=Matrix.Rotation(a,4,'Z')
        box('Intermodule neck',(0,8.8,0),(5.0,1.10,.88),black,.14)
        box('Pressure shell',(0,8.85,0),(3.94,2.53,1.96),ash,.33)
        for s in (-1,1):
            box('Thermal flank',(0,8.85+s*1.17,.05),(3.62,.30,1.47),ivory,.12)
            for i in range(6):box('Radiator blades',(-1.38+i*.54,8.85+s*1.34,.06),(.39,.055,1.06),ash,.026)
        for i in range(3):
            for j in range(2):
                box('Access panel',(-1.22+1.20*i,8.20+1.20*j,1.0),(1.13,1.08,.14),ivory,.044)
                for s in (-1,1):box('Latch',(-1.22+1.2*i+s*.35,8.34+1.2*j,1.09),(.10,.27,.045),steel,.014)
        for j in range(4):
            box('Window inset',(-1.36+j*.87,7.54,.26),(.57,.10,.39),black,.065)
            box('Window glass',(-1.36+j*.87,7.477,.27),(.43,.025,.24),glass if j%3 else lamp,.04)
        # Overlaid foil blankets, exposed feed lines and matching registration stripes.
        for side in (-1,1):
            cyl('Coolant feed',(-1.78,8.84+side*1.14,1.10),(1.78,8.84+side*1.14,1.10),.040,steel,10)
            box('Segment divider',(side*1.89,8.84,.76),(.075,2.14,.17),black,.022)
            for u in range(7):
                box('Rib gasket',(-1.53+u*.51,8.84+side*1.33,-.62),(.09,.078,.29),steel,.018)
        for j in range(3):
            box('Service tag',(-1.21+j*1.21,8.19,1.091),(.59,.17,.016),ash,.009)
            box('Caution mark',(-1.36+j*1.21,8.42,1.09),(.21,.10,.014),red)
        if k%3==1:
            for side in (-1,1):
                cyl('Steerable antenna strut',(side*1.22,9.47,1.0),(side*1.40,9.61,1.94),.043,steel,9)
                box('Navigation aerial',(side*1.40,9.61,1.94),(.63,.21,.045),gold,.023)
        if k%3==0:
            for x in (-.87,.87):
                cyl('Engine bell',(x,8.91,-.89),(x,8.91,-2.00),.36,steel,24,.69)
                cyl('Bell cavity',(x,8.91,-2.01),(x,8.91,-2.024),.56,ink,24)
        if k%3==1:
            for j in range(7):box('Heat exchanger',(-1.54+j*.51,8.82,1.23),(.13,1.66,.32),black,.035)
        if k%3==2:
            for x in (-.9,.9):cyl('Insulated tanks',(x,8.12,1.19),(x,9.5,1.19),.29,gold,12)
        if k%2==0:
            for s in (-1,1):cyl('Truss tow rail',(s*.42,1.12,.20),(s*.51,7.75,.20),.09,steel)
            for j in range(7):
                y=1.13+j*.91
                cyl('Warren truss',(-.44 if j%2 else .44,y,.20),(.44 if j%2 else -.44,y+.91,.20),.060,ash)
            cyl('Pressurised passage',(0,.74,0),(0,7.6,0),.26,ivory,12)
    M=Matrix.Identity(4)
    cyl('Hub',(0,0,-.77),(0,0,.75),1.35,ash,16)
    cyl('Docking crown',(0,0,.75),(0,0,1.18),.91,ivory,16)
    M=Matrix.Translation((0,-2.14,1.08));shuttle()
    M=Matrix.Translation((0,2.17,1.08))@Matrix.Rotation(pi,4,'Z');shuttle()
    M=Matrix.Identity(4)
    cam=camera((17,-24,21),(0,0,0),47)
    light((6,14,16),(0,0,0),14500,(1,.68,.37),9)
    light((-11,-12,9),(0,0,0),3800,(.65,.75,.9),12)
    for i in range(int(args[2])):
        t=i/max(1,int(args[2])-1);a=-.97+.84*t
        cam.location=(30*cos(a),30*sin(a),15+8*t);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=43
        shot('hull%02d.png'%i)
else:
    setup(2560,1600,24)
    def poly(name,coords,y,depth,mat,bevel=.016):
        n=len(coords); v=[(x,d,z) for d in (y,y+depth) for x,z in coords]
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        return mesh(name,v,faces,mat,bev=bevel)
    # Split forward panes and side windows with deep, milled reveal and rubber seals.
    for s in (-1,1):
        for y,off,mat in [(2.80,.07,ink),(2.62,0,ash),(2.55,-.015,black)]:
            p=[(s*(1.66+off),-.64),(s*(1.88+off),-.65),(s*(1.59+off),1.06),(s*(1.45+off),1.02)]
            poly('Sloping windscreen post',p,y,.16,mat)
        poly('Corner gusset',[(s*1.49,.93),(s*1.54,.61),(s*1.84,.96)],2.49,.14,black)
        for j in range(8):
            z=-.56+j*.21;x=s*(1.81-(z+.64)*.178)
            cyl('Recessed stud',(x,2.533,z),(x,2.522,z),.016,steel,8)
        cyl('Grab handle',(s*1.77,2.32,.52),(s*1.86,2.32,-.08),.026,steel)
        for z,x in [(.52,1.77),(-.08,1.86)]:cyl('Handle foot',(s*x,2.32,z),(s*x,2.59,z),.027,ash)
    poly('Overhead structural header',[(-4,.95),(-1.5,.88),(1.5,.88),(4,.95),(4,2),(-4,2)],2.72,.36,black)
    box('Upper window seal',(0,2.67,.866),(3.04,.11,.048),ink,.015)
    for i in range(9):
        x=-1.35+i*.34
        box('Overhead lock',(x,2.60,1.01),(.25,.07,.105),ash,.02)
        box('Indicator slit',(x,2.552,1.003),(.075,.017,.013),amber if i in (1,6) else black)
    poly('Dashboard coaming',[(-4,-.60),(-1.7,-.56),(-1.12,-.52),(.82,-.50),(1.55,-.54),(4,-.62),(4,-2),(-4,-2)],2.14,.77,black,.057)
    box('Lower glass seal',(0,2.77,-.54),(3.68,.18,.064),ink,.02)
    for s in (-1,1):
        poly('Side sill',[(s*1.57,-.56),(s*3.9,-.32),(s*3.9,-.5),(s*1.57,-.70)],2.52,.34,ash)
    for ix,x in enumerate([-1.40,-.82,-.24,.34,.92,1.50]):
        y=2.095
        box('Avionics removable unit',(x,y,-.82),(.552,.095,.47),ash,.025)
        box('Instrument bezel',(x,y-.065,-.82),(.518,.047,.433),ink,.016)
        label(['FLIGHT DIRECTOR','CABIN SYSTEMS','RELATIVE NAV','ATTITUDE','ORBITAL DATA','POWER BUS'][ix],x,1.995,-.644,.026,ivory)
        if ix in (1,2,3,4):
            box('Cathode display',(x,2.00,-.822),(.420,.016,.291),screen,.014)
            for j in range(4):
                xx=x-.176+j*.112
                for k in range(3):box('Graticule',(xx,1.987,-.916+k*.074),(.016,.002,.003),ice)
            if ix in (2,3):
                for j in range(46):
                    a=2*pi*j/46;b=2*pi*(j+1)/46
                    cyl('Navigation vector',(x+.133*cos(a),1.984,-.822+.092*sin(a)),(x+.133*cos(b),1.984,-.822+.092*sin(b)),.0023,ice,5)
                cyl('Flight director',(x-.16,1.984,-.87),(x+.17,1.984,-.77),.003,amber,6)
            else:
                for j in range(6):
                    label(['O2   20.9','CAB  101.3','TCS   AUTO','BUS A  28V','RCS   HOLD','LINK   OK'][j],x-.07,1.978,-.721-j*.036,.024,ice)
                    box('Readout',(x+.098,1.982,-.715-j*.036),(.04+.05*rng.random(),.004,.009),lamp)
        else:
            for j in range(4):
                for k in range(3):
                    xx=x-.176+j*.116;zz=-.739-k*.093
                    box('Guarded switch',(xx,1.994,zz),(.079,.04,.061),black,.008)
                    cyl('Toggle',(xx,1.963,zz),(xx,1.935,zz+.021),.008,steel,7)
                    box('Switch light',(xx+.024,1.96,zz+.023),(.012,.005,.009),amber if (j+k)%4==0 else ivory)
        for s in (-1,1):
            for t in (-1,1):cyl('Dzus fastener',(x+s*.244,2.034,-.82+t*.183),(x+s*.244,2.002,-.82+t*.183),.009,steel,8)
    # A seated astronaut at the port station. The eye is just abaft the starboard seat.
    sphere('Port shoulder',(-.89,1.20,-.55),(.33,.23,.36),fabric)
    sphere('Helmet shell',(-.94,1.24,-.206),(.216,.224,.255),ivory)
    sphere('Dark wraparound visor',(-.941,1.302,-.205),(.221,.184,.183),glass)
    for s in (-1,1):
        cyl('Helmet comms socket',(-.94+s*.197,1.22,-.23),(-.94+s*.235,1.22,-.23),.081,ash,36)
        cyl('Socket cap',(-.94+s*.234,1.22,-.23),(-.94+s*.241,1.22,-.23),.055,ivory,24)
    for j in range(4):cyl('Pressure collar',(-.94,1.22,-.442+j*.017),(-.94,1.22,-.428+j*.017),.153+.008*(j%2),black,40)
    box('Seatback',(-.91,.96,-.70),(.63,.16,.55),ink,.095)
    for s in (-1,1):
        box('Restraint',(-.9+s*.172,1.004,-.523),(.071,.048,.25),black,.021)
    # Shift the seated figure into the camera's left third and add suit construction.
    crew=['Port shoulder','Helmet shell','Dark wraparound visor','Helmet comms socket','Socket cap','Pressure collar','Seatback','Restraint']
    for o in scene.objects:
        if any(o.name.startswith(n) for n in crew):o.location.x+=.23
    for j in range(19):
        a=pi*1.16+j*.045;b=a+.045
        cyl('Collar locking teeth',(-.71+.156*cos(a),1.22+.156*sin(a),-.401),(-.71+.156*cos(b),1.22+.156*sin(b),-.401),.009,steel,8)
    for j in range(47):
        a=2*pi*j/47;b=2*pi*(j+1)/47
        zz=-.206+.065
        cyl('Helmet seal seam',(-.71+.209*cos(a),1.24+.217*sin(a),zz),(-.71+.209*cos(b),1.24+.217*sin(b),zz),.0031,ash,8)
    for sgn in (-1,1):
        sphere('Sleeve',(-.66+sgn*.255,1.22,-.64),(.105,.148,.21),fabric)
        cyl('Shoulder webbing',(-.66+sgn*.16,1.04,-.39),(-.66+sgn*.20,1.003,-.58),.025,ink,10)
    # Articulated rear helmet rails, offset screws and a narrow reflective strip.
    for side in (-1,1):
        for j in range(11):
            a=.40+j*.080;b=a+.08
            def rail(v):return (-.71+side*.155*sin(v),1.24-.224*sin(v)*.78,-.206+.255*cos(v))
            cyl('Shell reinforcement',rail(a),rail(b),.0068,ivory,8)
        for j in range(8):
            a=2*pi*j/8
            cyl('Receiver fastener',(-.71+side*.240,1.22+.061*cos(a),-.23+.061*sin(a)),(-.71+side*.244,1.22+.061*cos(a),-.23+.061*sin(a)),.005,steel,8)
    for j in range(20):
        a=-2.3+j*.075;b=a+.075
        def strip(v):return (-.71+.212*cos(v),1.24+.221*sin(v),-.205)
        cyl('Helmet ID band',strip(a),strip(b),.005,red,8)
    box('Life support interface',(-.72,1.023,-.25),(.159,.032,.077),ivory,.014)
    box('Headset socket',(-.72,1.002,-.246),(.104,.017,.024),black,.005)
    box('Connector hatch',(-.72,1.01,-.29),(.10,.018,.017),ash,.003)
    for j in range(24):
        a=j/24;b=(j+1)/24
        def hose(t):return (-.66+.14*sin(2.3*t),1.013-.06*sin(3*t),-.286-.30*t)
        cyl('Braided life support lead',hose(a),hose(b),.013 if j%2 else .0145,black if j%2 else ash,10)
    box('Suit name strip',(-.62,1.015,-.548),(.125,.009,.031),ivory,.004)
    label('A. COLE',-.62,1.008,-.557,.022,black)
    for j in range(5):
        box('Seat stitching',(-.73+j*.043,.872,-.542),(.018,.006,.0024),ash)
    label('LATCH  /  LOCK',1.11,2.597,.988,.021,ivory)
    label('CAUTION    •    PRESSURIZED',0,2.608,.951,.026,ivory)
    camera((.24,-.26,.02),(.09,3,.085),26)
    light((1.7,4.3,1.2),(0,1.4,-.3),310,(1,.68,.40),2.0)
    light((-.5,-1,.7),(0,2,-.5),32,(.48,.61,.76),2.4)
    light((.5,1.0,-.39),(-.95,1.15,-.3),4,(.42,.75,.83),.6)
    shot('cabin.png')
