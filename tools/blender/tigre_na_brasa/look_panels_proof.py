"""Compara dois GLBs isolados. Mede diretamente as ilhas metálicas do canal B de cada importação."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_C import *
from look_emblem import descriptor
from look_bake import getarr

def surface(m,blue,layout):
    x,y,w,h=layout['front']
    iy,ix=np.where(blue[y:y+h,x:x+w]>.5)
    uv=np.column_stack([ix+x+.5,iy+y+.5])
    m.calc_loop_triangles()
    st=getarr(m.uv_layers.active.data,'uv',2)*[N,-N]+[0,N]
    loops=np.array([t.loops[:] for t in m.loop_triangles],int)
    allcoords=st[loops]
    valid=np.flatnonzero(((allcoords>=[x-.01,y-.01])&(allcoords<=[x+w+.01,y+h+.01])).all(axis=(1,2)))
    hits=np.zeros(len(uv),dtype=int)
    corner=np.zeros((len(uv),3),dtype=int)
    bary=np.zeros_like(corner,dtype=float)
    for ti in valid:
        coeff=allcoords[ti];local=(uv-coeff[0])@np.linalg.inv(coeff[1:]-coeff[0])
        wr=np.column_stack([1.-local.sum(1),local])
        sel=wr.min(1)>-1.e-7
        hits[sel]+=1
        corner[sel]=m.loop_triangles[int(ti)].vertices[:]
        bary[sel]=wr[sel]
    stats=dict(uv_triangles=len(valid),gold_samples=len(uv),unmapped=int((hits==0).sum()),multiple=int((hits>1).sum()))
    return uv,corner,bary,stats

def measure(glb,atlas):
    s,r,objects,socks,empty,settings=clean(glb)
    m=next(o for o in objects if o.name=='Tigre_Body')
    image=bpy.data.images['T_Tigre_MaskRoughnessMetallic']
    f=np.empty(len(image.pixels),dtype='f4')
    image.pixels.foreach_get(f)
    blue=f.reshape(N,N,4)[::-1,:,2]
    rec=dict(glb=sha(glb),packed_mrm=hashlib.sha256(image.packed_file.data).hexdigest(),
             empty=empty,atlas=sha(atlas),uv=m.data.uv_layers.active.name,legs={},views={})
    cells=loadmeta(atlas)['maps']
    ink={}
    for part in ['Calçao.L','Calçao.R']:
        a,c,w,stats=surface(m.data,blue,cells[part])
        ink[part]=a,c,w
        rec['legs'][part]=stats
    lighting(s);heat(s,.49);s.cycles.samples=64
    activate(s,r,'Idle_Combat',0)
    scale_fog(s,25.)
    shots=[]
    for tag,pose,yaw,pitch,at in [('C8_rest_front','REST',0,0,(0,0,.891)),('C1_idle_hero','POSE',YAW,PITCH,(0,-.035,.803))]:
        r.data.pose_position=pose;bpy.context.view_layer.update()
        detail(s,yaw,pitch,at=at,size=(916,624),scale=.746)
        axes=np.array(s.camera.matrix_world.to_3x3())[:,:2]
        pos=points([m])
        for label,(a,c,w) in ink.items():
            xyz=(pos[c]*w[:,:,None]).sum(1)
            rec['legs'][label][tag]=descriptor(a,xyz@axes)
        rec['views'][tag]=dict(yaw=yaw,pitch=pitch,pose=pose,at=at,
            projection_axes=axes.tolist(),scale=s.camera.data.ortho_scale,
            aspect_difference=abs(np.diff([v[tag]['width_by_height'] for v in rec['legs'].values()])[0]))
        shots.append(capture(s))
    return rec,shots,s

def run(it):
    out=evidence(it)
    d4=evidence('lookdev_iter_04')
    a,x,_=measure(d4/'Versions'/'tigre_na_brasa.glb',evidence('lookdev_iter_02')/'A_atlas.json')
    b,y,s=measure(ASSET/'tigre_na_brasa.glb',out/'A_atlas.json')
    dest=out/'C9_emblemas_glb.png'
    panel(s,dest,[[x[0],y[0]],[x[1],y[1]]])
    write(out/'C9_emblemas_glb.json',dict(file=dest.name,sha256=sha(dest),columns=['04','05'],
        rows=['C8_rest_front','C1_idle_hero'],before=a,after=b))
if __name__=='__main__':run(sys.argv[-1])
