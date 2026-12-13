"""Pranchas de argila e teste dos painéis frontais dos shorts no Cycles."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
def gate(it,phase):
    out=evidence(it)
    path=out/'Versions'/'A_escultura_uv.blend'
    s,r=restore(path)
    gpu(s,36);lights(s,True);fl=floor(s)
    clay=mat_simple('Argila grafite',(.365,.368,.372),.74)
    replace(s,clay)
    fl.active_material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.091,.093,.102,1)
    s.view_settings.exposure=-.02
    if phase=='clay':
        detail(s,17,9,at=(0,-.157,1.46),size=(1380,1080),scale=1.035)
        render(s,out/'A1_closeup_face_hands_clay.png')
        hero(s,(830,1120))
        imgs=[capture(s)]
        detail(s,128,10,at=(0,-.057,.89),size=(830,1120),scale=2.012)
        imgs.append(capture(s))
        panel(s,out/'A2_fullbody_clay_compare.png',[imgs])
    else:
        a=np.load(out/'A_malha_quadriculada.npz')
        imgs=[]
        shader=mat_simple('UV • sarja',(.2,.1,.1),.65)
        tree=shader.node_tree
        tex=tree.nodes.new('ShaderNodeTexImage')
        tree.links.new(tex.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
        for obj in model(s):
            if obj['part'].startswith(('Calçao','Cos_elastico')):
                for sl in obj.material_slots:sl.material=shader
        at=(0,-.035,.803)
        for k in ['grade','limpo']:
            b=a[k][::-1].astype(np.float32)/255.
            b=np.where(b<.04045,b/12.92,((b+.055)/1.055)**2.4)
            im=bpy.data.images.new('UV • '+k,width=N,height=N,float_buffer=True)
            im.pixels.foreach_set(np.ascontiguousarray(np.dstack([b,np.ones_like(b[:,:,0])]),dtype=np.float32).ravel())
            im.update();tex.image=im
            detail(s,YAW,PITCH,at=at,size=(916,670),scale=.765)
            imgs.append(capture(s))
        rows=[imgs]
        if it=='lookdev_iter_05':
            r.data.pose_position='REST'
            bpy.context.view_layer.update()
            detail(s,0,0,at=(0,0,.891),size=(916,670),scale=.765)
            images=[]
            for k in ['grade','limpo']:
                tex.image=bpy.data.images['UV • '+k]
                images.append(capture(s))
            rows.append(images)
            r.data.pose_position='POSE';bpy.context.view_layer.update()
        panel(s,out/'A3_shorts_uv_check.png',rows)
    write(out/('A_render_'+phase+'.json'),dict(blend=sha(path),samples=s.cycles.samples,render=s.render.engine,
          device=s.cycles.device,frame=s.frame_current,tracks=[t.name for t in r.animation_data.nla_tracks if not t.mute],
          captures={q.name:sha(q) for q in out.glob('A*.png') if (q.name.startswith('A3'))==(phase!='clay')}))
if __name__=='__main__':gate(*sys.argv[-2:])

