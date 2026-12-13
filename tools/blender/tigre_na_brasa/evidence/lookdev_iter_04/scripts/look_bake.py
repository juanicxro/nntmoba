"""High-to-low em espaço UV. Base MikkTSpace da malha leve e oclusão real do Cycles.

Atributos de canto guardam o referencial da superfície de jogo. O subdivisor
Simple interpola esse referencial sem unir costuras. A superfície Catmull-Clark
com os mesmos índices recebe deslocamento em metros. Normais geométricas da
cópia densa são projetadas na base de cada canto e assadas por EMIT. Essa
correspondência pela UV evita projetar o avesso da gola ou o forro dos shorts.
"""
from pathlib import Path
import sys,gc
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
from time import perf_counter
def getarr(attr,key,k=3,dtype=np.float32):
    v=np.empty(len(attr)*k,dtype)
    attr.foreach_get(key,v)
    return v.reshape(-1,k) if k>1 else v
def putattr(me,name,arr,domain='CORNER'):
    key='vector' if arr.ndim>1 else 'value'
    typ='FLOAT_VECTOR' if arr.ndim>1 else 'FLOAT'
    o=me.attributes.new(name,typ,domain)
    o.data.foreach_set(key,np.ascontiguousarray(arr,dtype=np.float32).ravel())
def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def dot(a,b):
    return np.einsum('ij,ij->i',a,b)
def setuv(me,uv):
    layer=me.uv_layers.new(name='UV_Tigre')
    layer.data.foreach_set('uv',np.ascontiguousarray(uv,dtype=np.float32).ravel())
    me.update()
def control(s,obs):
    P=[];faces=[];sharp=set();UV=[];Ns=[];strength=[]
    for obj in obs:
        me=obj.data;offset=len(P)
        P.extend([tuple(v.co) for v in me.vertices])
        faces.extend([[offset+i for i in p.vertices] for p in me.polygons])
        uv=getarr(me.uv_layers.active.data,'uv',2)
        UV.append(uv)
        Ns.append(getarr(me.corner_normals,'vector'))
        sharp.update(tuple(sorted([offset+i for i in e.vertices])) for e in me.edges if e.use_edge_sharp)
        part=obj['part']
        a=.78
        if part.startswith(('Laco','Vies','Trilho','Cigarro','Fita','Dedo','Boca','Cilio','Palpebra')):a=.43
        if part.startswith(('Olho','Narina','Iris','Cursor','Nariz','Argola','Asa','Sorriso','Caixa','Cavanhaque')):a=.47
        if part.startswith(('Calçao','Solado')):a=.63
        strength.extend([a]*len(me.vertices))
    me=bpy.data.meshes.new('Molde • quads')
    me.from_pydata(P,[],faces);me.update()
    for e in me.edges:
        if tuple(sorted(e.vertices)) in sharp:e.use_edge_sharp=True
    for p in me.polygons:p.use_smooth=len(p.vertices)<=4
    uv=np.concatenate(UV)
    setuv(me,uv)
    me.calc_loop_triangles()
    ind=np.array([t.loops for t in me.loop_triangles]).ravel()
    vn=unit(np.concatenate(Ns))
    tri=bpy.data.meshes.new('MikkTSpace • malha de jogo')
    tri.from_pydata(P,[],[list(t.vertices) for t in me.loop_triangles])
    for p in tri.polygons:p.use_smooth=True
    tri.update();setuv(tri,uv[ind])
    tri.normals_split_custom_set(vn[ind].tolist())
    tri.calc_tangents(uvmap='UV_Tigre')
    t=getarr(tri.loops,'tangent')
    sg=getarr(tri.loops,'bitangent_sign',1)
    raw=np.zeros_like(vn);raw_b=np.zeros_like(vn)
    np.add.at(raw,ind,t);np.add.at(raw_b,ind,np.cross(vn[ind],t)*sg[:,None])
    putattr(me,'LowN',vn);putattr(me,'LowT',unit(raw));putattr(me,'LowB',unit(raw_b))
    putattr(me,'Blend',np.array(strength),'POINT')
    bpy.data.meshes.remove(tri)
    ob=bpy.data.objects.new('Tigre • controle',me);s.collection.objects.link(ob)
    return ob
