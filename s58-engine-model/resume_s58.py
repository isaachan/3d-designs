import bpy, math, os, sys, struct, json, bmesh
from mathutils import Vector
OUT=sys.argv[sys.argv.index('--')+1]
mode=sys.argv[sys.argv.index('--')+2]
scene=bpy.context.scene;root=scene.collection
PARTS={c.name:c for c in bpy.data.collections if c.name[:2].isdigit() and c.name[2]=='_'}
PARTS=dict(sorted(PARTS.items()))
colors=['Cast aluminum','Graphite gasket','Cast aluminum','Cast aluminum','Cast aluminum','Molded black polymer','Molded black polymer','Molded black polymer','Machined aluminum','Molded black polymer','Turbine iron','Turbine iron','Machined aluminum','Machined aluminum','Heat shield','Heat shield','Cast aluminum','Machined aluminum','Cast aluminum','Molded black polymer','Molded black polymer','Molded black polymer','Molded black polymer','Cast aluminum','Machined aluminum','Rubber','Molded black polymer','Badge lettering','Light blue','Dark blue','Red']
vox=[.30,.22,.29,.32,.30,.28,.18,.30,.28,.30,.32,.32,.25,.25,.26,.26,.32,.26,.27,.23,.30,.30,.30,.29,.26,.24,.24,.13,.15,.15,.15]
META={}
for name,col in PARTS.items():
    i=int(name[:2]); META[name]={'stage':1 if i<=7 else 2,'color':[round(x,4) for x in bpy.data.materials[colors[i-1]].diffuse_color],'voxel':vox[i-1],'export':True}
    # Fix orientation of all closed constituent meshes before surface merging.
    for o in col.objects:
        if o.type=='MESH':
            bm=bmesh.new();bm.from_mesh(o.data)
            if bm.faces:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(o.data);bm.free()
def select(o):
    for a in bpy.context.selected_objects:a.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
def visibility(stage):
    for k,c in PARTS.items():
        hide=META[k]['stage']>stage;c.hide_render=hide;c.hide_viewport=hide
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
if mode=='render':
    cam=scene.camera
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.cycles.max_bounces=2;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.10
    scene.render.resolution_x=780;scene.render.resolution_y=640;scene.render.resolution_percentage=100
    # Bright studio environment; practical renders using CPU, not OpenGL/EGL.
    scene.render.image_settings.file_format='PNG'
    # Brighter neutral inspection render: geometry is unchanged. Reduce polished-metal noise.
    scene.view_settings.exposure=.55
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        bs=m.node_tree.nodes.get('Principled BSDF')
        if bs:
            metal=bs.inputs['Metallic'].default_value
            bs.inputs['Metallic'].default_value=min(metal,.32)
            bs.inputs['Roughness'].default_value=max(bs.inputs['Roughness'].default_value,.46)
    floor=bpy.data.materials.get('Studio background')
    if floor:
        floor.diffuse_color=(.20,.235,.28,1)
        floor.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=floor.diffuse_color
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.30,.34,.39,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.85
    power={'Key softbox':304000,'Cool fill':232000,'Rear rim':320000,'Front fill':72000}
    for o in bpy.data.collections['STUDIO (render only)'].objects:
        if o.type=='LIGHT' and o.name in power:o.data.energy=power[o.name]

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
    render('S58_V0.1_Exploded',1,(-340,-320,275),(0,0,112),303,True)
    render('S58_V0.2_Exhaust_Side',2,(-330,-345,250),(0,0,77),268)
    render('S58_V0.2_Intake_Side',2,(-330,345,236),(0,0,77),268)
    visibility(2);cam.location=(-330,-345,270);aim(cam,(0,0,77));cam.data.ortho_scale=270
    # studio floor hidden in work viewport (not renders)
    for o in bpy.data.collections['STUDIO (render only)'].objects:
        if o.type=='MESH':o.hide_set(True)
    for s in bpy.data.screens:
        for a in s.areas:
            if a.type=='VIEW_3D':
                a.spaces.active.shading.color_type='MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=OUT+'/S58_Editable_Source.blend')
    print('RENDERS DONE',flush=True)
elif mode=='export':
    visibility(2);bpy.context.view_layer.update()
    # The export step from the generator (unmodified mesh pipeline).
    export_code=open(os.path.join(os.path.dirname(__file__),'export_fast.py')).read()
    exec(compile(export_code,'s58_mesh_export','exec'),globals())
