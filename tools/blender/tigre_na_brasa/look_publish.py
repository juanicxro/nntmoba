"""Publica o conjunto coeso somente se os arquivos existentes corresponderem ao backup ou à mesma entrega."""
from pathlib import Path
import sys,shutil
sys.dont_write_bytecode=True
from look_pack import BASE,ASSET,TAGS,digest,read,write,audit

def publish(it):
    out=BASE/'evidence'/it
    stage=out/'Versions'
    meta=read(out/'C_glb.json')
    glb=stage/'tigre_na_brasa.glb';blend=stage/'tigre_na_brasa.blend'
    assert digest(blend)==meta['blend']
    ck=audit(glb,out,out)
    assert all(meta[k]==v for k,v in ck.items())
    files={BASE/blend.name:blend,ASSET/glb.name:glb}
    files.update({ASSET/('T_Tigre_'+n+'.png'):out/('T_Tigre_'+n+'.png') for n in TAGS})
    root=BASE.parents[2]
    old={root/k:v for v,k in (ln.split('  ',1) for ln in (BASE/'backup_v0'/'SHA256SUMS').read_text(encoding='utf8').splitlines())}
    prior=BASE/'evidence'/'lookdev_iter_04'
    if it=='lookdev_iter_05':
        old={root/k:v['final'] for k,v in read(prior/'C_publicacao.json').items()}
        assert set(old)==set(files)
    report={}
    for p,src in files.items():
        b=(BASE/'tigre_na_brasa_v0_backup.blend') if p.suffix=='.blend' else BASE/'backup_v0'/p.name
        if it=='lookdev_iter_05':
            b=(prior/'Versions' if p.suffix in ('.glb','.blend') else prior)/p.name
        if p in old:assert digest(b)==old[p],b
        if p.exists() and digest(p) not in [old.get(p),digest(src)]:raise FileExistsError(p)
        report[p.relative_to(root).as_posix()]=dict(previous=old.get(p),final=digest(src),
                          backup=b.relative_to(root).as_posix() if p in old else None)
    for p,src in files.items():
        if not p.exists() or digest(p)!=digest(src):
            shutil.copyfile(src,p)
        assert digest(src)==digest(p)
    write(out/'C_publicacao.json',report)
    print('Verificados',len(files),'arquivos')
if __name__=='__main__':publish(sys.argv[-1])

