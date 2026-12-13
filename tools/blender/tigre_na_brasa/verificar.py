"""Verificação independente dos entregáveis e do inventário, sem alterar os arquivos existentes."""
from pathlib import Path
import json,hashlib,sys
sys.dont_write_bytecode=True
from PIL import Image
from binario import inspect,load,accessor
import numpy as np
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[2]
OUT=ROOT/'assets/characters/tigre_na_brasa'
EV=BASE/'evidence'
FINAL=EV/'iter_04'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf8'))
def verify():
    manifest=read(FINAL/'reimport_manifest.json')
    info=read(FINAL/'exportacao.json')
    glb=OUT/'tigre_na_brasa.glb'
    assert digest(glb)==manifest['sha256']==info['glb_sha256']
    assert digest(BASE/'tigre_na_brasa.blend')==info['blend_sha256']
    assert all(d==dict(location=[0]*3,rotation=[0]*3,scale=[1]*3) for d in info['transforms'].values())
    d=inspect(glb)
    assert d==read(FINAL/'glb.json')
    assert 8000<=d['triangles']==manifest['triangles']<=14000
    assert sorted(d['joints'])==manifest['bone_names'] and len(d['joints'])==manifest['bones']
    assert 45<=manifest['bones']<=60
    assert d['max_influences']==manifest['weights']['max_bone_influences']<=4
    assert len(d['sockets'])==6
    assert sorted(d['sockets'])==sorted(manifest['sockets'])
    for name,s in manifest['sockets'].items():
        assert s['parent_type']=='BONE' and s['parent_bone']==d['sockets'][name]
        assert s['start_to_cross_m']>0 and s['start_to_jab_m']>0
    assert set(d['animations'])==set(manifest['actions'])=={'Idle_Combat','Run','AA1_JabCross'}
    for name,c in manifest['actions'].items():
        assert d['animations'][name]['frames_24']==list(range(c['interval'][0],c['interval'][1]+1))
        assert c['max_root_m']==d['animations'][name]['max_root_translation']==0
        assert c['max_socket_error_m']<.00001 and c['max_nearest_vertex_error_m']<.00001
        assert c['first_last_vertex_delta_m']<.00001
    assert len(d['images'])==2
    for n,h in d['images'].items():
        image=OUT/(n+'.png')
        assert digest(image)==h==digest(EV/'iter_02'/image.name)
        with Image.open(image) as im:
            assert im.size==(2048,2048)
            if 'Mask' in n:
                assert {color for count,color in im.getcolors()}=={(0,0,0),(255,255,255)}
    data,b=load(glb)
    pos=np.concatenate([accessor(data,b,p['attributes']['POSITION']) for m in data['meshes'] for p in m['primitives']])
    assert pos[:,1].min()==0 and abs(pos[:,1].max()-1.9)<1e-5
    assert abs(manifest['bbox']['height']-1.9)<1e-5
    assert all(v==0 for v in manifest['empty_scene_before_import'].values())
    assert .10<=manifest['proof']['coverage']<=.15
    assert abs(manifest['proof']['pitch']-56)<.001 and manifest['proof']['lens_mm']==78
    assert not read(FINAL/'khronos.json')['issues']['numErrors']
    assert all(not any(d.values()) for d in read(FINAL/'intersecoes.json').values())
    for png in EV.rglob('*.png'):
        with Image.open(png) as im:im.verify()
    print('GLB',digest(glb),'PNG',len(list(EV.rglob('*.png'))))
def inventory():
    f=BASE/'SHA256SUMS'
    paths=sorted(p for root in [BASE,OUT] for p in root.rglob('*') if p.is_file() and p!=f and '__pycache__' not in p.parts)
    content=''.join(digest(p)+'  '+p.relative_to(ROOT).as_posix()+'\n' for p in paths)
    if not f.exists() and '--inventario' in sys.argv:
        with f.open('x',encoding='utf8',newline='\n') as stream:stream.write(content)
    if f.exists():
        assert f.read_text(encoding='utf8')==content,'A árvore mudou desde a geração do inventário.'
        print(len(paths),'arquivos verificados')
if __name__=='__main__':
    verify();inventory()

