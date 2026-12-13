"""Matrizes e vértices do traje real, para resolver a parametrização nas duas poses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
def measure(it):
    out=evidence(it)
    src=evidence('lookdev_iter_04')/'Versions'/'tigre_na_brasa.blend'
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    s=bpy.context.scene
    r=s.objects['Tigre_Rig']
    cols=['L','R']
    clips=[('REST',1)]+[(n,f) for n,count in [('Idle_Combat',25),('Run',17),('AA1_JabCross',20)] for f in range(1,count+1)]
    data=dict(names=np.array([n for n,f in clips]),frames=np.array([f for n,f in clips]),
            source=np.array(sha(src)),hero_axes=np.array(s.objects['Cam_Hero'].matrix_world.to_3x3()))
    for side in cols:
        o=s.objects['Calçao.'+side]
        names=['Hips','Shorts.'+side,'Thigh.'+side,'Liner.'+side]
        idx=[o.vertex_groups[n].index if n in o.vertex_groups else -1 for n in names]
        w=np.zeros((len(o.data.vertices),4))
        for v in o.data.vertices:
            for g in v.groups:
                if g.weight>0:w[v.index,idx.index(g.group)]=g.weight
        data['w'+side]=w
        data['local'+side]=np.array([v.co for v in o.data.vertices])
        data['tri'+side]=np.array([list(t.vertices) for t in o.data.loop_triangles],dtype=np.int32)
        leg=s.objects['Perna.'+side]
        data['leg_tri'+side]=np.array([list(t.vertices) for t in leg.data.loop_triangles],dtype=np.int32)
        transforms=[];garment=[];legs=[]
        for n,f in clips:
            r.data.pose_position='REST' if n=='REST' else 'POSE'
            play(s,r,n if n!='REST' else 'Idle_Combat',f)
            transforms.append([np.array(r.pose.bones[b].matrix@r.data.bones[b].matrix_local.inverted()) for b in names])
            garment.append(points([o]));legs.append(points([leg]))
        data['transforms'+side]=np.array(transforms)
        data['original'+side]=np.array(garment)
        data['legs'+side]=np.array(legs)
    with open(out/'UV_input.npz','xb') as f:np.savez_compressed(f,**data)
if __name__=='__main__':measure(sys.argv[-1])

