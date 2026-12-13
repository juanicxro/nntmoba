"""Auditoria adicional do .blend efetivamente publicado, sem salvar alterações nele."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_shader import *
from look_contact import contact
def run(it):
    out=evidence(it);path=BASE/'tigre_na_brasa.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE');obs=model(s)
    meta=dict(blend=sha(path),libraries=[l.name for l in bpy.data.libraries],scenes=list(bpy.data.scenes.keys()),
        renderer=s.render.engine,default_camera=s.camera.name,default_heat=r['Lombra_Hot'],
        active_tracks=[tr.name for tr in r.animation_data.nla_tracks if not tr.mute],
        shader=snapshot(s,r),cameras={},frame=s.frame_current)
    r.data.pose_position='REST';bpy.context.view_layer.update()
    meta.update(pose=r.data.pose_position,bbox=bbox(obs),meshes=len(obs),feet=footpos(obs),
        finger_rest=contact(s,('Dedo','Polegar','Bandagens')))
    gpu(s,64);scale_fog(s,22.)
    imgs=[]
    for key,angle,width in [('front',0,858),('side',90,528),('back',180,858)]:
        camera(s,'Orto_'+key,(0,0,.951),yaw=angle,pitch=0,ortho=2.036,dim=(width,1096))
        meta['cameras'][key]=projection(s,obs)
        imgs.append(capture(s))
    dest=out/'C8_blend_turnaround.png'
    panel(s,dest,[imgs])
    meta.update(image=dest.name,sha256=sha(dest))
    write(out/'C8_blend_turnaround.json',meta)
if __name__=='__main__':run(sys.argv[-1])

