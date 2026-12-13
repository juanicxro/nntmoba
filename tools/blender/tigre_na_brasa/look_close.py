"""Inspeciona, por oclusão e close, os triângulos de variação extrema no binário."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_C import *
from mathutils.bvhtree import BVHTree
def check(it):
    out=evidence(it);glb=ASSET/'tigre_na_brasa.glb'
    s,r,obs,socks,empty,settings=clean(glb)
    assert [o.name for o in obs]==['Cigarro','Tigre_Body']
    offset=len(obs[0].data.polygons)
    m=obs[1]
    tests=[
      ('Idle_Combat',0,[11628,10698],-6,17,(0,-.26,1.475),.576),
      ('Run',7,[15033,15035],54,7,(.142,-.227,1.346),.664),
      ('Run',15,[14172],-54,7,(-.142,-.227,1.346),.664),
      ('AA1_JabCross',12,[15039],49,17,(.153,-.2,1.361),.735)]
    r.data.pose_position='REST';bpy.context.view_layer.update()
    rest=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    restarea=[p.area for p in rest.polygons]
    r.data.pose_position='POSE'
    report=dict(glb=sha(glb),frames=[],index_origin='GLB primitive order, zero-based',scene_before_import=empty)
    for name,f,tris,angle,pitch,at,scale in tests:
        activate(s,r,name,f)
        obj=m.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=obj.data
        pts=[obj.matrix_world@v.co for v in mesh.vertices]
        inds=[tuple(p.vertices) for p in mesh.polygons]
        bvh=BVHTree.FromPolygons(pts,inds,all_triangles=True)
        ratios=np.array([p.area for p in mesh.polygons])/np.array(restarea)
        row=dict(action=name,frame=f,ratios_percentile_0_1_50_99_100=np.quantile(ratios,[0,.01,.5,.99,1]).tolist(),details={})
        for i in tris:
            k=i-offset;p=mesh.polygons[k]
            info=dict(rest_mm2=restarea[k]*1e6,posed_mm2=p.area*1e6,ratio=float(ratios[k]),center=list(p.center),
                groups=sorted({m.vertex_groups[g.group].name for idx in p.vertices for g in mesh.vertices[idx].groups if g.weight>0}),rays=[])
            for tag,y,a in [('hero',11,10),('moba',8,56),('local',angle,pitch),('reverse',-angle,10)]:
                y,a=math.radians(y),math.radians(a)
                axis=Vector((math.sin(y)*math.cos(a),-math.cos(y)*math.cos(a),math.sin(a)))
                distances=[];active=0
                for weight in [(.333333,.333333,.333334),(.80,.10,.10),(.10,.80,.10),(.10,.10,.80)]:
                    c=sum((w*pts[j] for j,w in zip(p.vertices,weight)),Vector((0.,0.,0.)))
                    loc,n,idx,dist=bvh.ray_cast(c+axis*3,-axis,3.1)
                    if idx==k:active+=1
                    distances.append(float((loc-c).length) if loc is not None else None)
                info['rays'].append(dict(view=tag,first_hits_of_four=active,depth_to_visible_skin_or_garment_m=distances))
            row['details'][i]=info
        row['camera']=dict(yaw=angle,elevation=pitch,target=at,scale=scale)
        report['frames'].append(row)
    lighting(s);heat(s,0.);scale_fog(s,19.)
    gpu(s,72);s.cycles.adaptive_threshold=.011
    imgs=[]
    for name,f,tris,angle,pitch,at,scale in tests:
        activate(s,r,name,f)
        detail(s,angle,pitch,at=at,size=(828,680),scale=scale)
        imgs.append(capture(s))
    path=out/'C7_joint_detail.png'
    panel(s,path,[imgs[:2],imgs[2:]])
    report.update(png=path.name,sha256=sha(path))
    write(out/'C7_joint_detail.json',report)
if __name__=='__main__':check(sys.argv[-1])

