"""Detecta dobras que se atravessam e identifica as faces no recorte posterior."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
from mathutils.bvhtree import BVHTree
from collections import Counter
def contact(scene,names=None):
    dep=bpy.context.evaluated_depsgraph_get()
    report={}
    for obj in model(scene):
        n=obj['part']
        if names and not n.startswith(names):continue
        mesh=obj.evaluated_get(dep).data
        pt=[v.co.copy() for v in mesh.vertices]
        mesh.calc_loop_triangles()
        ts=[list(t.vertices) for t in mesh.loop_triangles]
        v=BVHTree.FromPolygons(pt,ts,all_triangles=True)
        collisions=sorted(set((mesh.loop_triangles[i].polygon_index,mesh.loop_triangles[j].polygon_index)
                    for i,j in v.overlap(v) if i<j and not set(ts[i])&set(ts[j])))
        if collisions:report[n]=collisions
    return report
def scan(it):
    s,r=restore(evidence(it)/'Versions'/'A_escultura_uv.blend')
    info=dict(self_idle=contact(s),legs=intersections(s))
    print(info)
    detail(s,128,10,at=(0,-.057,.89),size=(830,1120),scale=2.012)
    c=s.camera;dep=bpy.context.evaluated_depsgraph_get()
    pos=Vector(c.location);M=c.matrix_world.to_3x3()
    area={}
    for x in range(1275,1354,5):
        for y in range(687,719,3):
            origin=pos+M@Vector(((x-1245)*2.012/1120,(560-y)*2.012/1120,0))
            hit,p,n,i,o,_=s.ray_cast(dep,origin,M@Vector((0,0,-1)))
            if hit:
                k=o.get('part',o.name)
                if k not in area:area[k]={}
                area[k][str((x,y))]=[i,round(n.dot(M@Vector((0,0,1))),3)]
    info['back_patch']=area
    print({k:Counter(i for i,n in val.values()) for k,val in area.items()})
    for n,k in area.items():
        print(n,'backfaces',Counter(i for i,d in k.values() if d<0))
    info['frames']={}
    for n,(N,func) in clips.items():
        for f in range(1,N+1):
            play(s,r,n,f)
            info['frames'][n+str(f)]=dict(legs=intersections(s),self_hit=contact(s,('Calçao','Deltoide','Dedo','Polegar','Bandagens')))
    r.data.pose_position='REST';bpy.context.view_layer.update()
    info['rest']=dict(legs=intersections(s),self_hit=contact(s,('Calçao','Deltoide','Dedo','Polegar','Bandagens')))
    write(evidence(it)/'A_contato.json',info)
if __name__=='__main__':scan(sys.argv[-1])