def subdiv(ob,mode,level):
    mod=ob.modifiers.new('Malha de escultura','SUBSURF')
    mod.subdivision_type=mode;mod.levels=mod.render_levels=level;mod.quality=3
    mod.use_limit_surface=False;mod.uv_smooth='NONE';mod.boundary_smooth='PRESERVE_CORNERS'
    mod.show_only_control_edges=False
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    evaluated=ob.evaluated_get(deps)
    val=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=deps)
    ob.modifiers.remove(mod)
    return val
def sample(a,uv):
    xx=uv[:,0]*N-.5;yy=(1.-uv[:,1])*N-.5
    x=np.clip(xx.astype(int),0,N-2);y=np.clip(yy.astype(int),0,N-2)
    u=xx-x;v=yy-y
    return ((1-v)*((1-u)*a[y,x]+u*a[y,x+1])+v*((1-u)*a[y+1,x]+u*a[y+1,x+1])).astype(np.float32)
def count_stats(x):
    return [float(a) for a in np.quantile(x,[0,.01,.10,.50,.9,.99,1])]
def shape(s,ctrl,field,stats):
    # Mesmo número de níveis nas duas cópias. O teste de índices falha se a correspondência for quebrada.
    smooth=subdiv(ctrl,'CATMULL_CLARK',3)
    co=getarr(smooth.vertices,'co')
    idx=getarr(smooth.loops,'vertex_index',1,np.int32)
    bpy.data.meshes.remove(smooth)
    high=subdiv(ctrl,'SIMPLE',3)
    loops=getarr(high.loops,'vertex_index',1,np.int32)
    assert np.array_equal(idx,loops)
    a=getarr(high.attributes['Blend'].data,'value',1)[:,None]
    base=getarr(high.vertices,'co');offset=co-base
    stats['smooth_shift_m']=count_stats(np.linalg.norm(offset,axis=1))
    assert stats['smooth_shift_m'][-1]<.1
    # Limite a retração em contornos muito angulares.
    delta=offset*a
    co=base+delta*np.minimum(1.,.0058/np.maximum(1e-8,np.linalg.norm(delta,axis=1,keepdims=True)))
    high.vertices.foreach_set('co',co.ravel());high.update()
    UV=getarr(high.uv_layers.active.data,'uv',2)
    displacement=sample(field,UV)*.001
    count=np.bincount(loops,minlength=len(co))
    d=(np.bincount(loops,displacement,minlength=len(co))/np.maximum(1,count)).astype(np.float32)
    stats['displacement_m']=count_stats(d)
    n=getarr(high.vertices,'normal')
    co+=n*d[:,None]
    high.vertices.foreach_set('co',co.ravel());high.update()
    stats.update(vertices=len(co),faces=len(high.polygons),corners=len(loops),triangles=len(high.loop_triangles))
    print('Escultura densa',stats,flush=True)
    # Curvatura assinada pela projeção da laplaciana sobre a normal geométrica.
    edges=getarr(high.edges,'vertices',2,np.int32)
    n=getarr(high.vertices,'normal')
    i,j=edges.T;ab=unit(co[i]-co[j])
    both=np.bincount(i,dot(ab,n[i]),minlength=len(n))-np.bincount(j,dot(ab,n[j]),minlength=len(n))
    degree=np.bincount(i,minlength=len(n))+np.bincount(j,minlength=len(n))
    curve=(.5+.5*np.tanh(14.*both/np.maximum(1,degree))).astype(np.float32)
    putattr(high,'Curvatura',curve,'POINT')
    stats['signed_curvature']=count_stats(curve)
    del edges,ab,offset,a,UV,displacement,co,base,delta,degree,both,n,i,j
    gc.collect()
    # Gerar o vetor unitário da superfície densa nas bases de canto do low.
    high_norm=getarr(high.corner_normals,'vector')
    low=unit(getarr(high.attributes['LowN'].data,'vector'))
    raw=getarr(high.attributes['LowT'].data,'vector')
    tangent=unit(raw-low*dot(low,raw)[:,None])
    bitangent=np.cross(low,tangent)
    handed=np.sign(dot(bitangent,getarr(high.attributes['LowB'].data,'vector')))
    bitangent*=handed[:,None]
    ts=np.stack([dot(tangent,high_norm),dot(bitangent,high_norm),dot(low,high_norm)],axis=1)
    stats['normal_alignment']=count_stats(ts[:,2])
    stats['extreme_corners']=int((ts[:,2]<.45).sum())
    # Atenuação contínua para não imprimir descontinuidades das ilhas pequenas.
    ts[:,2]=np.maximum(ts[:,2],.47)
    ts[:,:2]*=.80
    ts=unit(ts)
    putattr(high,'NormalTS',.5+.5*ts)
    for name in ['LowN','LowT','LowB','Blend']:
        high.attributes.remove(high.attributes[name])
    high.name='Tigre • escultura de alta resolução';high.update()
    ob=bpy.data.objects.new('Tigre_Bake_High',high);s.collection.objects.link(ob)
    return ob
