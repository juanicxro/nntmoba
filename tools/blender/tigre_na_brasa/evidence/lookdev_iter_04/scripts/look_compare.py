"""Compara B e C sem alterar imagens. As janelas vêm da projeção de todos os vértices."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from look_pack import BASE,read,write,digest,np,Image
def compare(out):
    m=read(out/'reimport_manifest_lookdev.json')['proof']
    c=out/m['file']
    img=np.array(Image.open(c).convert('RGB'))
    summary=dict(reimport=digest(c),views={})
    y=0
    for k,src in [('hero','B1_hero_34_cold_vs_hot.png'),('moba','B2_moba56_cold_vs_hot.png')]:
        p=out/src
        ref=np.array(Image.open(p).convert('RGB'))
        meta=m['views'][k]
        w,h=meta['resolution']
        xmin,ymin=meta['camera']['bounds_xy'][0]
        xmax,ymax=meta['camera']['bounds_xy'][1]
        x0=int(w*xmin);x1=int(np.ceil(w*xmax));y0=int(h*(1-ymax));y1=int(np.ceil(h*(1-ymin)))
        width=ref.shape[1]//2
        xoff=(width-w)//2
        v=dict(reference=digest(p),source_center_crop_px=xoff,roi=[x0,y0,x1,y1])
        for index,tag in enumerate(('cold','hot')):
            a=ref[:,width*index+xoff:width*index+xoff+w][y0:y1,x0:x1,:].astype('f')
            b=img[y:y+h,w*index:w*(index+1)][y0:y1,x0:x1,:].astype('f')
            diff=np.abs(a-b)
            v[tag]=dict(roi_pixels=int(np.prod(a.shape[:2])),mean_abs_error_8bit=float(diff.mean()),
                rmse_8bit=float(np.sqrt((diff**2).mean())),percentiles_abs_error_50_95_99=np.quantile(diff,[.5,.95,.99]).tolist(),
                max_error_8bit=int(diff.max()),fraction_over_24_per_channel=float((diff>24).mean()),
                all_channels_at_255=int((b.min(axis=2)==255).sum()))
        y+=h
        summary['views'][k]=v
    assert y==img.shape[0]
    return summary
if __name__=='__main__':
    out=BASE/'evidence'/sys.argv[-1]
    write(out/'C_comparacao.json',compare(out))

