import bpy,hashlib,json
from pathlib import Path
fp=Path(r'C:/Users/juanp/Documents/ChatGPT/moba/tools/blender/tigre_na_brasa/tigre_na_brasa.blend')
def inspect_tigre_source(fp):
    previous=bpy.context.scene
    exact=[lib for lib in bpy.data.libraries if Path(bpy.path.abspath(lib.filepath)).resolve()==fp.resolve()]
    assert len(exact)==1
    lib=exact[0]
    scene=next(sc for sc in bpy.data.scenes if sc.library==lib and 'Lookdev' in sc.name)
    assert scene!=previous and scene.get('look_pattern','') in ('','de8006aed5e8ec3f62c54057d391c5f0fcb1797a49e45855287239df31f79791')
    if not scene.get('look_pattern',''):
        lib.reload()
    bpy.context.view_layer.update()
    temp=next(sc for sc in bpy.data.scenes if sc.library and Path(bpy.path.abspath(sc.library.filepath)).resolve()==fp.resolve() and 'Lookdev' in sc.name)
    try:
        rig=next(o for o in temp.objects if o.type=='ARMATURE')
        obs=[o for o in temp.objects if o.type=='MESH' and o.get('part')]
        mats={m for o in obs for m in o.data.materials}
        images={n.image for m in mats for n in m.node_tree.nodes if n.type=='TEX_IMAGE'}
        print('AUDITORIA '+json.dumps(dict(version=list(bpy.app.version),source=fp.name,sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),
            scene=temp.name,engine=temp.render.engine,rig=rig.name,units=temp.unit_settings.system,scale=temp.unit_settings.scale_length,parts=len(obs),
            vertices=sum(len(o.data.vertices) for o in obs),triangles=sum(len(o.data.loop_triangles) for o in obs),
            armature_bones=len(rig.data.bones),max_influences=max(sum(g.weight>0 for g in v.groups) for o in obs for v in o.data.vertices),
            materials=sorted(m.name for m in mats),images={i.name:[*i.size,hashlib.sha256(i.packed_file.data).hexdigest()] for i in images},
            sockets={o.name:o.parent_bone for o in temp.objects if o.name.startswith('Socket_')},
            tracks={tr.name:[tr.strips[0].action.name,tr.strips[0].frame_start,tr.strips[0].frame_end] for tr in rig.animation_data.nla_tracks},
            cameras=sorted(o.name for o in temp.objects if o.type=='CAMERA'),control=rig['Lombra_Hot'],
            uv=sorted({u.name for o in obs for u in o.data.uv_layers}),
            glow=temp.compositing_node_group.nodes['Lombra • Fog Glow'].inputs['Type'].default_value),sort_keys=True))
    finally:
        print('MOLDE_REABERTO',temp.get('look_pattern',''), [(ob.name,len(ob.data.vertices),len(ob.data.uv_layers.active.data)) for ob in temp.objects if ob.get('part','').startswith('Calçao')])
    print('CENA_PRESERVADA '+json.dumps(dict(active=bpy.context.scene.name,same=bpy.context.scene==previous,objects=len(previous.objects),scenes=list(bpy.data.scenes.keys()))))
inspect_tigre_source(fp)
