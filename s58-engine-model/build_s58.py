"""
BMW S58 / G82 RWD-inspired display model, 1:4 scale, in millimetres.
Original parametric Blender reconstruction, not factory CAD.
X longitudinal (negative = front); +Y intake; Z up.
Run: blender -b -t 6 --python build_s58.py -- /path/to/export
"""
import bpy, math, os, sys, struct, json, shutil, time, bmesh
from mathutils import Vector, Euler
from math import sin,cos,pi
OUT=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else os.path.join(os.path.dirname(__file__),'export')
os.makedirs(OUT,exist_ok=True); os.makedirs(OUT+'/parts',exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if not c.objects and not c.children: bpy.data.collections.remove(c)
root=bpy.context.scene.collection
bpy.context.scene.unit_settings.system='METRIC'; bpy.context.scene.unit_settings.scale_length=0.001
PARTS={}; META={}; current=None
def material(name,rgb,metal=0,rough=.42):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1)
    m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return m
cast=material('Cast aluminum',(.47,.49,.51),.78,.44)
mach=material('Machined aluminum',(.72,.74,.76),.82,.27)
black=material('Molded black polymer',(.035,.042,.047),.02,.39)
rubber=material('Rubber',(.016,.019,.022),0,.68)
steel=material('Fastener steel',(.31,.33,.35),.85,.25)
turb=material('Turbine iron',(.32,.22,.16),.79,.46)
heat=material('Heat shield',(.63,.61,.54),.78,.42)
gasket=material('Graphite gasket',(.16,.17,.17),.25,.54)
white=material('Badge lettering',(.82,.86,.89),.18,.35)
blue=material('Light blue',(.015,.39,.8),.1,.36)
deepblue=material('Dark blue',(.035,.08,.36),.1,.36)
red=material('Red',(.67,.018,.022),.1,.36)
def part(name,stage,mainmat,voxel=.32,export=True):
    global current
    c=bpy.data.collections.new(name);root.children.link(c);PARTS[name]=c
    META[name]={'stage':stage,'color':[round(x,4) for x in mainmat.diffuse_color],'voxel':voxel,'export':export}
    current=c;return c
def add(o,name,mat=None,group=True):
    o.name=name
    if group:
        for c in list(o.users_collection):c.objects.unlink(o)
        current.objects.link(o)
    if mat:o.data.materials.append(mat)
    return o
def select(o):
    for a in bpy.context.selected_objects:a.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
def apply(o,mod):
    select(o)
    try:bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception as e:print('MOD_WARNING',o.name,mod.name,e,flush=True)
def bevel(o,w=.6,segments=3):
    if w>0:
        m=o.modifiers.new('Cast edge radii','BEVEL');m.width=w;m.segments=segments;m.limit_method='ANGLE';apply(o,m)
    return o
def smooth(o):
    for p in o.data.polygons:p.use_smooth=True
    # weighted normals preserve planar machined surfaces
    m=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');m.keep_sharp=True
    return o
def mesh(name,verts,faces,mat,be=.0):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);current.objects.link(o)
    if mat:me.materials.append(mat)
    if be:bevel(o,be)
    return o
def box(name,loc,dim,mat,be=.6,rot=None):
    a,b,c=[d/2 for d in dim]
    vs=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
    o=mesh(name,vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,be)
    o.location=loc
    if rot:o.rotation_euler=rot
    return o
def cyl(name,loc,r,depth,mat,axis=(0,0,1),be=.25,vertices=48,ellipse=None):
    ex,ey=ellipse or (1,1);n=vertices
    vs=[(r*ex*cos(2*pi*j/n),r*ey*sin(2*pi*j/n),z) for z in [-depth/2,depth/2] for j in range(n)]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs.extend([(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)])
    o=mesh(name,vs,fs,mat,be)
    o.location=loc;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    if mat:smooth(o)
    return o
def cut(a,b):
    bpy.context.view_layer.update()
    m=a.modifiers.new('Machined recess '+b.name,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=b;apply(a,m)
    bpy.data.objects.remove(b,do_unlink=True)
def tube(name,pts,r,mat,res=4,radres=4):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=res;cu.bevel_depth=r;cu.bevel_resolution=radres;cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for bp,p in zip(sp.bezier_points,pts):bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,cu);current.objects.link(o);cu.materials.append(mat)
    select(o);bpy.ops.object.convert(target='MESH');o=bpy.context.object;smooth(o);return o
def segment(name,a,b,r,mat,be=.2,n=16):
    a,b=Vector(a),Vector(b);return cyl(name,(a+b)/2,r,(b-a).length,mat,b-a,be,n)
def ring(name,loc,major,minor,mat,axis=(0,0,1)):
    n,m=48,12
    vs=[((major+minor*cos(2*pi*k/m))*cos(2*pi*j/n),(major+minor*cos(2*pi*k/m))*sin(2*pi*j/n),minor*sin(2*pi*k/m)) for j in range(n) for k in range(m)]
    fs=[(j*m+k,((j+1)%n)*m+k,((j+1)%n)*m+(k+1)%m,j*m+(k+1)%m) for j in range(n) for k in range(m)]
    o=mesh(name,vs,fs,mat);o.location=loc;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    smooth(o);return o
def bolt(name,loc,r,axis=(0,0,1),mat=steel,depth=1.6):
    return cyl(name,loc,r,depth,mat,axis,.16,6)
def rounded_rect(x0,x1,y0,y1,c):
    return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]
