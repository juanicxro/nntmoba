"""Mede cada texel metálico da estampa no UV, na roupa e nas vistas de C1 e C8."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
from look_bake import getarr

def sample(t,ob,mask,cell):
    x,y,w,h=cell['front']
    vs,us=np.where(mask[y:y+h,x:x+w]>.5)
    uv=np.column_stack([us+x+.5,vs+y+.5])
    m=ob.data;m.calc_loop_triangles()
    vals=getarr(m.uv_layers.active.data,'uv',2)*[N,-N]+[0,N]
    corner=np.zeros((len(uv),3),'i4')
    weights=np.zeros((len(uv),3))
    cover=np.zeros(len(uv))
    for face in m.loop_triangles:
        if str(face.polygon_index) not in cell['uv_faces']:continue
        st=vals[list(face.loops)]
        a=(uv-st[0])@np.linalg.inv(st[1:]-st[0])
        abc=np.column_stack([1.-a.sum(axis=1),a])
        valid=abc.min(axis=1)>-1e-7
        corner[valid]=list(face.vertices);weights[valid]=abc[valid]
        cover[valid]+=1
    return uv[cover>0],corner[cover>0],weights[cover>0],dict(gold_samples=len(uv),unmapped=int((cover==0).sum()),multiple=int((cover>1).sum()))
def descriptor(uv,pos):
    centered=lambda pts:pts-pts.mean(0)
    X=centered(uv);Y=centered(pos)
    fit=np.linalg.lstsq(X,Y,rcond=None)[0]
    singular=np.linalg.svd(fit,compute_uv=False)
    span=np.ptp(pos,axis=0)
    return dict(span_m=span.tolist(),affine_scale_ratio=float(singular[0]/singular[-1]),width_by_height=float(span[0]/span[1]),
        rms_residual_m=float(np.sqrt(np.mean(np.sum((Y-X@fit)**2,axis=1)))))
def execute(it):
    out=evidence(it)
    checker='--checker' in sys.argv
    atlas=loadmeta((out if it=='lookdev_iter_05' else evidence('lookdev_iter_02'))/'A_atlas.json')['maps']
    if checker:
        p=out/'Versions'/'A_escultura_uv.blend'
        s,r=restore(p)
        texture=out/'A_malha_quadriculada.npz'
        mask=np.load(texture)['limpo'][:,:,0]>168
        result=dict(file=sha(p),checker=sha(texture),legs={})
    else:
        p=BASE/'tigre_na_brasa.blend'
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
        s=bpy.context.scene;r=s.objects['Tigre_Rig']
        img=bpy.data.images['T_Tigre_Metallic.png']
        buf=np.empty(len(img.pixels),np.float32);img.pixels.foreach_get(buf)
        mask=buf.reshape(N,N,4)[::-1,:,0]
        result=dict(file=sha(p),metallic=hashlib.sha256(img.packed_file.data).hexdigest(),legs={})
    for ob in model(s):
        n=ob['part']
        if not n.startswith('Calçao'):continue
        uv,ids,w,info=sample(s,ob,mask,atlas[n])
        info['uv_span_px']=np.ptp(uv,axis=0).tolist()
        result['legs'][n]=info
        for tag,rest,yaw,elevation in [('C8_rest_front',True,0,0),('rest_hero',True,11,10),('idle_front',False,0,0),('C1_idle_hero',False,11,10)]:
            r.data.pose_position='REST' if rest else 'POSE'
            play(s,r,'Idle_Combat',1)
            cam=camera(s,'Audit',at=(0,0,.95),yaw=yaw,pitch=elevation,ortho=2.04,dim=(900,1080))
            xyz=(points([ob])[ids]*w[:,:,None]).sum(axis=1)
            plane=xyz@np.array(cam.matrix_world.to_3x3())[:,:2]
            info[tag]=dict(view=descriptor(uv,plane),surface3D=descriptor(uv,xyz))
    write(out/('A_projecoes.json' if checker else 'C8_emblemas.json'),result)
if __name__=='__main__':execute(sys.argv[sys.argv.index('--')+1])

