"""Portão 4. Mantém as peças editáveis no .blend e agrupa por personagem e cigarro no glTF."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from provas import *
import binario

def select(objs,active):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:ob.select_set(True)
    bpy.context.view_layer.objects.active=active
def display(scene,rig):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=False
            sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
            sp.region_3d.view_distance=3.20
            sp.region_3d.view_location=(0,0,.9)
            sp.region_3d.view_rotation=V((-.08,1,-.19)).to_track_quat('-Z','Y')
    for m in bpy.data.materials:
        if m.name not in MAT_KEYS:continue
        tree=m.node_tree
        tex=next(n for n in tree.nodes if n.type=='TEX_IMAGE' and 'Albedo' in n.image.name)
        tree.nodes.active=tex
    select([rig],rig)
def export(it):
    out=BASE/'evidence'/it
    src=out/'Versions'/'animacao.blend'
    scene=fresh(src)
    scene.name='Tigre na Brasa • v0'
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    meshes=model(scene)
    sockets=[o for o in scene.objects if o.name.startswith('Socket_')]
    for o in list(scene.objects):
        if o.type=='CAMERA' and o.name!='Cam_MOBA_56':bpy.data.objects.remove(o,do_unlink=True)
    scene.render.filepath='//evidence/preview_'
    scene.cycles.samples=24
    scene.render.fps=24
    scene.render.resolution_percentage=100
    game(scene,(1920,1080))
    rig.data.pose_position='REST'
    bpy.context.view_layer.update()
    for ob in meshes:
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data);bm.free();ob.data.update()
    select(meshes+[rig],rig)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.context.view_layer.update()
    report=dict(source=sha(src),bbox=bbox(meshes),transforms={o.name:dict(location=list(o.location),rotation=list(o.rotation_euler),scale=list(o.scale)) for o in meshes+[rig]},
           nla={tr.name:[tr.strips[0].frame_start,tr.strips[0].frame_end] for tr in rig.animation_data.nla_tracks},
           weights=check_weights(meshes))
    for im in bpy.data.images:
        if im.name.startswith('T_Tigre_'):
            path=ASSET/im.name
            if path.suffix!='.png':path=path.with_suffix('.png')
            assert sha(im.filepath)==sha(path)
            im.filepath=str(path)
            im.pack()
    rig.data.pose_position='POSE'
    play(scene,rig,'Idle_Combat',1)
    # Propriedade animável visível na armature. O GLB usa o fator do material.
    rig['Lombra']=0.0
    rig.id_properties_ui('Lombra').update(min=0.,max=1.,description='De 0 a 1. A brasa acende a partir de 0,50.')
    m=bpy.data.materials['Tigre_Lombra']
    inp=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    dr=inp.driver_add('default_value').driver
    var=dr.variables.new();var.name='lombra';var.type='SINGLE_PROP';var.targets[0].id=rig;var.targets[0].data_path='["Lombra"]'
    dr.expression='2.25 if lombra >= 0.5 else 0.0'
    report['driver']={}
    for v in (0.49,.5,0.):
        rig['Lombra']=v;rig.update_tag()
        scene.frame_set(1);bpy.context.view_layer.update()
        report['driver'][str(v)]=m.node_tree.evaluated_get(bpy.context.evaluated_depsgraph_get()).nodes['Principled BSDF'].inputs['Emission Strength'].default_value
    display(scene,rig)
    blend=BASE/'tigre_na_brasa.blend'
    if blend.exists():raise FileExistsError(blend)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,relative_remap=True)
    # Não modificar o arquivo salvo. Juntar apenas a cópia em memória para reduzir chamadas de desenho.
    inp.driver_remove('default_value');inp.default_value=2.25
    cigar=next(o for o in meshes if o['part']=='Cigarro')
    parts=[o for o in meshes if o!=cigar]
    body=next(o for o in parts if o['part']=='Jaqueta')
    select(parts,body)
    bpy.ops.object.join()
    body.name='Tigre_Body';body.data.name=body.name
    cigar.name='Cigarro';cigar.data.name=cigar.name
    for o in (body,cigar):
        for k in list(o.keys()):del o[k]
    select([body,cigar,rig]+sockets,rig)
    for tr in rig.animation_data.nla_tracks:tr.mute=False
    raw=out/'Versions'/'blender_export.glb'
    if raw.exists():raise FileExistsError(raw)
    config=dict(export_format='GLB',use_selection=True,export_yup=True,export_def_bones=True,export_animations=True,
          export_skins=True,export_influence_nb=4,export_all_influences=False,export_leaf_bone=False,
          export_animation_mode='NLA_TRACKS',export_anim_slide_to_zero=True,export_frame_range=False,
          export_force_sampling=True,export_frame_step=1,export_optimize_animation_size=False,
          export_rest_position_armature=True,export_apply=False,export_materials='EXPORT',export_image_format='AUTO',
          export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)
    bpy.ops.export_scene.gltf(filepath=str(raw),**config)
    path=ASSET/'tigre_na_brasa.glb'
    binario.package(raw,path)
    report.update(raw_sha256=sha(raw),glb_sha256=sha(path),blend_sha256=sha(blend),parameters=config)
    write(out/'exportacao.json',report)
    write(out/'glb.json',binario.inspect(path))
if __name__=='__main__':export(sys.argv[-1])