def loft(name,rings,mat,be=.4):
    # rings=[(z, polygon xy)] each with matching ordered vertices counterclockwise.
    n=len(rings[0][1]);v=[(x,y,z) for z,p in rings for x,y in p]
    f=[tuple(reversed(range(n)))]
    for k in range(len(rings)-1):
        for j in range(n):f.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
    f.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    return mesh(name,v,f,mat,be)
def tier(name,levels,mat,be=.6):
    return loft(name,[(z,rounded_rect(x0,x1,y0,y1,c)) for z,x0,x1,y0,y1,c in levels],mat,be)
def prism_yz(name,x0,x1,profile,mat,be=.4):
    # closed yz polygon
    n=len(profile); v=[(x,y,z) for x in [x0,x1] for y,z in profile]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    for j in range(n):f.append((j,(j+1)%n,(j+1)%n+n,j+n))
    return mesh(name,v,f,mat,be)
def triangle_rib(name,a,b,c,width,mat):
    # triangle in x-z plane with normal Y
    v=[(x,y+s*width/2,z) for s in [-1,1] for x,y,z in [a,b,c]]
    return mesh(name,v,[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],mat,.35)
def flat_hex_boss(name,loc,r,axis,mat=cast):
    cyl(name,loc,r,4,mat,axis,.6,24)
    bolt(name+' screw',Vector(loc)+Vector(axis).normalized()*2.1,r*.5,axis,steel,1.5)

# -------- scale and layout --------
PITCH=22.75 # inferred reference dimension, not verified factory spec
BORE=21.0   # 84 mm / 4; sourced from BMW ST1926
centers=[(i-2.5)*PITCH for i in range(6)]
# Model extents based on reference illustrations; no functional interfaces.
# Core block z=29..92. Front at X=-77.
part('01_Engine_Block',1,cast,.30)
core=tier('Cast crankcase core',[(28,-73,74,-29,29,5),(31,-76,77,-32,32,6),(47,-76,77,-31,31,5),(64,-75,76,-27,27,5),(84,-75,77,-24,24,4),(89,-77,77,-26,26,3),(92,-77,77,-27,27,3)],cast,.65)
for x in centers:
    cut(core,cyl('84mm bore', (x,0,72),BORE/2,48,None,be=0,vertices=96))
cut(core,cyl('Front crank recess',(-76,0,45),9.0,15,None,axis=(1,0,0),be=0,vertices=64))
# deck machined surface slight flange; bolt holes and coolant slots in core
for x in [-69,-46,-23,0,23,46,69]:
    for y in [-17,17]:
        cut(core,cyl('Head bolt bore',(x,y,90.3),1.8,6,None,be=0,vertices=32))
for x in centers:
    for y in [-22,22]:
        cut(core,box('Water jacket aperture',(x+2.8,y,90.9),(5.8,3.4,5.5),None,.65,rot=(0,0,.12)))
# block longitudinal reinforcing rails
for s in [-1,1]:
    box('Upper casting ledge',(0,s*25.6,83.6),(148,4.8,4.5),cast,1)
    box('Skirt casting ledge',(0,s*31.1,33.5),(148,4.4,5),cast,.8)
    box('Mid crankcase web',(0,s*29.3,55),(141,3.8,3),cast,.5)
    for i,x in enumerate(centers):
        # convex cylinder jacket external scallops and skirt web
        cyl('Cylinder jacket bulge',(x,s*20.5,72.2),9.5,29,cast,be=.9,vertices=48)
        # vertical ribs with changing angles and triangulation
        triangle_rib('Cast gusset',(x-8,s*28.8,35),(x+4,s*28.8,35),(x+3,s*26.5,81),4.0,cast)
        segment('Tapered vertical rib',(x+8,s*28.5,38),(x+5,s*24.8,80),1.7,cast,.2)
        if i<5:
            segment('Diagonal skirt web',(x+3,s*30.5,35.5),(x+19,s*30,53.7),1.5,cast,.2)
        flat_hex_boss('Accessory boss',(x+3,s*30.5,48.5),3.3,(0,s,0))
        flat_hex_boss('Deck boss',(x-6,s*26.5,83.5),2.7,(0,s,0))
# front end main bearing surround, and casting braces
face=prism_yz('Front face casting',-79,-73,[(-28,31),(-32,39),(-27,62),(-22,86),(22,86),(28,62),(32,39),(28,31)],cast,.6)
cut(face,cyl('Front crankshaft opening',(-76,0,45),9.1,18,None,axis=(1,0,0),be=0))
r=ring('Front crank main flange',(-79.3,0,45),12.4,2.8,mach,(1,0,0))
for y in [-23,23]:
    for z in [40,65,81]:flat_hex_boss('End face boss',(-79.5,y,z),3,(-1,0,0))
for y in [-20,20]:segment('Front strengthening web',(-78,y,33),(-78,0,58),1.8,cast)
# engine mount / coolant passages on sides
for s,x in [(1,-45),(1,48),(-1,-38),(-1,40)]:
    b=box('Mounting pad',(x,s*29,60),(16,9,13),mach,2)
    for dx in [-5,5]:flat_hex_boss('Mount screw',(x+dx,s*33,60),2.9,(0,s,0))
# Rear bellhousing flange / scalloped rear casting
rear=prism_yz('Rear crankcase mounting flange',73,80,[(-31,32),(-35,41),(-34,55),(-26,69),(-24,89),(24,89),(26,69),(34,55),(35,41),(31,32)],cast,.7)
for y,z in [(-30,40),(-29,62),(-22,83),(30,40),(29,62),(22,83)]:
    flat_hex_boss('Bellhousing pad',(79,y,z),3.0,(1,0,0))
