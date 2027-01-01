# executed by resume_s58.py after loading and correcting source scene
import numpy as np, time
def apply(ob,m):
    select(ob);bpy.ops.object.modifier_apply(modifier=m.name)
def joined_copy(col):
    verts=[];faces=[];start=0
    for o in col.objects:
        if o.type!='MESH':continue
        m=o.data
        co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        mat=np.array(o.matrix_world,dtype=np.float32)
        co=co@mat[:3,:3].T+mat[:3,3]
        verts.extend(co.tolist());faces.extend([tuple(i+start for i in p.vertices) for p in m.polygons]);start+=len(co)
    me=bpy.data.meshes.new('Export composite');me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new('TEMP export',me);root.objects.link(ob)
    return ob
def info_and_stl(ob,path):
    m=ob.data;m.calc_loop_triangles();n=len(m.loop_triangles);nv=len(m.vertices)
    v=np.empty(nv*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    faces=np.empty(n*3,np.int32);m.loop_triangles.foreach_get('vertices',faces);faces=faces.reshape(-1,3)
    tri=v[faces];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ln=np.linalg.norm(norm,axis=1);norm/=np.where(ln>1e-16,ln,1)[:,None]
    a=np.zeros(n,dtype=[('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')]);a['normal']=norm;a['vertices']=tri
    with open(path,'wb') as f:
        f.write(b'S58 1:4 display model; merged, decimated'.ljust(80,b' '));f.write(struct.pack('<I',n));a.tofile(f)
    # Edge use and component count based on actual mesh. Bmesh only after adaptive meshing and decimation.
    bm=bmesh.new();bm.from_mesh(m)
    non=sum(not e.is_manifold for e in bm.edges)
    seen=set();islands=0
    for u in bm.verts:
        if u in seen:continue
        islands+=1;seen.add(u);stack=[u]
        while stack:
            curr=stack.pop()
            for e in curr.link_edges:
                nxt=e.other_vert(curr)
                if nxt not in seen:seen.add(nxt);stack.append(nxt)
    vol=bm.calc_volume(signed=False);bm.free()
    return {'triangles':n,'vertices':nv,'nonmanifold_edges':non,'connected_islands':islands,'volume_mm3':round(vol,1),'bounds_mm':[[round(float(a),3) for a in v.min(axis=0)],[round(float(a),3) for a in v.max(axis=0)]]}
report={}
# Determine world transforms, then unlink heavy scene from viewport after each processed component
for k,c in PARTS.items():
    print('START',k,flush=True);ob=joined_copy(c)
    c.hide_viewport=True
    n=int(k[:2])
    # Actual 0.4 mm nozzle scale: 0.35--0.45mm VDB for large casting/ducts;
    # smaller voxel for gasket, badges, etc. Adaptive mesh reduces planar surfaces.
    voxel=META[k]['voxel'] if n in [2,7,28,29,30,31] else max(.36,META[k]['voxel'])
    if n in [1,3,4,6,8,9,21,27]:voxel=max(voxel,.42)
    select(ob);ob.data.remesh_voxel_size=voxel;ob.data.remesh_voxel_adaptivity=.15
    try:bpy.ops.object.voxel_remesh()
    except Exception as e:print('REMESH ERROR',k,e,flush=True)
    # Reorient surfaces after voxel union.
    bm=bmesh.new();bm.from_mesh(ob.data)
    if bm.faces:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data);bm.free()
    ob.data.calc_loop_triangles()
    lim=165000 if n in [1,3,4,6,27] else 85000
    count=len(ob.data.loop_triangles)
    if count>lim:
        mod=ob.modifiers.new('Export mesh simplification','DECIMATE');mod.decimate_type='COLLAPSE';mod.ratio=lim/count;mod.use_collapse_triangulate=True
        apply(ob,mod)
    report[k]={**META[k],'voxel':voxel,**info_and_stl(ob,OUT+'/parts/'+k+'.stl')}
    print('EXPORTED',k,report[k],flush=True)
    bpy.data.objects.remove(ob,do_unlink=True)
    # checkpoint report after each successful part
    with open(OUT+'/mesh_report.json','w') as f:json.dump(report,f,indent=2)
print('DONE',flush=True)
