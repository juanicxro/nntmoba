"""Prova independente no Blender. A cena é restaurada para os padrões vazios antes da leitura glTF."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from provas import *
from mathutils.kdtree import KDTree
import binario

def activate(s,rig,name,frame):
    ad=rig.animation_data
    for tr in ad.nla_tracks:tr.mute=True
    ac=bpy.data.actions[name]
    ad.action=ac;ad.action_slot=ac.slots[0]
    s.frame_set(frame)
    bpy.context.view_layer.update()

def source_poses():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'tigre_na_brasa.blend'),load_ui=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    objs=model(scene)
    snapshots={}
    for tr in rig.animation_data.nla_tracks:
        name=tr.name
        for f in range(1,int(tr.strips[0].frame_end)+1):
            play(scene,rig,name,f)
            snapshots[name,f-1]=points(objs)
    return snapshots

def compare(a,b):
    tree=KDTree(len(a))
    for i,p in enumerate(a):tree.insert(p,i)
    tree.balance()
    return max(tree.find(p)[2] for p in b)
def motion(s,rig,meshes,socks,source,ref):
    results={};deltas={}
    for ac in sorted(bpy.data.actions,key=lambda a:a.name):
        name=ac.name;lo,hi=map(round,ac.frame_range)
        samples={};maxroot=0;verts={};err=0
        for f in range(lo,hi+1):
            activate(s,rig,name,f)
            pts=points(meshes)
            if f in (lo,hi,5,6,12,13,14):verts[f]=pts
            sockets={o.name:list(o.matrix_world.translation) for o in socks}
            root=rig.matrix_world@rig.pose.bones['Root'].head
            maxroot=max(maxroot,root.length)
            scene_sockets=ref['frames'][name][str(f-lo+1)]['sockets']
            diff=max((V(p)-V(scene_sockets[k])).length for k,p in sockets.items())
            err=max(err,diff)
            samples[f]=dict(sockets=sockets,root=list(root),min_z=float(pts[:,2].min()),max_z=float(pts[:,2].max()),
                max_socket_error_m=diff,nearest_vertex_error_m=compare(source[name,f-lo],pts))
        res=dict(interval=[lo,hi],frames=len(samples),max_root_m=maxroot,
            first_last_vertex_delta_m=float(np.linalg.norm(verts[lo]-verts[hi],axis=1).max()),
            max_socket_error_m=err,max_nearest_vertex_error_m=max(v['nearest_vertex_error_m'] for v in samples.values()))
        if name=='AA1_JabCross':
            res['jab_hold_m']=float(np.max(np.abs(verts[5]-verts[6])))
            res['cross_hold_m']=float(max(np.max(np.abs(verts[12]-verts[f])) for f in (13,14)))
        results[name]=res;deltas[name]=samples
    return results,deltas

def proof(it):
    out=BASE/'evidence'/it
    glb=ASSET/'tigre_na_brasa.glb'
    ref=json.loads((out/'rig.json').read_text())
    source=source_poses()
    # Não reutilizar qualquer câmera, Action, material ou armature da cena anterior.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    empty=dict(objects=len(scene.objects),meshes=len(bpy.data.meshes),armatures=len(bpy.data.armatures),actions=len(bpy.data.actions))
    assert not any(empty.values())
    scene.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(glb),disable_bone_shape=True,import_pack_images=True,merge_vertices=False)
    meshes=[o for o in scene.objects if o.type=='MESH']
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    socks=sorted((o for o in scene.objects if o.name.startswith('Socket_')),key=lambda o:o.name)
    rig.data.pose_position='REST'
    bpy.context.view_layer.update()
    ce=census(meshes)
    manifest=dict(blender=list(bpy.app.version),glb=glb.name,sha256=sha(glb),empty_scene_before_import=empty,
       reference_pose='REST',units='m',bbox=ce['bbox'],triangles=ce['totals']['triangles'],meshes=ce['meshes'],
       bones=len(rig.data.bones),bone_names=sorted(rig.data.bones.keys()),weights=check_weights(meshes),
       materials=sorted({m.name for o in meshes for m in o.data.materials}),fps=scene.render.fps,
       images={im.name:list(im.size) for im in bpy.data.images if im.type=='IMAGE' and im.packed_file})
    rig.data.pose_position='POSE'
    results,deltas=motion(scene,rig,meshes,socks,source,ref)
    manifest['actions']=results
    manifest['sockets']={}
    for obj in socks:
        pp=[V(deltas['AA1_JabCross'][i]['sockets'][obj.name]) for i in (0,5,12)]
        manifest['sockets'][obj.name]=dict(parent_bone=obj.parent_bone,parent_type=obj.parent_type,object_type=obj.type,
            start_frame_0=list(pp[0]),jab_frame_5=list(pp[1]),cross_frame_12=list(pp[2]),
            start_to_jab_m=(pp[1]-pp[0]).length,start_to_cross_m=(pp[2]-pp[0]).length)
    write(out/'reimport_frames.json',deltas)
    activate(scene,rig,'Idle_Combat',0)
    manifest['idle_bbox']=bbox(meshes)
    floor=studio(scene)
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=-.55
    cam=camera(scene,'Cam_MOBA_56',at=(0,0,.865),yaw=8,pitch=56,dist=36,ortho=None,dim=(1920,1080))
    cam.location=json.loads((BASE/'evidence'/'iter_02'/'uv.json').read_text())['projection']['location']
    look(cam,(0,0,.865));bpy.context.view_layer.update()
    manifest['proof']=dict(action=rig.animation_data.action.name,frame=scene.frame_current,**projection(scene,meshes))
    manifest['emission']=next(x for x in binario.inspect(glb)['materials'] if x['name']=='Tigre_Lombra')
    write(out/'reimport_manifest.json',manifest)
    render(scene,out/'11_reimport_proof_moba56.png')
    floor.hide_render=True
    scene.cycles.samples=16
    frames=[]
    for name,f,yaw in [('Idle_Combat',0,9),('Run',0,36),('AA1_JabCross',5,45),('AA1_JabCross',12,-47)]:
        activate(scene,rig,name,f)
        detail(scene,yaw,10,at=(0,-.1,.9),size=(760,800),scale=2.04)
        frames.append(capture(scene))
    panel(scene,out/'11b_reimport_clips.png',[frames[:2],frames[2:]])
if __name__=='__main__':proof(sys.argv[-1])