print('BLOCK built',flush=True)
# head gasket, with exact bore windows
part('02_Cylinder_Head_Gasket',1,gasket,.22)
g=tier('Head gasket',[(92,-76.8,77,-26.5,26.5,3),(93,-76.8,77,-26.5,26.5,3)],gasket,.12)
for x in centers:cut(g,cyl('Fire ring', (x,0,92.5),10.65,4,None,be=0,vertices=96))
for x in [-69,-46,-23,0,23,46,69]:
    for y in [-17,17]:cut(g,cyl('Bolt clearance',(x,y,92.5),2,4,None,be=0,vertices=32))
# head casting
part('03_Cylinder_Head',1,cast,.29)
head=tier('Cylinder head casting',[(93,-77,79,-26,26,3),(96,-78,80,-29,29,4),(108,-77,80,-30,30,4),(116,-76,81,-27,27,4),(119,-75,81,-26,26,4)],cast,.55)
# Six separate intake and exhaust ports, bores as blind recesses, machined lip
for s in [-1,1]:
    for i,x in enumerate(centers):
        z=104.8 if s==1 else 102.7
        cut(head,cyl('Blind port',(x,s*28.4,z),5.6,13,None,axis=(0,s,0),ellipse=(1.10,.84),be=0,vertices=48))
        port=cyl('Machined port flange',(x,s*30.2,z),7.65,2.2,mach,axis=(0,s,0),ellipse=(1.07,.86),be=.35)
        cut(port,cyl('Port mouth',(x,s*30.2,z),5.6,6,None,axis=(0,s,0),ellipse=(1.10,.84),be=0))
        for dx in [-8.8,8.8]:
            flat_hex_boss('Port mounting',(x+dx,s*29.2,z+4.4),1.7,(0,s,0))
    box('Machined lower flange',(0,s*27,95),(152,4.5,3),mach,.5)
    box('Upper cam rail',(2,s*25.8,116.5),(150,4.4,4.3),cast,.5)
    for i,x in enumerate(centers):
        segment('Head cast web',(x-8,s*28.5,97),(x-5,s*27,116),1.4,cast)
for x in centers:
    cut(head,cyl('Combustion chamber recess',(x,0,93),10.1,5,None,be=0,vertices=96))
    # shallow cam support structures on exposed deck
    for y in [-10.6,10.6]:
        box('Cam carrier',(x,y,119),(13,10,5),cast,1.1)
        cyl('Cam bearing saddle',(x,y,121.4),4.8,2,mach,be=.35)
        bolt('Cam cap bolt',(x-5,y+3.7,122),1.35)
for s in [-1,1]:
    for x in [-69,-46,-23,0,23,46,70]:
        bolt('Head flange fastener',(x,s*23,119),1.75,depth=1.6)
# End casting detail
for y in [-16,16]:
    cyl('Cam housing boss',(80,y,111.5),7,4.2,cast,(1,0,0),.65)
    cyl('Cam plug',(82.4,y,111.5),4.9,1.5,steel,(1,0,0),.3)
print('HEAD built',flush=True)
# RWD oil sump, stepped front and deeper rear
part('04_RWD_Oil_Sump',1,cast,.32)
pan=tier('Oil sump upper casting',[(17,-76,77,-29,29,6),(23,-80,81,-32,32,6),(28,-80,81,-33,33,5)],cast,.7)
deep=tier('Rear deep oil well',[(0,-15,68,-21,22,6),(4,-22,74,-24,25,6),(14,-34,77,-28,29,5),(21,-39,79,-31,31,5)],cast,.9)
cut(pan,tier('Upper sump cavity',[(21,-72,73,-25,25,5),(31,-74,75,-28,28,5)],None,0))
for s in [-1,1]:
    for x in [-69,-54,-39,-24,-9,6,21,36,51,66]:
        flat_hex_boss('Sump bolt tab',(x,s*31.6,26.5),2.2,(0,0,1))
    for x in range(-15,70,12):
        segment('Oil pan vertical rib',(x,s*24,5.0),(x-3,s*30.4,22),1.45,cast)
    box('Pan perimeter flange',(0,s*32.2,26.4),(153,3.8,3.1),mach,.55)
for x in range(-15,65,10):
    box('Sump bottom cooling rib',(x,0,1.2),(2.5,42,3),cast,.65)
# drain plug on intake-side rear
cyl('Oil drain boss',(54,24.3,6.7),4.5,4.5,mach,(0,1,0),.5)
bolt('Drain plug',(54,27,6.7),3.0,(0,1,0),steel,2.2)
# front shallow recess detail
box('Front sump bridge',(-53,0,15),(38,42,5.5),cast,1.8)
# oil pan internal baffle bridges, not functional
for x in [-37,3,38,61]:
    box('Oil pan internal cast partition',(x,0,21.4),(2.5,49,3),cast,.5)
# rear timing cover (back of engine)
part('05_Rear_Timing_Case',1,cast,.30)
case=prism_yz('Rear timing cover',80,86,[(-27,33),(-32,44),(-29,74),(-25,99),(-19,120),(19,120),(25,99),(29,74),(32,44),(27,33)],cast,1.4)
cut(case,cyl('Crank rear opening',(83,0,44),10.2,12,None,axis=(1,0,0),be=0))
ring('Crank seal lip',(86.4,0,44),12,2.4,mach,(1,0,0))
for y in [-13,13]:
    cyl('Upper chain housing swell',(84.5,y,112.5),10,4,cast,(1,0,0),.7)