def bake(scene,ob,mode,out):
    me=ob.data
    mat=bpy.data.materials.new(mode);mat.use_nodes=True
    me.materials.clear();me.materials.append(mat)
    tree=mat.node_tree;tree.nodes.clear()
    spawn=tree.nodes.new;link=tree.links.new
    end=spawn('ShaderNodeOutputMaterial');end.location=(650,0)
    emit=spawn('ShaderNodeEmission');emit.location=(390,0);link(emit.outputs[0],end.inputs[0])
    attr=spawn('ShaderNodeAttribute');attr.location=(-230,-185)
    if mode=='Normal':
        attr.attribute_name='NormalTS'
        link(attr.outputs['Vector'],emit.inputs['Color'])
        scene.cycles.samples=1
    else:
        attr.attribute_name='Curvatura'
        comb=spawn('ShaderNodeCombineColor');comb.location=(100,30)
        occ=spawn('ShaderNodeAmbientOcclusion');occ.location=(-250,335)
        occ.samples=16;occ.only_local=True;occ.inputs['Distance'].default_value=.105
        geom=spawn('ShaderNodeNewGeometry');geom.location=(-530,120)
        link(occ.outputs['AO'],comb.inputs['Red'])
        link(geom.outputs['Pointiness'],comb.inputs['Green'])
        link(attr.outputs['Factor'],comb.inputs['Blue'])
        link(comb.outputs[0],emit.inputs[0])
        scene.cycles.samples=4
    target=bpy.data.images.new('Bake_'+mode,width=N,height=N,alpha=True,float_buffer=True)
    target.colorspace_settings.name='Non-Color'
    img=spawn('ShaderNodeTexImage');img.image=target;img.location=(100,-380)
    tree.nodes.active=img;img.select=True
    select([ob],ob)
    scene.render.bake.target='IMAGE_TEXTURES'
    print('Bake em Cycles',mode,flush=True)
    bpy.ops.object.bake(type='EMIT',target='IMAGE_TEXTURES',use_clear=True,use_selected_to_active=False,
                          margin=4,margin_type='EXTEND',save_mode='INTERNAL')
    a=np.empty(N*N*4,np.float32)
    target.pixels.foreach_get(a);a=a.reshape(N,N,4)[::-1].copy()
    valid=a[:,:,3]>.1
    values=[count_stats(q[valid]) for q in a.transpose(2,0,1)[:3]]
    report=dict(valid_pixels=int(valid.sum()),quantiles=values,samples=scene.cycles.samples)
    if mode=='Occlusion':report.update(ao_rays=occ.samples,ao_distance=occ.inputs['Distance'].default_value)
    print(mode,report,flush=True)
    dst=out/f'B_bake_{mode}.npy'
    with open(dst,'xb') as f:np.save(f,a.astype(np.float16))
    report['sha256']=sha(dst)
    me.materials.clear();bpy.data.materials.remove(mat);bpy.data.images.remove(target)
    return report
def main(it,src):
    out=evidence(it);path=evidence(src)/'Versions'/'A_escultura_uv.blend'
    s,r=restore(path)
    r.data.pose_position='REST';bpy.context.view_layer.update()
    gpu(s,4)
    for o in s.objects:o.hide_render=True
    obs=model(s)
    ctrl=control(s,obs);ctrl.hide_render=True
    field=np.load(out/'B_relief.npy')
    stats=dict(source=sha(path),version=bpy.app.version,device=s.cycles.device,engine=s.render.engine,subdivision=3,
               low_triangles=len(ctrl.data.loop_triangles),relief=sha(out/'B_relief.npy'))
    high=shape(s,ctrl,field,stats)
    gc.collect()
    select([high],high)
    version=out/'Versions'/'B_highpoly.blend'
    if version.exists():raise FileExistsError(version)
    bpy.data.libraries.write(str(version),{high},fake_user=True,compress=True)
    stats['high_sha256']=sha(version)
    for mode in ['Normal','Occlusion']:
        stats[mode]=bake(s,high,mode,out)
    write(out/'B_bake.json',stats)
if __name__=='__main__':main(*sys.argv[-2:])

