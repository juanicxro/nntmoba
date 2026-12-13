"""Conserva os accessors do Blender. Empacota três mapas lineares sem perdas e assa a rampa em sRGB."""
from pathlib import Path
from io import BytesIO
import json,sys,hashlib
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
import binario

BASE=Path(__file__).resolve().parent
ASSET=BASE.parents[2]/'assets/characters/tigre_na_brasa'
TAGS=['Albedo','Normal','EmissiveMask','Roughness','Metallic']
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,allow_nan=False,indent=2,sort_keys=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sha(data):return hashlib.sha256(data).hexdigest()
def png(data):
    f=BytesIO()
    Image.fromarray(data).save(f,format='PNG',compress_level=9)
    return f.getvalue()
def thermal(ramp,mask):
    pos=np.array([p for p,v in ramp])
    palette=np.array([v[:3] for p,v in ramp])
    linear=np.stack([np.interp(np.arange(256)/255,pos,c) for c in palette.T],axis=1)
    rgb=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
    return np.uint8(np.rint(rgb*255))[mask]

def isolate_skin(d):
    # Somente os dois nós skinned saem de baixo do nó identidade. O esqueleto e os sockets permanecem juntos.
    roots=d['scenes'][d['scene']]['nodes']
    animated={c['target']['node'] for a in d['animations'] for c in a['channels']}
    ident={'translation':[0,0,0],'rotation':[0,0,0,1],'scale':[1,1,1]}
    def check(n):
        assert 'matrix' not in n and all(n.get(k,x)==x for k,x in ident.items())
    for i,o in enumerate(d['nodes']):
        if 'skin' not in o or i in roots:continue
        j=next(j for j,n in enumerate(d['nodes']) if i in n.get('children',[]))
        parent=d['nodes'][j]
        assert j in roots and j not in animated and i not in animated
        check(o);check(parent)
        parent['children'].remove(i);roots.append(i)
def package(it):
    out=BASE/'evidence'/it
    ver=out/'Versions'
    glb=ver/'tigre_na_brasa.glb'
    raw=ver/'Blender_PBR.glb'
    d,b=binario.load(raw)
    export=read(out/'C_export.json')
    assert digest(raw)==export['raw_sha256']
    sh=export['shader']
    paths={k:out/('T_Tigre_'+k+'.png') for k in TAGS}
    maps={}
    for k,p in paths.items():
        assert digest(p)==sh['textures'][p.name]['packed']
        with Image.open(p) as img:
            assert img.size==(2048,2048)
            maps[k]=np.array(img)
    packed=np.stack([maps[n] for n in TAGS[2:]],axis=2)
    emissive=thermal(sh['ramp'],maps['EmissiveMask'])
    assert np.all(emissive[maps['EmissiveMask']==0]==0)
    assert np.all(emissive[maps['EmissiveMask']==255]==[255,244,184])
    assert len(d['images'])==2
    for img in d['images']:
        assert binario.image_bytes(d,b,img)==(out/(img['name']+'.png')).read_bytes()
    for name,arr in [('T_Tigre_MaskRoughnessMetallic',packed),('T_Tigre_Emissive',emissive)]:
        data=png(arr)
        b+=bytes(-len(b)%4)
        d['bufferViews'].append(dict(buffer=0,byteOffset=len(b),byteLength=len(data)))
        d['images'].append(dict(name=name,mimeType='image/png',bufferView=len(d['bufferViews'])-1))
        b+=data
    d['buffers'][0]['byteLength']=len(b)
    d['samplers']=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)]
    d['textures']=[dict(name=m['name'],sampler=0,source=i) for i,m in enumerate(d['images'])]
    def ind(tag):return dict(index=next(i for i,m in enumerate(d['images']) if m['name']=='T_Tigre_'+tag))
    ext='KHR_materials_emissive_strength'
    d['extensionsUsed']=[ext]
    for m in d['materials']:
        m['doubleSided']=True
        m['pbrMetallicRoughness']=dict(baseColorTexture=ind('Albedo'),
            metallicRoughnessTexture=ind('MaskRoughnessMetallic'),roughnessFactor=1.,metallicFactor=1.)
        m['normalTexture']=dict(**ind('Normal'),scale=1.)
        if m['name']=='Tigre_Lombra':
            # O único escalar em tempo de execução é emissiveStrength. O vermelho de MR preserva a máscara original.
            m['emissiveFactor']=[1.,1.,1.]
            m['emissiveTexture']=ind('Emissive')
            m['extensions']={ext:dict(emissiveStrength=sh['levels']['0.0'])}
            m['extras']=dict(LombraThreshold=.5,ColdStrength=sh['levels']['0.0'],
                  HotStrength=round(sh['levels']['1.0'],4),EmissiveMaskTexture=ind('MaskRoughnessMetallic')['index'],
                  EmissiveMaskChannel='r',ThermalRampLinear=sh['ramp'])
    isolate_skin(d)
    d['asset']['extras']=dict(name='Tigre na Brasa',fps=export['fps'],lookdev=it,
        MaskRoughnessMetallic={'R':'EmissiveMask','G':'Roughness','B':'Metallic'})
    binario.save(glb,d,b)
    report=audit(glb,out,out)
    report.update(source=digest(raw),blend=export['blend_sha256'])
    write(out/'C_glb.json',report)
    print(glb,report['sha256'],report['bytes'],report['triangles'],report['normal_tangent'])