for y,z in [(-24,37),(24,37),(-27,59),(27,59),(-22,84),(22,84),(-16,115),(16,115),(0,119)]:
    flat_hex_boss('Timing cover bolt',(86,y,z),2.35,(1,0,0))
for s in [-1,1]:
    segment('Rear case rib',(85,s*20,46),(85,s*9,105),1.7,cast)
    segment('Rear case cross rib',(85,s*24,66),(85,0,53),1.3,cast)
# Black cylinder head cover: detailed raised plastic cast structure
part('06_Valve_Cover',1,black,.28)
vc=tier('Valve cover lower flange',[(119,-76,81,-27,27,5),(121,-77,82,-27,27,5),(125,-75,81,-25,25,5),(130,-74,79,-23,23,5)],black,.8)
# long molded rails for cam housings and central coil aisle
for s in [-1,1]:
    tier('Rounded cam cover rail',[(125,-72,77,s*13-8,s*13+8,4),(133,-70,75,s*13-7,s*13+7,4)],black,.75)
    for x in centers:
        box('Molded transverse rib',(x,s*22.5,126.3),(2.6,6.0,6.4),black,.5)
    for x in [-69,-46,-23,0,23,46,70]:
        cyl('Valve cover fastener molding',(x,s*25,122.6),2.8,5,black,be=.3)
        bolt('Valve cover fastener',(x,s*25,125.1),1.35,depth=1.2)
# coil recesses cut in central section; add plug recess collar
for x in centers:
    cut(vc,cyl('Coil plug recess',(x,0,130),4.0,11,None,be=0))
    ring('Coil plug seat',(x,0,130.0),4.1,1.25,black)
    box('Coil connector block',(x,3.8,130.0),(5.1,5,3.3),black,.5)
# crankcase breather and oil cap neck; slightly tall
cyl('Oil fill neck',(19,-12,133.2),5.7,5.6,black,be=.55)
for x,y in [(53,-13),(68,12)]:
    cyl('Breather/pump mount molded seat',(x,y,132.4),6.2,4.4,black,be=.8)
for x in [-62,-38,-14,10,34,58]:
    box('Longitudinal polymer reinforcing rib',(x,20.3,133),(17.5,2.5,2.2),black,.38)
part('07_Oil_Fill_Cap',1,black,.18)
cyl('Oil filler cap body',(19,-12,137.0),7.7,3.4,black,be=.45,vertices=64)
cyl('Raised cap face',(19,-12,139),5.2,1.6,black,be=.4)
for jj in range(12):
    t=jj*2*pi/12; box('Grip tooth',(19+7.1*cos(t),-12+7.1*sin(t),137.0),(3,2.5,3.7),black,.45,rot=(0,0,t))
# raised oil can symbolic shape
box('Cap raised handle',(19,-12,139.9),(7.5,2,1.1),black,.25)
print('LONG BLOCK complete',flush=True)

# ----------- V0.2: induction, exhaust and front auxiliaries -----------
# Cold side six runners with integral black plenum. +Y.
part('08_Intake_Plenum_and_Runners',2,black,.30)
for x in centers:
    # mounting necks merge into collector
    cyl('Intake port neck',(x,33.1,105),6.2,6.0,black,(0,1,0),.6,ellipse=(1.1,.87))
    tube('Curved inlet runner',[(x,34,105),(x,41.5,105),(x,46,101.5),(x*.9,49,97)],5.6,black,5,5)
pl=tier('Plastic intake collector',[(91,-70,67,41,50,3),(94,-73,70,39,55,4),(102,-73,70,38,55,4),(107,-69,66,38,53,4)],black,1.4)
for x in range(-67,70,9):
    box('Plenum transverse molded web',(x,53.5,99),(2.2,3.5,13),black,.45)
box('Longitudinal plenum seam',(0,54.5,95),(137,2.4,2.3),black,.4)
for x in [-66,-43,-22,0,23,46,66]:
    flat_hex_boss('Manifold mounts',(x,39.3,108),2.1,(0,0,1),black)
# intercooler side metal core, central on intake side
part('09_Water_Cooled_Charge_Air_Cooler',2,mach,.28)
coreIC=box('Charge cooler aluminum core',(0,59.2,86.3),(76,26.5,25),mach,1.2)
# stamped panels and surrounding perimeter rim
for z in [76.3,83,90,96.5]:
    box('Pressed intercooler strengthening ridge',(0,72.4,z),(72.8,2.5,2.4),mach,.45)
for x in [-35.8,35.8]:
    box('Core peripheral crimp seam',(x,59,86.5),(3,27.8,26.2),mach,.7)
for x,z in [(-30,92),(31,78)]:
    cyl('Coolant port',(x,74.4,z),3.8,6.5,mach,(0,1,0),.4)
    ring('Coolant coupling',(x,77,z),3.5,.75,mach,(0,1,0))
for x in [-30,30]:
    bolt('Intercooler mounting bolt',(x,69,99),1.7,depth=1.8)
# lower plastic end-tank / throttle inlet
part('10_Charge_Cooler_End_Tank_Throttle',2,black,.30)
end=tier('Lower plastic charge plenum',[(63,-36,30,47,65,5),(69,-42,38,45,73,4),(74,-39,38,45,73,3)],black,.75)
for x in range(-36,38,8):
    box('Ribbed cooler end tank',(x,72,69),(2.4,3.6,10),black,.4)
