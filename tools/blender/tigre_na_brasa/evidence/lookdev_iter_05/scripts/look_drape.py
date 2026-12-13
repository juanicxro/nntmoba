"""Pré-cálculo geométrico do tecido pela sequência amostrada. Usa BVH dos triângulos reais."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np,json
BASE=Path(__file__).resolve().parent
def hits(pts,tri,legs,ltri,other=None):
    shell=BVHTree.FromPolygons(pts,tri,all_triangles=True)
    leg=BVHTree.FromPolygons(legs,ltri,all_triangles=True)
    crosses={tuple(sorted((i,j))) for i,j in shell.overlap(shell) if i!=j and not set(tri[i])&set(tri[j])}
    contact=shell.overlap(leg)
    return dict(self_cross=[list(k) for k in sorted(crosses)],leg_contact=sorted(i for i,j in contact),
        self_v=sorted({int(z) for pair in crosses for r in pair for z in tri[r]}),leg_v=sorted({int(z) for r,j in contact for z in tri[r]}))
def trial(inp,sk):
    case={}
    for s in 'LR':
        collision={}
        tris=inp['tri'+s].tolist()
        leg_tri=inp['leg_tri'+s].tolist()
        cur=sk['posed'+s];orig=inp['original'+s]
        a=[]
        for i,(points,leg) in enumerate(zip(cur,inp['legs'+s])):
            ret=hits(points.tolist(),tris,leg.tolist(),leg_tri)
            if ret['self_cross'] or ret['leg_contact']:collision[str(i)]=ret
            p=points[inp['tri'+s]]
            q=orig[i][inp['tri'+s]]
            def area(x):return np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])
            b=area(q)
            a.append((area(p)*b).sum(1)/(b*b).sum(1))
        A=np.stack(a)
        case[s]=dict(contacts=collision,reversed_normals=int((A<0).sum()),worst_dot_ratio=float(A.min()),
           worst_triangle_ids=np.argsort(A.min(0))[:12].tolist())
    return case
if __name__=='__main__':
    root=BASE/'evidence'/sys.argv[-2]
    file=Path(sys.argv[-1])
    inp=dict(np.load(root/'UV_input.npz'))
    with np.load(file) as d:
        cases=json.loads(d['configs'].item());res=[]
        for ix,c in enumerate(cases):
            q=trial(inp,{'posed'+s:d[s][ix] for s in 'LR'})
            res.append(dict(parameters=c,metrics=q))
    with file.with_suffix('.json').open('x',encoding='utf8') as h:json.dump(res,h,indent=1)

