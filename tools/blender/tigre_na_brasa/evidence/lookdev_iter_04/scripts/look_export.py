"""Salva a cena editável, fixa o referencial do bake e exporta os três NLA Tracks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_shader import *
from look_bake import getarr,setuv
from exportar import display
import binario

def normals(obs):
    rows={}
    for o in obs:
        m=o.data;m.calc_loop_triangles()
        bm=bmesh.new();bm.from_mesh(m);bm.normal_update()
        v=bm.calc_volume(signed=True) if all(e.is_manifold for e in bm.edges) else None
        rows[o.name]=dict(
            min_triangle_area_m2=min(t.area for t in m.loop_triangles),
            inconsistent_manifold_edges=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
            min_normal_length=min(c.vector.length for c in m.corner_normals),
            max_normal_length=max(c.vector.length for c in m.corner_normals),
            closed_signed_volume_m3=v,
            nonmanifold_over_two=sum(len(e.link_faces)>2 for e in bm.edges))
        bm.free()
    return rows

def rigid_report(obs):
    return {o.name:dict(location=list(o.location),rotation=list(o.rotation_euler),
        scale=list(o.scale),world=[list(row) for row in o.matrix_world]) for o in obs}

def triangulate(o):
    """A triangulação do bake usa loop_triangles e as normais de canto dos quads."""
    src=o.data
    src.calc_loop_triangles()
    inds=np.array([tuple(t.loops) for t in src.loop_triangles],np.int32).reshape(-1)
    pos=getarr(src.vertices,'co')
    uv=getarr(src.uv_layers['UV_Tigre'].data,'uv',2)[inds]
    normals=getarr(src.corner_normals,'vector')[inds]
    tri=bpy.data.meshes.new(o.name+' • export')
    tri.from_pydata(pos,[],[list(t.vertices) for t in src.loop_triangles])
    for mat in src.materials:tri.materials.append(mat)
    for p,t in zip(tri.polygons,src.loop_triangles):
        p.use_smooth=True;p.material_index=t.material_index
    tri.update()
    setuv(tri,uv)
    tri.normals_split_custom_set(normals.tolist())
    tri.calc_tangents(uvmap='UV_Tigre')
    n=getarr(tri.corner_normals,'vector')
    t=getarr(tri.loops,'tangent')
    tg=dict(triangles=len(tri.polygons),max_corner_normal_error=float(np.linalg.norm(n-normals,axis=1).max()),
        min_tangent_length=float(np.linalg.norm(t,axis=1).min()),max_tangent_length=float(np.linalg.norm(t,axis=1).max()),
        max_dot_abs=float(np.abs((t*n).sum(axis=1)).max()),bad_uv=int((~np.isfinite(uv)).sum()))
    assert tg['bad_uv']==0 and np.isfinite(n).all() and np.isfinite(t).all()
    groupnames=[v.name for v in o.vertex_groups]
    weights=[[(groupnames[g.group],g.weight) for g in v.groups if g.weight>0] for v in src.vertices]
    o.data=tri
    for name in groupnames:
        if name not in o.vertex_groups:o.vertex_groups.new(name=name)
    for idx,w in enumerate(weights):
        for name,nw in w:o.vertex_groups[name].add([idx],nw,'REPLACE')
    tri.update()
    return tg

def export(it):
    out=evidence(it)
    src=out/'Versions'/'B_lookdev.blend'
    dst=out/'Versions'/'tigre_na_brasa.blend'
    raw=out/'Versions'/'Blender_PBR.glb'
    if dst.exists() or raw.exists():raise FileExistsError(dst)
    s,r=restore(src)
    obs=model(s);socks=[o for o in s.objects if o.name.startswith('Socket_')]
    s.name='Tigre na Brasa • Lookdev'
    for k in ('look_custom','look_moved','look_triangles'):
        if k in s:del s[k]
    s.render.filepath='//evidence/preview_'
    s.render.fps=24;s.render.fps_base=1.
    s.frame_start=1;s.frame_end=25
    gpu(s,96);s.cycles.adaptive_threshold=.009
    hero(s);scale_fog(s,36.)
    r.data.pose_position='REST';bpy.context.view_layer.update()
    ref=points(obs)
    select(obs+[r],r)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.context.view_layer.update()
    report=dict(source=sha(src),sha256_script=sha(__file__),
        transform_delta_m=float(np.linalg.norm(points(obs)-ref,axis=1).max()),
        transforms=rigid_report(obs+[r]),normals=normals(obs),scene=census(obs),
        weights=check_weights(obs),fps=s.render.fps,
        nla={tr.name:[tr.strips[0].frame_start,tr.strips[0].frame_end] for tr in r.animation_data.nla_tracks},
        sockets={o.name:o.parent_bone for o in socks},bones=[b.name for b in r.data.bones if b.use_deform])
    assert report['transform_delta_m']<1e-6 and all(x['location']==[0]*3 and x['rotation']==[0]*3 and x['scale']==[1]*3 for x in report['transforms'].values())
    assert report['weights']['max_bone_influences']<=4 and report['weights']['max_weight_sum_error']<1e-5
    assert all(x['inconsistent_manifold_edges']==0 and x['min_normal_length']>.999 and x['nonmanifold_over_two']==0 and x['min_triangle_area_m2']>1e-11 and (x['closed_signed_volume_m3'] or 0)>=0 for x in report['normals'].values())
    for im in bpy.data.images:
        if im.name.startswith('T_Tigre_'):
            assert sha(out/im.name)==hashlib.sha256(im.packed_file.data).hexdigest()
            # O arquivo publicado fica em tools/blender/tigre_na_brasa.
            path='//../../../assets/characters/tigre_na_brasa/'+im.name
            im.filepath_raw=path;im.packed_files[0].filepath=path
    r.data.pose_position='POSE';play(s,r,'Idle_Combat',1)
    report['shader']=snapshot(s,r)
    assert len(report['shader']['textures'])==5
    assert [report['shader']['levels'][x]>0 for x in ('0.49','0.5')]==[False,True]
    display(s,r)
    s.tool_settings.use_keyframe_insert_auto=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=False)
    report['blend_sha256']=sha(dst)
    # Somente a cópia de exportação muda abaixo. A paleta e os canais são codificados em look_pack.py.
    for name in MAT_KEYS:
        tr=bpy.data.materials[name].node_tree
        if tr.animation_data:tr.animation_data_clear()
        p=tr.nodes['Principled BSDF']
        for k in ('Roughness','Metallic','Emission Color'):
            for link in list(p.inputs[k].links):tr.links.remove(link)
        p.inputs['Emission Strength'].default_value=0.
        p.inputs['Emission Color'].default_value=(0,0,0,1)
        p.inputs['Metallic'].default_value=1.
        p.inputs['Roughness'].default_value=1.
    cigar=next(o for o in obs if o['part']=='Cigarro')
    parts=[o for o in obs if o!=cigar]
    body=next(o for o in parts if o['part']=='Jaqueta')
    select(parts,body);bpy.ops.object.join()
    body.name='Tigre_Body';cigar.name='Cigarro'
    for o in (body,cigar):
        for k in list(o.keys()):del o[k]
        o.data.name=o.name+'_Base'
    report['triangulation']={o.name:triangulate(o) for o in (body,cigar)}
    for o in (body,cigar):o.data.name=o.name
    report['joined_weights']=check_weights([body,cigar])
    print('TRI',report['triangulation'],report['joined_weights'],flush=True)
    assert report['weights']==report['joined_weights']
    select([body,cigar,r]+socks,r)
    for tr in r.animation_data.nla_tracks:tr.mute=False
    cfg=dict(export_format='GLB',use_selection=True,export_yup=True,export_def_bones=True,
         export_animations=True,export_skins=True,export_influence_nb=4,export_all_influences=False,
         export_leaf_bone=False,export_animation_mode='NLA_TRACKS',export_anim_slide_to_zero=True,
         export_frame_range=False,export_force_sampling=True,export_frame_step=1,
         export_optimize_animation_size=False,export_rest_position_armature=True,
         export_apply=False,export_materials='EXPORT',export_image_format='AUTO',
         export_texcoords=True,export_normals=True,export_tangents=True,export_cameras=False,export_lights=False)
    bpy.ops.export_scene.gltf(filepath=str(raw),**cfg)
    report.update(raw_sha256=sha(raw),parameters=cfg)
    write(out/'C_export.json',report)
if __name__=='__main__':export(sys.argv[-1])

