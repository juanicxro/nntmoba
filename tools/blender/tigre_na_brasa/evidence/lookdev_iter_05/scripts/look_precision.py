"""Compara a malha original, o descarte de pesos mínimos do exportador e o GLB real.
Os pesos de controle são aplicados em memória depois de renderizar a fonte. Nada é salvo no .blend.
"""
from pathlib import Path
import sys,re
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_C import *
from mathutils.kdtree import KDTree

def capture_hem(s):
    gpu(s,80);s.cycles.adaptive_threshold=.009
    detail(s,16,5,at=(-.025,-.238,.9),size=(904,700),scale=.486)
    scale_fog(s,20.)
    return capture(s)
def compare_glb_weights(ob,glb):
    doc,buf=binario.load(glb)
    names=[doc['nodes'][i]['name'] for i in doc['skins'][0]['joints']]
    ps=[];ws=[];js=[]
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            for tag,acc in [('POSITION',ps),('JOINTS_0',js),('WEIGHTS_0',ws)]:
                acc.append(binario.accessor(doc,buf,prim['attributes'][tag]))
    ps=np.concatenate(ps)[:,[0,2,1]]*[1,-1,1]
    weight=np.concatenate(ws);joints=np.concatenate(js)
    tree=KDTree(len(ps))
    for i,p in enumerate(ps):tree.insert(p,i)
    tree.balance()
    # Ler a constante e o teste do módulo de exportação local da mesma instalação.
    module=Path(bpy.utils.system_resource('SCRIPTS'))/'addons_core/io_scene_gltf2/blender/exp/primitive_extract.py'
    code=module.read_text(encoding='utf8')
    found=re.search(r'min_influence\s*=\s*([.0-9]+)',code)
    cutoff=float(found.group(1))
    assert 'if weight <= min_influence' in code and cutoff==.0001
    report=dict(export_module=module.name,sha256=sha(module),line=code[:found.start()].count('\n')+1,
                cutoff=cutoff,vertices=0,affected=[],max_packed_delta=0.,max_control_delta=0.,max_rest_position_error=0.)
    plan=[]
    for v in ob.data.vertices:
        _,vid,d=tree.find(v.co)
        actual={names[j]:float(w) for j,w in zip(joints[vid],weight[vid]) if w>0}
        before={ob.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>0}
        retained={k:w for k,w in before.items() if w>cutoff}
        control={k:w/sum(retained.values()) for k,w in retained.items()}
        def difference(x):return max(abs(x.get(n,0.)-actual.get(n,0.)) for n in set(x)|set(actual))
        report['max_control_delta']=max(report['max_control_delta'],difference(control))
        report['max_packed_delta']=max(report['max_packed_delta'],difference(before))
        report['max_rest_position_error']=max(report['max_rest_position_error'],d)
        report['vertices']+=1
        if len(before)!=len(retained):
            report['affected'].append(dict(vertex=v.index,raw=before,control=control,glb=actual,packed_index=vid))
            plan.append((v.index,before,control))
    return report,plan

def run(it):
    out=evidence(it)
    path=BASE/'tigre_na_brasa.blend';glb=ASSET/'tigre_na_brasa.glb'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=bpy.context.scene;r=s.objects['Tigre_Rig'];obs=model(s)
    obj=s.objects['Calçao.R']
    report=dict(blend=sha(path),glb=sha(glb),part=obj.name,compare='Run • NLA 6, glTF 5',frames={})
    report['raw_weights'],plan=compare_glb_weights(obj,glb)
    play(s,r,'Run',6);set_heat(s,r,0.)
    orig=capture_hem(s)
    proj=np.array(s.camera.matrix_world.to_3x3())[:,:2]*904/s.camera.data.ortho_scale
    labels=[(o.name,v.index) for o in obs for v in o.data.vertices]
    def record():
        data={}
        for tr in r.animation_data.nla_tracks:
            for j in range(int(tr.strips[0].frame_end)):
                play(s,r,tr.name,j+1)
                data[tr.name,j]=points(obs)
        return data
    source=record()
    for vi,raw,ctrl in plan:
        for gn in raw:obj.vertex_groups[gn].remove([vi])
        for gn,w in ctrl.items():obj.vertex_groups[gn].add([vi],w,'REPLACE')
    obj.data.update();bpy.context.view_layer.update()
    test=record()
    s,r,objects,_,report['empty'],_=clean(glb)
    def closest(a,b):
        tree=KDTree(len(b))
        for i,p in enumerate(b):tree.insert(p,i)
        tree.balance()
        d,id0,id1=max((dist,i,ix) for i,p in enumerate(a) for _,ix,dist in [tree.find(p)])
        return d,id0,id1
    for (n,f),q in source.items():
        activate(s,r,n,f)
        pts=points(objects)
        d,i,j=closest(q,pts)
        _,ii,jj=closest(pts,q)
        e=float(np.linalg.norm(pts[ii]-q[jj]))
        if e>d:d,i,j=e,jj,ii
        filtered=test[n,f]
        corrected=max(compare(filtered,pts),compare(pts,filtered))
        record0=dict(raw_max_m=d,part=labels[i][0],vertex=labels[i][1],control_max_m=corrected,
                  source_xyz=q[i].tolist(),import_xyz=pts[j].tolist(),filtered_xyz=filtered[i].tolist(),
                  filter_change_m=float(np.linalg.norm(filtered[i]-q[i])),
                  max_vertex_shift_in_control_m=float(np.linalg.norm(filtered-q,axis=1).max()))
        if n=='Run' and f==5:record0['close_projection_delta_px']=float(np.linalg.norm((q[i]-pts[j])@proj))
        report['frames'].setdefault(n,{})[f]=record0
    rows=[v for a in report['frames'].values() for v in a.values()]
    report['original_max_m']=max(v['raw_max_m'] for v in rows)
    report['using_exporter_cutoff_max_m']=max(v['control_max_m'] for v in rows)
    report['raw_above_10um']=[[n,f,v['part'],v['vertex']] for n,a in report['frames'].items() for f,v in a.items() if v['raw_max_m']>1e-5]
    report['hero_upper_px']=report['original_max_m']*1248/2.013
    report['close_upper_px']=report['original_max_m']*904/.486
    lighting(s);activate(s,r,'Run',5);heat(s,0.)
    render_glb=capture_hem(s)
    png=out/'C10_run_weights.png'
    panel(s,png,[[orig,render_glb]])
    report.update(image=png.name,sha256=sha(png),columns=['NLA original','GLB reimportado'])
    write(out/'C10_run_weights.json',report)
if __name__=='__main__':run(sys.argv[-1])
