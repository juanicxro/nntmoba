"""Amostras não destrutivas da geometria anterior, na guarda e em repouso."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from provas import *
s=fresh(BASE/'tigre_na_brasa_v0_backup.blend')
r=next(o for o in s.objects if o.type=='ARMATURE')
print('Rig',r.name,s['reference_scale'],r.keys(),s.camera.name)
print('lights',[(o.name,o.data.energy) for o in s.objects if o.type=='LIGHT'])
specs=build(); k=s['reference_scale']
play(s,r,'Idle_Combat',1)
cam=camera(s,'Medida',(0,-.035,.895),yaw=14,pitch=12,ortho=2.,dim=(760,1040))
d=bpy.context.evaluated_depsgraph_get()
data={}
for ob in model(s):
    o=specs[ob['part_index']]
    p=np.array([v.co for v in ob.data.vertices])/k
    p[:,2]=866-p[:,2]
    if np.max(abs(p-o['pts']))>.02:print(ob['part'],'delta',np.abs(p-o['pts']).max())
    a=points([ob])
    local=np.array([cam.matrix_world.inverted()@Vector(v) for v in a])
    info={'rest':p.tolist(),'world':a.tolist(),'projected':(local[:,:2]*[520,-520]+[380,520]).tolist()}
    data[ob['part']]=info
print([(o.name,o.parent.name if o.parent else None,list(o.location),o.matrix_world.translation[:]) for o in model(s)[:3]])
dst=BASE/'evidence'/sys.argv[-1]/'base_v0.json'
if not dst.exists():write(dst,data)
print('Compositor',str([p.identifier for p in s.bl_rna.properties if 'compos' in p.identifier]),s.view_settings.view_transform)
tree=bpy.data.node_groups.new('Investigacao','CompositorNodeTree')
g=tree.nodes.new('CompositorNodeGlare');g.inputs['Type'].default_value='Fog Glow'
print('Glare',[(i.name,str(getattr(i,'default_value',''))) for i in g.inputs],[o.name for o in g.outputs], [v.identifier for v in g.bl_rna.properties])
print('render',s.render.image_settings.file_format,s.render.resolution_percentage)
print('Bake opts',[v.identifier for v in bpy.ops.object.bake.get_rna_type().properties])