tube('Throttle duct transition',[(-35,59,67),(-44,57,65),(-51,54,60)],7.4,black,5,5)
cyl('Electronic throttle flange',(-51,54,60),9,4,black,(-1,0,0),.65)
cyl('Throttle body',(-54,54,60),7.5,5,mach,(1,0,0),.45)
cyl('Throttle connection',(-58,54,60),7.0,4.2,black,(1,0,0),.45)
box('Throttle motor',(-54,61,66),(10,9,10),black,1.7)
# twin exhaust manifolds separate front/rear three cylinders each
def manifold(indices,tx,name):
    part(name,2,turb,.32)
    for i in indices:
        x=centers[i]
        flange=cyl('Exhaust port flange',(x,-32.1,102.7),7.3,3,mach,(0,-1,0),.5,ellipse=(1.12,.87))
        tube('Cast 3-in-1 branch',[(x,-34,102.7),(x,-41,98),(x*.68+tx*.32,-44.7,86.5),(tx,-43,77)],4.9,turb,6,5)
    cyl('Collector merge outlet',(tx,-43,75.5),8.2,5.6,turb,be=.7)
    for dx in [-4.9,4.9]:bolt('Collector mounting bolt',(tx+dx,-43,74),1.8,depth=2.5)
manifold(range(3),-33,'11_Exhaust_Manifold_Cyl_1_3')
manifold(range(3,6),34,'12_Exhaust_Manifold_Cyl_4_6')
# turbocharger axis longitudinal: compact snail shape, turbine inward/down, compressor front.
# Sweep 2 increasingly larger volutes, distinctly asymmetric.
def volute(name,c,r0,r1,rr0,rr1,mat,phase=0):
    pts=[]
    for j in range(25):
        t=2*pi*j/24*.90+phase
        rr=r0+(r1-r0)*j/24
        pts.append((c[0],c[1]+rr*cos(t),c[2]+rr*sin(t)))
    # varying radius per Bézier point
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=4;cu.bevel_depth=1;cu.bevel_resolution=5;cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for i,(bp,p) in enumerate(zip(sp.bezier_points,pts)):
        bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO';bp.radius=rr0+(rr1-rr0)*i/(len(pts)-1)
    o=bpy.data.objects.new(name,cu);current.objects.link(o);cu.materials.append(mat);select(o);bpy.ops.object.convert(target='MESH');smooth(bpy.context.object)
def turbo(tx,name):
    part(name,2,mach,.25)
    cy=-47;cz=65.5
    # iron turbine rear, aluminum compressor forward; CHRA at center
    cyl('Turbine main iron housing',(tx+4.5,cy,cz),10,9.0,turb,(1,0,0),1.2,64)
    volute('Turbine spiral',(tx+4.8,cy,cz),6.6,11,3.1,5.5,turb,pi/2)
    cyl('Turbine outlet flange',(tx+11.1,cy,cz),8.8,5.5,turb,(1,0,0),.65)
    out=cyl('Turbine exhaust outlet',(tx+14.5,cy,cz),7.5,3.8,mach,(1,0,0),.4)
    cut(out,cyl('Turbine outlet blind recess',(tx+16,cy,cz),5.7,4.5,None,(1,0,0),0))
    cyl('Center bearing housing',(tx-2,cy,cz),6.6,7,steel,(1,0,0),.75)
    ring('Turbo V-band',(tx+1.6,cy,cz),8.9,.9,mach,(1,0,0))
    cyl('Compressor center',(tx-7.3,cy,cz),10.8,9.5,mach,(1,0,0),1.1,64)
    volute('Aluminum compressor scroll',(tx-8.5,cy,cz),6.8,11.5,3,5.2,mach,pi*.05)
    inlet=cyl('Compressor intake bell',(tx-13.4,cy,cz),8.3,5.7,mach,(1,0,0),.75,64)
    cut(inlet,cyl('Compressor inlet recessed bore',(tx-16.2,cy,cz),5.5,5.8,None,(1,0,0),0,64))
    # impeller suggestion in recess; simplified on purpose
    cyl('Compressor impeller hub',(tx-14.9,cy,cz),1.7,2.5,steel,(1,0,0),.3)
    for j in range(7):
        a=j*2*pi/7
        segment('Compressor impeller vane',(tx-15.5,cy+1.4*cos(a),cz+1.4*sin(a)),(tx-15.2,cy+4.6*cos(a+.20),cz+4.6*sin(a+.20)),.65,steel,0,12)
    # compressor discharge points down; wastegate and actuator near front
    tube('Compressor charge discharge',[(tx-8.5,cy-4,cz-8),(tx-9.3,cy-9,cz-11),(tx-14,cy-10,cz-9)],5.0,mach,4,4)
    cyl('Electronic wastegate actuator',(tx+1.5,cy-11.8,cz+10),5,7.6,black,(0,1,0),.65)
    box('Actuator mounting lug',(tx+4.7,cy-9,cz+7),(5,5,9),turb,.6)
    segment('Wastegate linkage',(tx+2,cy-15,cz+9),(tx+9,cy-10,cz+3),.9,steel)
    for y in [cy-5,cy+5]:
        bolt('Compressor fastener',(tx-11.4,y,cz+6),1.4,(-1,0,0),depth=1.5)
