"""Leitor de glTF 2.0 binário e empacotamento determinístico da cor e da máscara."""
from pathlib import Path
import json,struct,hashlib,numpy as np

def load(path):
    raw=path.read_bytes()
    magic,version,total,n,kind=struct.unpack_from('<4sIII4s',raw)
    assert magic==b'glTF' and version==2 and total==len(raw) and kind==b'JSON'
    d=json.loads(raw[20:20+n])
    size,kind=struct.unpack_from('<I4s',raw,20+n)
    assert kind==b'BIN\0' and size==total-28-n
    return d,raw[28+n:]
def save(path,d,buf):
    a=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
    a+=b' '*(-len(a)%4)
    buf+=b'\0'*(-len(buf)%4)
    with path.open('xb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(a)+len(buf),len(a),b'JSON'))
        f.write(a);f.write(struct.pack('<I4s',len(buf),b'BIN\0'));f.write(buf)
def image_bytes(d,buf,image):
    view=d['bufferViews'][image['bufferView']]
    off=view.get('byteOffset',0)
    return buf[off:off+view['byteLength']]
def package(raw,out):
    d,buf=load(raw)
    mat=next(x for x in d['materials'] if x['name']=='Tigre_Lombra')
    # Conservar os PNGs originais mesmo se a versão do exportador recompilar as imagens.
    def texture(tag):
        nonlocal buf
        src=(out.parent/(tag+'.png')).read_bytes()
        idx=next((i for i,x in enumerate(d['images']) if x.get('name','').startswith(tag)),None)
        if idx is None or image_bytes(d,buf,d['images'][idx])!=src:
            buf+=b'\0'*(-len(buf)%4)
            v={'buffer':0,'byteOffset':len(buf),'byteLength':len(src)}
            buf+=src
            d['bufferViews'].append(v)
            img=dict(name=tag,bufferView=len(d['bufferViews'])-1,mimeType='image/png')
            if idx is None:
                idx=len(d['images']);d['images'].append(img)
            else:d['images'][idx]=img
        tex=next((i for i,x in enumerate(d['textures']) if x['source']==idx),None)
        if tex is None:
            tex=len(d['textures']);d['textures'].append(dict(source=idx))
        return {'index':tex}
    alb=texture('T_Tigre_Albedo')
    mask=texture('T_Tigre_EmissiveMask')
    for m in d['materials']:
        m['pbrMetallicRoughness']['baseColorTexture']=alb
        m['doubleSided']=True
    mat['emissiveTexture']=mask
    mat['emissiveFactor']=[0.,0.,0.]
    mat.setdefault('extensions',{})['KHR_materials_emissive_strength']={'emissiveStrength':2.25}
    mat['extras']={'LombraThreshold':.5,'ColdEmissiveFactor':[0.,0.,0.],
        'HotEmissiveFactor':[1.,.315,.016],'HotStrength':2.25}
    ext=d.setdefault('extensionsUsed',[])
    if 'KHR_materials_emissive_strength' not in ext:ext.append('KHR_materials_emissive_strength')
    d['buffers'][0]['byteLength']=len(buf)
    save(out,d,buf)
def accessor(d,buf,idx):
    a=d['accessors'][idx];v=d['bufferViews'][a['bufferView']]
    dtype={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    count={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
    item=np.dtype(dtype).itemsize
    stride=v.get('byteStride',count*item)
    arr=np.ndarray(shape=(a['count'],count),dtype=dtype,buffer=buf,offset=a.get('byteOffset',0)+v.get('byteOffset',0),strides=(stride,item))
    if a.get('normalized'):arr=arr/np.iinfo(arr.dtype).max
    return arr
def inspect(path):
    d,b=load(path)
    nodes=d['nodes']
    parent={i:p.get('name') for p in nodes for i in p.get('children',[])}
    result=dict(generator=d['asset']['generator'],bytes=path.stat().st_size,
        images={im['name']:hashlib.sha256(image_bytes(d,b,im)).hexdigest() for im in d['images']},
        sockets={o['name']:parent.get(i) for i,o in enumerate(nodes) if o.get('name','').startswith('Socket_')},
        joints=[nodes[i]['name'] for i in d['skins'][0]['joints']],skin_count=len(d['skins']),
        materials=d['materials'],animations={},meshes={},triangles=0,max_influences=0)
    for mesh in d['meshes']:
        stats=[]
        for p in mesh['primitives']:
            assert p.get('mode',4)==4
            a=p['attributes']
            weights=accessor(d,b,a['WEIGHTS_0'])
            assert not 'WEIGHTS_1' in a
            tris=len(accessor(d,b,p['indices']))//3
            n=int((weights>0).sum(1).max())
            result['triangles']+=tris;result['max_influences']=max(n,result['max_influences'])
            stats.append(dict(triangles=tris,material=d['materials'][p['material']]['name'],max_weight_sum_error=float(np.abs(weights.sum(1)-1).max()),influences=n))
        result['meshes'][mesh['name']]=stats
    for an in d['animations']:
        time=np.unique(np.concatenate([accessor(d,b,a['input'])[:,0] for a in an['samplers']]))
        sample=dict(seconds=[float(time.min()),float(time.max())],samples=len(time),channels=len(an['channels']),
                frames_24=[round(float(t)*24) for t in time])
        for c in an['channels']:
            if nodes[c['target']['node']].get('name')=='Root' and c['target']['path']=='translation':
                sample['max_root_translation']=float(np.abs(accessor(d,b,an['samplers'][c['sampler']]['output'])).max())
        result['animations'][an['name']]=sample
    return result

