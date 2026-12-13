"""Amostra o espaço de movimento em duas articulações com BVH dos polígonos deformados."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from provas import *
from mathutils.bvhtree import BVHTree
from itertools import product

def bvh(scene,rig,name):
    obj=next(o for o in model(scene) if o['part']==name)
    co=np.array([(*v.co,1) for v in obj.data.vertices])
    groups={g.index:g.name for g in obj.vertex_groups}
    ws={key:np.zeros((len(co),1)) for key in groups.values()}
    for v in obj.data.vertices:
        for g in v.groups:ws[groups[g.group]][v.index]=g.weight
    faces=[list(p.vertices) for p in obj.data.polygons]
    def tree():
        pts=sum((co@np.array(rig.b[k]).T)[:,:3]*w for k,w in ws.items())
        return BVHTree.FromPolygons(pts.tolist(),faces)
    return tree

if __name__=='__main__':
    scene,rig=setup('iter_02','iter_02')
    leg=bvh(scene,rig,'Perna.R')
    cloth=bvh(scene,rig,'Calçao.R')
    angles=[]
    # Identificar os graus de extensão necessários para separar o tecido e a panturrilha
    for deg in range(64,105,2):
        q1=qx(-40);q2=qx(deg-40)
        rig.pose(idle())
        rig.put('Thigh.R',q1);rig.put('Shin.R',q2);rig.put('Knee.R',q1.slerp(q2,.5))
        rig.put('Foot.R',q2)
        length=(rig.end('Shin.R')-rig.pos('Thigh.R')).length/rig.k
        angles.append([deg,round(length,3),len([(i,j) for i,j in leg().overlap(cloth()) if i//14 in range(7,14)])])
    # Levantamento de coxa, posição do tecido e posição do forro
    candidates=[]
    rig.pose(dict(idle(),kick=1,shift=(57,5,-30),twist=-8,yaw=0,lean=-6))
    hip=rig.pos('Thigh.R');k=rig.k
    for a in (109,104,100,96):
        q1=qz(-7)@qx(-a)@qy(8);q2=qz(-7)@qx(-80)
        rig.put('Thigh.R',q1);rig.put('Shin.R',q2);rig.put('Knee.R',q1.slerp(q2,.5))
        rig.put('Liner.R',q1)
        default=rig.b['Liner.R']@Matrix.Translation(rig.start('Liner.R'))@Matrix.Scale(.32,4)@Matrix.Translation(-rig.start('Liner.R'))
        for shift in range(0,65,5):
            rig.b['Liner.R']=Matrix.Translation(V((0,-.5*shift,-shift))*k)@default
            t=leg()
            for frac,y,z in product((.45,.6,.3,.15),range(25,86,10),range(-10,51,10)):
                rig.put('Shorts.R',I.slerp(q1,frac),hip+V((0,-y,z))*k)
                ct=len(t.overlap(cloth()))
                score=abs(y-31)+abs(z-9)+abs(frac-.45)*70+shift+(109-a)*1.5
                candidates.append((ct,round(score,2),a,shift,frac,y,z))
    write(BASE/'evidence'/sys.argv[-1]/'folga.json',dict(knee=angles,front=sorted(candidates)[:30]))

