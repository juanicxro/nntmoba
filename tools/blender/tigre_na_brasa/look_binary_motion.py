"""Leitura independente dos dois GLBs, amostra a amostra. Matrizes glTF em +Y Up e skin linear."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from look_pack import binario,np,BASE,ASSET,read,write,digest

def trs(row):
    t=row.get('translation',[0.,0.,0.])
    s=np.asarray(row.get('scale',[1.,1.,1.]))
    q=np.array(row.get('rotation',[0.,0.,0.,1.]),dtype=np.float64)
    x,y,z,w=q/np.linalg.norm(q)
    M=np.eye(4,dtype=np.float64)
    M[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
                     [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
                     [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])*s[None,:]
    M[:3,3]=t
    return M

def pose(d,b,clip):
    positions={}
    samples=None
    for channel in clip['channels']:
        target=channel['target']
        sampler=clip['samplers'][channel['sampler']]
        time=binario.accessor(d,b,sampler['input']).ravel()
        values=binario.accessor(d,b,sampler['output'])
        assert sampler.get('interpolation','LINEAR')=='LINEAR' and len(time)==len(values)
        assert np.allclose(time*24,np.arange(len(time)),atol=1e-5)
        positions.setdefault(target['node'],{})[target['path']]=values
        if samples is not None:assert len(time)==samples
        samples=len(time)
    mat=np.empty((samples,len(d['nodes']),4,4),dtype=np.float64)
    def walk(j,f,parent):
        n=d['nodes'][j]
        assert 'matrix' not in n
        D={**n,**{k:v[f] for k,v in positions.get(j,{}).items()}}
        mat[f,j]=parent@trs(D)
        for child in n.get('children',[]):walk(child,f,mat[f,j])
    for f in range(samples):
        for root in d['scenes'][d['scene']]['nodes']:walk(root,f,np.eye(4))
    assert np.isfinite(mat).all()
    return mat

def area(p,t):
    e=p[t[:,1:]]-p[t[:,0],None]
    return np.linalg.norm(np.cross(e[:,0],e[:,1]),axis=1)*.5

def skin(d,b):
    items=[];offset=0;tri=[]
    for m in d['meshes']:
        for prim in m['primitives']:
            get=lambda k:binario.accessor(d,b,prim['attributes'][k])
            p,j,w=get('POSITION'),get('JOINTS_0'),get('WEIGHTS_0')
            items.append((p,j,w));tri.append(binario.accessor(d,b,prim['indices']).astype('int32').reshape(-1,3)+offset)
            offset+=len(p)
    p,j,w=map(np.concatenate,zip(*items))
    sk=d['skins'][0]
    ib=binario.accessor(d,b,sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    return np.column_stack((p,np.ones(len(p)))),j,w,np.concatenate(tri),ib
def values(path):
    d,b=binario.load(path)
    a={c['name']:pose(d,b,c) for c in d['animations']}
    idx={n['name']:i for i,n in enumerate(d['nodes'])}
    joints=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
    parent={d['nodes'][child]['name']:n['name'] for n in d['nodes'] for child in n.get('children',[])}
    return d,b,a,idx,joints,parent
def run(out):
    glb=ASSET/'tigre_na_brasa.glb';v0=BASE/'backup_v0'/glb.name
    d,b,actions,idx,joints,parent=values(glb)
    _,_,a0,i0,j0,p0=values(v0)
    assert joints==j0 and set(actions)==set(a0)
    socks=sorted(n for n in idx if n.startswith('Socket_'))
    assert len(socks)==6
    assert all(p0[n]==parent[n] for n in joints+socks)
    frames=read(out/'C_frames.json')
    vertices,J,W,T,bind=skin(d,b)
    orig=area(vertices[:,:3],T)
    result=dict(sha256=digest(glb),v0_sha256=digest(v0),joints=joints,
        parents={n:parent[n] for n in joints+socks},actions={},triangles=len(T),vertices=len(vertices))
    order=[idx[n] for n in joints]
    for clip,m in actions.items():
        info=[]
        for f,row in enumerate(m):
            pal=row[order]@bind
            q=np.einsum('ij,ijab,ib->ia',W,pal[J],vertices,optimize=True)[:,:3]
            surfaces=area(q,T)
            frac=surfaces/orig
            coord={n:row[idx[n],:3,3][[0,2,1]]*[1,-1,1] for n in socks}
            expected=frames[clip][str(f)]
            current=np.stack([row[idx[n]] for n in joints+socks])
            previous=np.stack([a0[clip][f,i0[n]] for n in joints+socks])
            record=dict(frame=f,sockets_world_blender_m={k:list(v) for k,v in coord.items()},
                max_socket_vs_import_m=max(float(np.linalg.norm(v-expected['sockets'][k])) for k,v in coord.items()),
                root_m=float(np.linalg.norm(row[idx['Root'],:3,3])),
                max_joint_socket_world_vs_v0_m=float(np.linalg.norm(current[:,:3,3]-previous[:,:3,3],axis=1).max()),
                max_world_basis_component_vs_v0=float(np.abs(current[:,:3,:3]-previous[:,:3,:3]).max()),
                min_z_m=float(q[:,1].min()),max_z_m=float(q[:,1].max()),
                height_limits_error_m=max(abs(float(q[:,1].min())-expected['min_z']),abs(float(q[:,1].max())-expected['max_z'])),
                min_area_m2=float(surfaces.min()),min_relative_area=float(frac.min()),max_relative_area=float(frac.max()),
                zero_triangles=int((surfaces<1e-11).sum()))
            info.append(record)
        fields=['max_socket_vs_import_m','max_joint_socket_world_vs_v0_m','max_world_basis_component_vs_v0','height_limits_error_m','root_m','zero_triangles','max_relative_area']
        res={k:max(x[k] for x in info) for k in fields}
        res.update({k:min(x[k] for x in info) for k in ['min_area_m2','min_relative_area']})
        result['actions'][clip]=dict(extrema=res,samples=info)
    return result
if __name__=='__main__':
    out=BASE/'evidence'/sys.argv[-1]
    write(out/'C_binary_motion.json',run(out))

