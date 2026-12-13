"""Leitura independente dos PNGs e medições em dados lineares do Blender."""
from pathlib import Path
import sys,json,hashlib,numpy as np
from PIL import Image
BASE=Path(__file__).resolve().parent
def read(it):
    p=BASE/'evidence'/it
    image=lambda path:np.array(Image.open(path).convert('RGB')).astype(np.int16)
    before=image(p.parent/'iter_04/11c_idle_lombra.png')[:,760:]
    proof=image(p/'B3_before_vs_after.png')[:,:760]
    a=dict(before_pixels_changed=int((np.abs(before-proof).max(axis=2)>0).sum()),before_max_error=int(np.abs(before-proof).max()))
    for name,file in [('B1','B1_hero_34_cold_vs_hot.png'),('B2','B2_moba56_cold_vs_hot.png')]:
        raw=np.load(p/(name+'_linear.npz'))
        hot=raw['hot'][:,:,:3].astype(np.float32)
        a[name]={}
        for k in raw.files:
            q=raw[k][:,:,:3].astype(np.float32)
            a[name][k]=dict(min=float(q.min()),peak=float(q.max()),below_zero_002=int((q.min(axis=2)<-.02).sum()),nonfinite=int((~np.isfinite(q)).sum()))
        cold,lit=np.split(image(p/file),2,axis=1)
        changed=(lit[:,:,0]-cold[:,:,0])>60
        a[name]['screen']=dict(hot_gain_60=int(changed.sum()),amber=int(np.sum(changed&(lit[:,:,0]>223)&(lit[:,:,1]>110)&(lit[:,:,1]<235)&(lit[:,:,2]<99))),
                       core=int(np.sum(changed&(lit[:,:,0]>240)&(lit[:,:,1]>215)&(lit[:,:,2]>127))),
                       all_channels_at_255=int(((lit==255).all(axis=2)&changed).sum()))
        if 'hot_direct' in raw:
            delta=hot-raw['hot_direct'][:,:,:3].astype('f4')
            a[name]['glow']=dict(peak_increase=float(delta.max()),red_above_0015=int((delta[:,:,0]>.015).sum()))
    with open(p/'B_pixels.json','x',encoding='utf8') as f:json.dump(a,f,indent=2)
    print(a)
if __name__=='__main__':read(sys.argv[-1])