turbo(-33,'13_Turbocharger_Cyl_1_3')
turbo(34,'14_Turbocharger_Cyl_4_6')
# shielding kept partial so turbo assemblies remain visible
part('15_Turbo_Heat_Shield_Front',2,heat,.26)
def heatshield(tx):
    # curved folded metal shell with stamped longitudinal ridges, partly hides manifold
    prof=[(-38,100),(-47,99),(-54,90),(-58,79),(-55,74),(-53,80),(-50,89),(-45,96),(-38,97)]
    prism_yz('Folded manifold heat shield',tx-23,tx+23,prof,heat,.55)
    for dx in [-17,-6,5,16]:
        tube('Pressed shield stiffening ribs',[(tx+dx,-39,100),(tx+dx,-48,96),(tx+dx,-54,87),(tx+dx,-57,78)],.9,heat,4,3)
    for dx in [-18,18]:bolt('Shield fastener',(tx+dx,-45,98),2.1,depth=1.8)
heatshield(-34)
part('16_Turbo_Heat_Shield_Rear',2,heat,.26);heatshield(34)
# front accessory drive: visible pulleys and alternating belt around them on X front face.
part('17_Front_Accessory_Housing',2,cast,.32)
aux=tier('Front accessory support casting',[(31,-86,-77,-25,26,4),(47,-88,-77,-28,29,4),(66,-87,-77,-24,28,4),(85,-84,-77,-18,25,4)],cast,1.0)
for y,z in [(-22,39),(22,40),(23,61),(14,79),(-15,67)]:
    flat_hex_boss('Bracket fastener',(-88,y,z),3.2,(-1,0,0))
# alternator body high intake side
def alternator():
    part('18_Alternator',2,mach,.26)
    pos=(-83,19,73)
    cyl('Alternator aluminum front shell',pos,14,13,mach,(1,0,0),1.0,64)
    cyl('Alternator central stator',(-75,19,73),12.4,8.2,steel,(1,0,0),.6,64)
    cyl('Alternator rear shell',(-69.8,19,73),13.1,5.5,mach,(1,0,0),.7,64)
    # cage fins along circumference with dark slots
    for j in range(12):
        a=2*pi*j/12
        segment('Alternator vent cage rib',(-88,19+13*cos(a),73+13*sin(a)),(-69,19+12.6*cos(a),73+12.6*sin(a)),1.45,mach)
    cyl('Alternator shaft hub',(-91,19,73),6.5,5,mach,(1,0,0),.55)
    for y,z in [(10,79),(27,64)]:flat_hex_boss('Alternator mounting eye',(-77,y,z),3.5,(-1,0,0))
    box('Rear electrical regulator',(-66,24,76),(8,9,10),black,1)
alternator()
part('19_AC_Compressor',2,cast,.27)
cyl('AC compressor body',(-82,24,41),11.5,17,cast,(1,0,0),1,64)
for j in range(10):
    a=2*pi*j/10;segment('Compressor axial cast fin',(-90,24+10.6*cos(a),41+10.6*sin(a)),(-74,24+10.6*cos(a),41+10.6*sin(a)),1.4,mach)
cyl('Compressor clutch nose',(-92,24,41),7.3,4,mach,(1,0,0),.65)
box('AC connection manifold',(-77,32,46),(9,6,7),mach,1.1)
for z in [43,49]:cyl('AC hose connections',(-77,36,z),2.6,5,mach,(0,1,0),.3)
# Pulley system (five positions)
part('20_Belt_and_Pulleys',2,black,.23)
pulleys=[(0,43,13.2),(24,41,10.7),(19,73,8.8),(-2,63,5.6),(-19,53,8.0)]
for k,(y,z,r) in enumerate(pulleys):
    cyl('Serpentine pulley body',(-94,y,z),r,5.5,black,(1,0,0),.5,64)
    for dx in [-1.8,0,1.8]:ring('Pulley groove',(-94+dx,y,z),r-.6,.72,rubber,(1,0,0))
    cyl('Machined pulley center',(-97.2,y,z),r*.52,2.3,mach,(1,0,0),.35)
    bolt('Pulley retaining nut',(-98.7,y,z),r*.22,(-1,0,0),depth=1.7)
# Approximate continuous belt following a serpentine routing; flattened band cross section via rectangular sweep.
# path derived from pulley outside envelope: six smooth bends close to visible drive.
belt_points=[(-19,60),(-9,68),(10,78),(21,81),(28,74),(32,48),(29,34),(20,31),(7,31),(-5,30),(-14,38),(-23,47),(-26,53),(-19,60)]
# use cyclic smooth curve with slightly flattened ribbon cross-section
cu=bpy.data.curves.new('Accessory belt loop','CURVE');cu.dimensions='3D';cu.resolution_u=8;cu.bevel_depth=1.25;cu.bevel_resolution=2;cu.use_fill_caps=True
sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(belt_points)-2)
for bp,(y,z) in zip(sp.bezier_points,belt_points[:-1]):bp.co=(-94,y,z);bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
sp.use_cyclic_u=True
o=bpy.data.objects.new('Accessory drive belt',cu);current.objects.link(o);cu.materials.append(rubber);select(o);bpy.ops.object.convert(target='MESH');smooth(bpy.context.object)
# Y charge pipe from turbo compressor outlets around lower front to throttle. Separate plumbing network, collars.
part('21_Y_Charge_Pipe',2,black,.30)
tube('Front compressor branch',[(-47,-57,56),(-65,-54,47),(-83,-40,32),(-93,-22,26),(-91,9,26),(-78,31,35),(-63,47,50),(-59,54,60)],6.8,black,7,6)
tube('Rear compressor branch',[(20,-57,56),(3,-58,41),(-22,-57,36),(-46,-56,38),(-68,-51,42)],6.2,black,7,6)
for x,y,z,axis in [(-54,-55,50,(1,0,-.3)),(18,-57,54,(1,0,0)),(-88,-27,27,(0,1,0)),(-72,40,40,(1,1,1)),(-60,53,58,(1,0,1))]:
    ring('Charge pipe band clamp',(x,y,z),6.7,.85,mach,axis)
