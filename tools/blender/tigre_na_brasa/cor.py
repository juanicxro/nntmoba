from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from materiais import *
out=BASE/'evidence'/sys.argv[-1]
scene=fresh(out/'Versions'/('geometria_'+sys.argv[-1]+'.blend'))
apply_uv(scene,out)
studio(scene)
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.view_settings.exposure=-.55
a={}
for name in ('05c_moba','06c_moba','06d_detalhe'):
    energy=heat(.5 if name.startswith('06') else .1)
    if energy:
        p=bpy.data.materials['Tigre_Lombra'].node_tree.nodes['Principled BSDF']
        p.inputs['Emission Strength'].default_value=2.25
        energy=p.inputs['Emission Strength'].default_value
    if name.endswith('moba'):moba(scene,model(scene),dim=(1600,1000))
    else:camera(scene,'Detalhe',yaw=12,pitch=13,dist=6.9,ortho=None,dim=(850,1080))
    a[name]=dict(view=scene.view_settings.view_transform,exposure=scene.view_settings.exposure,energy=energy,**projection(scene,model(scene)))
    render(scene,out/(name+'.png'))
write(out/'cor.json',a)
