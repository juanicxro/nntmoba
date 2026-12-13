"""Comparação de guarda a partir do .blend entregue, com o driver da armature."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from provas import *
def show(out):
    path=BASE/'tigre_na_brasa.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    play(scene,rig,'Idle_Combat',1)
    scene.cycles.samples=32
    scene.render.image_settings.file_format='PNG'
    # Piso de estúdio contínuo para conferir o contato do tênis.
    g=scene.objects['Piso_Auditoria'].active_material.node_tree.nodes['Principled BSDF']
    g.inputs['Base Color'].default_value=(.094,.089,.105,1)
    camera(scene,'Retrato',(0,-.035,.895),yaw=14,pitch=12,ortho=2.0,dim=(760,1040))
    states=[];shots=[]
    for level in [.49,.50]:
        rig['Lombra']=level
        rig.update_tag()
        scene.frame_set(1)
        bpy.context.view_layer.update()
        nt=bpy.data.materials['Tigre_Lombra'].node_tree.evaluated_get(bpy.context.evaluated_depsgraph_get())
        states.append(dict(Lombra=rig['Lombra'],emission=nt.nodes['Principled BSDF'].inputs['Emission Strength'].default_value))
        shots.append(capture(scene))
    panel(scene,out/'11c_idle_lombra.png',[shots])
    write(out/'guarda.json',dict(sha256=sha(path),action='Idle_Combat',frame=1,states=states))
if __name__=='__main__':show(BASE/'evidence'/sys.argv[-1])

