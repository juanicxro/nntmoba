"""Blender Bridge. Aplica o molde resolvido nas poses de frente e de guarda numa cena isolada."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
BASE=Path(__file__).resolve().parent
def create(output,it):
    out=BASE/'evidence'/it
    origin=BASE/'evidence'/'lookdev_iter_02'/'Versions'/'base_lookdev_02.blend'
    data=np.load(out/'UV_input.npz')
    selected=out/'UV_estudo'/'cuts.npz'
    cfg=np.load(selected)
    q=json.loads((selected.with_suffix('.json')).read_text(encoding='utf8'))[3]
    assert q['parameters']['case']['id']=='corte4'
    projection=np.array([380,520])-(np.array([0,-.035,.895])@data['hero_axes'])[:2]*[520,-520]
    previous=bpy.context.window.scene
    if Path(output).exists():raise FileExistsError(output)
    with bpy.data.libraries.load(str(origin)) as (src,dst):dst.scenes=src.scenes
    s=dst.scenes[0]
    try:
        bpy.context.window.scene=s
        s.name='Tigre • '+it
        parts={o.get('part'):o for o in s.objects if o.get('part')}
        moved=json.loads(s['look_moved'])
        audit={}
        for side,sign in [('L',1),('R',-1)]:
            assert not q['metrics'][side]['contacts']
            key='Calçao.'+side
            obj=parts[key];m=obj.data
            old=np.array([v.co for v in m.vertices])
            assert np.max(abs(old-data['local'+side]))<1e-6
            new=cfg['3P'+side]/1000.
            w=cfg['3W'+side]
            assert w.shape==(len(old),4) and w.min()>=0 and np.allclose(w.sum(1),1)
            gnames=['Hips','Shorts.'+side,'Thigh.'+side,'Liner.'+side]
            for g in obj.vertex_groups:
                if any(gg.group==g.index and gg.weight>0 for v in m.vertices for gg in v.groups):
                    assert g.name in gnames
                    g.remove(list(range(len(old))))
            for v,p in zip(m.vertices,new):v.co=p
            for k,name in enumerate(gnames):
                if w[:,k].max()==0:continue
                g=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                for ix in np.flatnonzero(w[:,k]>0):g.add([int(ix)],float(w[ix,k]),'REPLACE')
            m.update();m.calc_loop_triangles()
            xy=projection+cfg['3chart'+side]*[.52*sign,-.52]
            x,z,width,height,ang=cfg['3graphic'+side]
            art=[projection[0]+x*.52*sign,projection[1]-z*.52,width*.52,height*.52,-ang]
            obj['uv_dual']=json.dumps(dict(chart=xy.tolist(),emblem=art))
            d=np.linalg.norm(new-old,axis=1)
            audit[key]=dict(corte='corte4',changed=int(np.sum(d>1e-7)),max_rest_mm=float(d.max()*1000),
                            mean_rest_mm=float(d.mean()*1000),vertices=len(m.vertices),tris=len(m.loop_triangles),art=art)
        s['look_moved']=json.dumps(dict(moved,dupla_projecao=audit),ensure_ascii=False)
        s['look_pattern']=hashlib.sha256(selected.read_bytes()).hexdigest()
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(output),{s},fake_user=True,compress=True)
        print('MOLDE '+json.dumps(dict(version=list(bpy.app.version),scene=s.name,source=hashlib.sha256(origin.read_bytes()).hexdigest(),
            input=s['look_pattern'],measures=audit,blend=hashlib.sha256(Path(output).read_bytes()).hexdigest()),sort_keys=True))
    finally:
        bpy.context.window.scene=previous
        bpy.data.scenes.remove(s)
    print('PRESERVADA',previous==bpy.context.scene,previous.name,len(previous.objects))