# engine-mounted turbo intake hoses; terminate at airbox interfaces (chassis boxes not included)
part('22_Front_Turbo_Inlet_Duct',2,black,.30)
tube('Front turbo clean air connection',[(-49,-47,65.5),(-61,-49,69),(-76,-47,82),(-86,-44,102),(-93,-44,112)],8.3,black,6,6)
for i in range(5):
    ring('Flexible intake bellows',(-74-i*1.6,-47+i*.2,80+i*2.0),8.3,.8,rubber,(-.5,.05,.86))
cyl('Airbox coupling mouth',(-93,-44,112),9.5,4.2,black,(-.3,0,1),.55)
part('23_Rear_Turbo_Inlet_Duct',2,black,.30)
tube('Rear turbo clean air connection',[(18,-47,65.5),(9,-47,77),(3,-42,98),(-6,-36,118),(-19,-27,133),(-41,-17,134),(-64,8,132),(-86,37,118)],7.9,black,7,6)
# In installed engine, duct can be hidden under top cover; stylized routing keeps it below decorative lid.
for i in range(5):ring('Flexible intake bellows',(-72-i*2.0,18+i*2.8,129-i*1.3),8,.8,rubber,(-.6,.75,-.26))
cyl('Airbox coupling mouth',(-86,37,118),9.0,4.5,black,(-.6,.7,-.3),.6)
# Oil filter module and engine side coolant pump
part('24_Oil_Filter_and_Coolant_Module',2,cast,.29)
box('Oil filter module mounting casting',(54,32,64),(17,10,22),cast,2.2)
cyl('Oil filter housing',(53,35,77),7.2,17,mach,(0,0,1),.75)
cyl('Black oil filter cap',(53,35,86),7.5,5,black,be=.6)
for j in range(8):
    a=2*pi*j/8;box('Filter cap grip',(53+6.6*cos(a),35+6.6*sin(a),86),(2.0,2.8,4.7),black,.3,rot=(0,0,a))
cyl('Coolant module body',(64,35,55),7.5,14,cast,(0,1,0),.9)
tube('Cast coolant neck',[(64,40,55),(70,45,57),(74,51,59)],3.9,mach)
# Simplified removable high-pressure fuel pump assembly and rails (kept visible with top cover removed)
part('25_Fuel_Pumps_and_Rail',2,mach,.26)
for x,y in [(53,-13),(68,12)]:
    cyl('High pressure pump body',(x,y,135.8),5.3,7.0,mach,be=.65)
    cyl('Pump upper steel cap',(x,y,139.7),4.2,2.7,steel,be=.35)
    segment('Fuel line from pump',(x,y,139),(x-7,-21,138),1.05,mach)
tube('High pressure rail',[(-62,-22,129.5),(-33,-23,129.5),(0,-23,129.5),(33,-23,129.5),(55,-22,132),(61,-21,138)],1.8,mach,5,4)
for x in centers:
    segment('Injector line',(x,-23,129.5),(x,-18,126),1.0,mach)
    cyl('Injector rail fitting',(x,-23,129.5),1.9,3.0,steel,be=.25)
# Stylized coolant line network, reinforcing engine complexity without tiny fragile wiring.
part('26_Coolant_Lines',2,rubber,.24)
tube('Turbo water supply',[(-49,-40,82),(-55,-37,68),(-64,-36,50),(-73,-30,43)],2.1,rubber,5,4)
tube('Turbo cooling crossover',[(31,-40,81),(13,-39,76),(-9,-38,78),(-38,-40,81),(-49,-40,82)],1.9,rubber,5,4)
tube('Intercooler coolant return',[(31,77,78),(44,76,77),(55,62,65),(64,50,59),(74,51,59)],2.3,rubber,5,4)
tube('Coolant supply to intercooler',[(-30,77,92),(-45,73,94),(-62,53,88),(-73,28,85),(-82,0,81)],2.25,rubber,5,4)
# G8x acoustic cover, original geometry approx using actual G82 images, not F97 full-width cover.
part('27_G82_Acoustic_Engine_Cover',2,black,.24)
# asymmetric polygon, front at left x=-; stock cover notably covers only head, not cooler.
outline=[(-70,-24),(-82,-16),(-83,12),(-65,27),(1,27),(5,20),(13,20),(18,27),(67,25),(78,14),(76,-17),(61,-26),(12,-26),(4,-20),(-5,-26)]
# ensure CCW
def area(p):return sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2
if area(outline)<0:outline=list(reversed(outline))
def scale_poly(p,f):return [(x*f,y*f) for x,y in p]
cover=loft('Faceted molded acoustic shell',[(141,outline),(144,outline),(148,scale_poly(outline,.95)),(150,scale_poly(outline,.91))],black,.9)
# chamfered raised textured spine and two groups of 3 angular vanes, like stock G8x top
spine=[(-69,3),(-75,13),(-60,21),(-5,19),(2,8),(-6,1)]
if area(spine)<0:spine.reverse()
loft('Sculpted lettering panel',[(148.8,spine),(152,[(x*.98,y*.96) for x,y in spine])],black,.55)
# angled rear sculpted bulge
rear_panel=[(10,3),(15,21),(64,18),(73,10),(67,-8),(25,-6)]
if area(rear_panel)<0:rear_panel.reverse()
loft('Raised rear cover sculpted panel',[(149,rear_panel),(153,[(x*.98,y*.92) for x,y in rear_panel])],black,.7)
# two banks of triangular recessed louvers; sloped planes using triangles/prisms on left side
for x0 in [-61,27]:
    box('Louver bank surround',(x0+13,-14.3,150),(40,17.5,3),black,.8)
    for j in range(3):
        x=x0+j*12
        # broad sloped vane molded in panel, wedge
        verts=[(x-4,-21.2,150.6),(x+6,-21.2,150.6),(x+6,-7.5,150.6),(x-4,-7.5,150.6),(x-3,-19.9,155.0),(x+5,-19.9,152.0),(x+5,-8.8,151.0),(x-3,-8.8,151.0)]
        mesh('Angular molded louver',verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],black,.38)
