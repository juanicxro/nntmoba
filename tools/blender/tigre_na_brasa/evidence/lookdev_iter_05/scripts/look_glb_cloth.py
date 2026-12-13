"""Localiza os painéis no GLB reimportado pela correspondência UV com a fonte.
Testa os triângulos, inclusive nos instantes entre as chaves nativas, sem soldar a malha.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_C import *
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from look_bake import getarr

def centroid_map(mesh):
    mesh.calc_loop_triangles()
    xy=getarr(mesh.uv_layers.active.data,'uv',2).astype(float)*2048.
    uv=xy[np.array([t.loops[:] for t in mesh.loop_triangles],int)]
    at=uv.mean(1)
    return uv,np.column_stack([at,np.zeros(len(at))])
def parts():
    path=BASE/'tigre_na_brasa.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=bpy.context.scene
    info={}
    for o in model(s):
        if not o['part'].startswith(('Calçao.','Perna.')):continue
        uv,at=centroid_map(o.data)
        faces=np.array([t.vertices[:] for t in o.data.loop_triangles],int)
        info[o.name]=uv,at,faces
    return info
def run(it):
    out=evidence(it)
    source=parts()
    glb=ASSET/'tigre_na_brasa.glb'
    s,r,objects,_,empty,_=clean(glb)
    o=next(q for q in objects if q.name=='Tigre_Body')
    uv,at=centroid_map(o.data)
    tree=KDTree(len(at))
    for i,xyz in enumerate(at):tree.insert(xyz,i)
    tree.balance()
    audit=dict(empty=empty,sha256=sha(glb),source=sha(BASE/'tigre_na_brasa.blend'),parts={},samples=[],hits=[],step=.25)
    found=set();layout={}
    for key,(original,centroids,src) in source.items():
        tris=[];error=[];shared={}
        for face,coords,center in zip(src,original,centroids):
            _,idx,dist=tree.find(center)
            match=np.linalg.norm(coords[:,None]-uv[idx][None,:],axis=2)
            ix=match.argmin(axis=1)
            assert len(set(ix))==3 and idx not in found
            found.add(idx)
            error.append(float(match.min(axis=1).max()))
            ids=[o.data.loop_triangles[idx].vertices[int(j)] for j in ix]
            tris.append(tuple(ids))
            for a,b in zip(face,ids):shared.setdefault(a,set()).add(b)
        assert max(error)<.001
        pairs=np.array([(min(group),i) for group in shared.values() for i in group if i!=min(group)],int).reshape(-1,2)
        audit['parts'][key]=dict(triangles=len(tris),max_uv_error_px=max(error),seam_pairs=len(pairs))
        layout[key]=tris,[set(row) for row in src],pairs
    def evaluate(action,frame):
        x=points([o])
        coords=x.tolist()
        trees={};delta=0.
        rec=dict(clip=action,frame=frame,contact={},self_cross={})
        for name,(t,orig,pairs) in layout.items():
            if len(pairs):
                delta=max(delta,float(np.linalg.norm(x[pairs[:,0]]-x[pairs[:,1]],axis=1).max()))
            tree=BVHTree.FromPolygons(coords,t,all_triangles=True)
            trees[name]=tree
            if name.startswith('Calçao'):
                rec['self_cross'][name]=sorted([[i,j] for i,j in tree.overlap(tree) if i<j and not(orig[i]&orig[j])])
        rec['coincident_vertices_max_gap_m']=delta
        for side in 'LR':
            rec['contact'][side]=sorted([list(a) for a in trees['Calçao.'+side].overlap(trees['Perna.'+side])])
        if any(rec['contact'].values()) or any(rec['self_cross'].values()):audit['hits'].append([action,frame])
        audit['samples'].append(rec)
    r.data.pose_position='REST';bpy.context.view_layer.update()
    evaluate('REST',0.)
    r.data.pose_position='POSE'
    for ac in sorted(bpy.data.actions,key=lambda a:a.name):
        activate(s,r,ac.name,0)
        lo,hi=map(int,ac.frame_range)
        for k in range(4*lo,4*hi+1):
            s.frame_set(k//4,subframe=(k%4)/4)
            bpy.context.view_layer.update()
            evaluate(ac.name,k/4)
    audit['max_gap_m']=max(q['coincident_vertices_max_gap_m'] for q in audit['samples'])
    write(out/'C_contato_glb.json',audit)
if __name__=='__main__':run(sys.argv[-1])