def audit(glb,maps,ev):
    d,b=binario.load(glb)
    info=binario.inspect(glb)
    images={im['name']:binario.image_bytes(d,b,im) for im in d['images']}
    assert len(images)==4
    textures={k:np.array(Image.open(BytesIO(img))) for k,img in images.items()}
    mrm=textures['T_Tigre_MaskRoughnessMetallic']
    source={k:maps/('T_Tigre_'+k+'.png') for k in TAGS}
    tests={}
    for i,tag in enumerate(TAGS):
        p=source[tag]
        orig=np.array(Image.open(p))
        embedded=textures['T_Tigre_'+tag] if i<2 else mrm[:,:,i-2]
        tests[tag]=dict(disk_sha256=digest(p),embedded_pixels=sha(embedded.tobytes()),pixel_errors=int(np.count_nonzero(orig!=embedded)),
                size=list(embedded.shape),image='T_Tigre_'+tag if i<2 else 'T_Tigre_MaskRoughnessMetallic',channel='RGB' if i<2 else 'RGB'[i-2])
    ref=thermal(read(ev/'C_export.json')['shader']['ramp'],mrm[:,:,0])
    errors=int(np.count_nonzero(np.any(textures['T_Tigre_Emissive']!=ref,axis=2)))
    assert not errors and all(not a['pixel_errors'] for a in tests.values())
    assert len(d['buffers'])==1 and all('uri' not in x for x in d['buffers']+d['images'])
    pos=[];ns=[];ts=[];uv=[];triangle_area=[];indexcount=0
    for m in d['meshes']:
        for p in m['primitives']:
            data={k:binario.accessor(d,b,idx) for k,idx in p['attributes'].items()}
            assert all(np.all(np.isfinite(a)) for a in data.values())
            pts=data['POSITION']
            faces=binario.accessor(d,b,p['indices']).reshape(-1,3)
            indexcount+=faces.size
            edges=pts[faces[:,1:]]-pts[faces[:,0],None,:]
            triangle_area.extend(.5*np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1))
            pos.append(pts);ns.append(data['NORMAL']);ts.append(data['TANGENT']);uv.append(data['TEXCOORD_0'])
    pos,n,t,uv=map(np.concatenate,[pos,ns,ts,uv])
    basis=dict(max_normal_len_error=float(np.abs(np.linalg.norm(n,axis=1)-1).max()),
         max_tangent_len_error=float(np.abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),
         max_nt_dot=float(np.abs((n*t[:,:3]).sum(1)).max()),tangent_w=np.unique(t[:,3]).tolist(),
         min_area_m2=float(min(triangle_area)),degenerate_triangles=int(np.sum(np.array(triangle_area)<1e-11)),
         vertices=len(pos),indices=indexcount,uv_min=uv.min(0).tolist(),uv_max=uv.max(0).tolist())
    info.update(sha256=digest(glb),channels=tests,external_uris=[],thermal_pixel_errors=errors,normal_tangent=basis,
            extensions=d['extensionsUsed'],bbox_y_up_rest=dict(min=pos.min(0).tolist(),max=pos.max(0).tolist(),
            height=float(np.ptp(pos[:,1]))))
    return info
if __name__=='__main__':package(sys.argv[-1])