# oil cap access opening (position in central notch region)
cut(cover,cyl('Oil filler access opening',(19,-12,146.5),8.6,20,None,be=0,vertices=72))
ring('Oil access rim',(19,-12,150.1),8.6,.65,black)
# cover mounting feet, stand above head and ducts intentionally no final pin fit
for x,y in [(-64,-18),(-64,18),(57,-18),(57,18)]:
    cyl('Acoustic cover underside mount',(x,y,138.5),3.7,6.0,black,be=.55)
# relief lettering, separate components for color printing; size 4mm height (not exact badge)
def textmesh(name,string,loc,size,mat,rotation=0):
    cu=bpy.data.curves.new(name,'FONT');cu.body=string;cu.size=size;cu.extrude=.34;cu.bevel_depth=.07;cu.resolution_u=6
    o=bpy.data.objects.new(name,cu);current.objects.link(o);o.location=loc;o.rotation_euler.z=rotation;cu.materials.append(mat);select(o);bpy.ops.object.convert(target='MESH');return bpy.context.object
part('28_Cover_Lettering',2,white,.13)
textmesh('BMW M Power relief','BMW M Power',(-58,7.5,152.0),6.2,white)
# badge stripes and M read across width; not OEM dimensions. separate color meshes
for i,(name,mat) in enumerate([('29_M_Badge_Light_Blue',blue),('30_M_Badge_Dark_Blue',deepblue),('31_M_Badge_Red',red)]):
    part(name,2,mat,.15)
    box('M stripe',(-61+i*3,5.8,153.0),(2.3,5.8,.9),mat,.16,rot=(0,0,-.22))
print('V0.2 geometry built',flush=True)

# Source editable collections, rendering
scene=bpy.context.scene
# Lighting and orthographic inspection scene
studio=bpy.data.collections.new('STUDIO (render only)');root.children.link(studio)
def studio_add(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    studio.objects.link(o)
def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
floor_mat=material('Studio background',(.105,.13,.158),.08,.62)
bpy.ops.mesh.primitive_plane_add(size=1600,location=(0,0,-2.5));floor=bpy.context.object;studio_add(floor);floor.data.materials.append(floor_mat);floor.name='Studio floor'
bpy.ops.object.camera_add(location=(-330,-345,270));cam=bpy.context.object;studio_add(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=265;cam.data.clip_end=3000;cam.name='Inspection Camera'
def area_light(name,loc,power,size,color):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;studio_add(o);o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;aim(o,(0,0,68))
area_light('Key softbox',(-140,-180,280),190000,210,(1.0,.92,.83))
area_light('Cool fill',(-40,190,200),145000,180,(.77,.87,1))
area_light('Rear rim',(180,30,240),200000,160,(1,.96,.89))
area_light('Front fill',(-230,15,95),45000,120,(.95,.96,1))
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.17,.19,.22,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.6
scene.render.engine='CYCLES';scene.render.resolution_x=1100;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
def visibility(stage):
    for k,c in PARTS.items():
        hide=META[k]['stage']>stage
        c.hide_render=hide;c.hide_viewport=hide
def render(name,stage,loc,target,scale,exploded=False):
    visibility(stage);cam.location=loc;aim(cam,target);cam.data.ortho_scale=scale
    offsets={}
    if exploded:
        dz={'04_RWD_Oil_Sump':0,'01_Engine_Block':20,'02_Cylinder_Head_Gasket':36,'03_Cylinder_Head':52,'05_Rear_Timing_Case':20,'06_Valve_Cover':78,'07_Oil_Fill_Cap':89}
        for k,h in dz.items():
            for o in PARTS[k].objects:o.location.z+=h
            offsets[k]=h
    scene.render.filepath=OUT+'/'+name+'.png'
    print('Rendering',name,flush=True)
    bpy.ops.render.render(write_still=True)
    for k,h in offsets.items():
        for o in PARTS[k].objects:o.location.z-=h
# Save source scene with V0.2 geometry objects/material curves editable, studio camera.
visibility(2);cam.location=(-330,-345,270);aim(cam,(0,0,77));cam.data.ortho_scale=270
# Select no objects and hide studio floor from working viewport only (render still uses it)
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_distance=300
            a.spaces.active.region_3d.view_location=(0,0,75)
            a.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            a.spaces.active.clip_end=3000
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/S58_Editable_Source.blend')
# Geometry checkpoint: the independent resume script performs export/render.
print("SOURCE GENERATED. Run resume_s58.py in export or render mode.",flush=True)
