"""Ajuste da costura frontal no levantamento dos joelhos da corrida."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_fit import *
from look_shape import wmap,world
from itertools import product
def sample(s,r,d):
    o=d.parts['Calçao.R'];m=o.data
    m.calc_loop_triangles()
    faces=[list(t.vertices) for t in m.loop_triangles]
    base=d.get('Calçao.R')
    fr=[]
    for n,f in [('Run',6),('Run',5),('Run',7),('Idle_Combat',1),('AA1_JabCross',13)]:
        play(s,r,n,f)
        leg=BVHTree.FromObject(d.parts['Perna.R'],bpy.context.evaluated_depsgraph_get())
        M=np.stack([np.array(r.pose.bones[g.name].matrix@r.data.bones[g.name].matrix_local.inverted())[:3,:] for g in o.vertex_groups])
        W=np.zeros((len(m.vertices),len(o.vertex_groups)))
        for v in m.vertices:
            for g in v.groups:W[v.index,g.group]=g.weight
        change=np.zeros_like(W)
        for j in [4,5]:
            for i,k in zip([16,17,18,19,0],[.26,.8,1,.72,.28]):
                z=k*(.42 if j==4 else .27)
                change[j*20+i,o.vertex_groups['Thigh.R'].index]=-z
                change[j*20+i,o.vertex_groups['Shorts.R'].index]=z
        fr.append((leg,np.einsum('vj,jkr->vkr',W,M),np.einsum('vj,jkr->vkr',change,M)))
    options=[]
    for push,arc,tuck,cross in product([0.,-4.,-8.,4.,8.,12.,-12.],[0.,3.,6.,-3.,-6.,-9.],[0.,-4.,-8.,4.,8.],[0.,.25,.5,.75,1.,-.25,-.5]):
        score=abs(push)*2+abs(arc)*3+abs(tuck)*1.6+abs(cross)*25
        if options and score>=min(a[0] for a in options):continue
        p=base.copy()
        p[1:4,18,1]+=push*np.array([.16,.51,1.])
        p[1:4,17,1]+=push*np.array([.08,.19,.5])
        p[2:4,19,1]+=.42*push
        p[4:6,17:20,1]-=arc*np.array([[.73,1.,.78],[.52,.75,.70]])
        p[4:6,0,1]-=arc*.3
        p[4,17:20,2]+=tuck
        
        pos=world(p,d.scale).reshape(-1,3)
        pos=np.c_[pos,np.ones(len(pos))]
        for leg,basis,delta in fr:
            M=basis+cross*delta
            loc=np.einsum('vij,vj->vi',M,pos)
            b=BVHTree.FromPolygons(loc.tolist(),faces,all_triangles=True)
            bad=[(i//2,j//2) for i,j in b.overlap(b) if i<j and not set(faces[i])&set(faces[j])]
            if cross==0 and tuck==0 and push in [0,8,20] and arc in [0,6,15]:print(push,arc,'self',bad[:10],'leg',len(leg.overlap(b)))
            if bad or len(leg.overlap(b)):break
        else:options.append((score,push,arc,tuck,cross))
    print('opções sem autointersecção',sorted(options)[:10])
    return sorted(options)
if __name__=='__main__':
    s,r=restore(BASE/'tigre_na_brasa_v0_backup.blend')
    d=Atelier(s);d.sculpt()
    write(evidence(sys.argv[-1])/'A_molde_3.json',sample(s,r,d))

