"""Projeção baricêntrica do símbolo nas duas condições de uso. Unidades em mm no ajuste."""
from look_pattern import *
from scipy.spatial import ConvexHull
import look_insignia as badge

def template():
    old=badge.EMBLEMS['L']
    badge.EMBLEMS['L']=(64.,64.,127.,127.,0.)
    ink,_=badge.symbol(dict(projection=(0,0,128,128),front=(0,0,128,128),uv_faces={}),'L')
    badge.EMBLEMS['L']=old
    y,x=np.where(ink>127)
    P=np.column_stack([(x-63.5)/127,(63.5-y)/127])
    hull=ConvexHull(P)
    return np.vstack([P[hull.vertices],P[::14]])
ORIGINAL=template()
def fit_error(template,X):
    center=template.mean(0)
    B=template-center
    m=np.linalg.lstsq(B,X-X.mean(0),rcond=None)[0]
    w=np.ptp(X,axis=0)
    y=X.mean(0)-center@m
    sigma=np.linalg.svd(m,compute_uv=False)
    return dict(x=y[0],z=y[1],width=w[0],height=w[1],aspect=w[0]/w[1],anisotropy=sigma[0]/sigma[1],
            rms=np.linalg.norm(X-(template@m+y))/len(X)**.5,tilt=np.rad2deg(np.arctan2(m[0,1]-m[1,0],m[0,0]+m[1,1])))
def transform(p,uv,corners):
    C=uv[corners]
    inv=np.linalg.inv(C[:,1:]-C[:,0:1])
    q=p[:,None,:]-C[None,:,0]
    a=q[:,:,0]*inv[None,:,0,0]+q[:,:,1]*inv[None,:,1,0]
    b=q[:,:,0]*inv[None,:,0,1]+q[:,:,1]*inv[None,:,1,1]
    c=1.-a-b
    proximity=np.minimum(np.minimum(a,b),c)
    which=proximity.argmax(1)
    row=np.arange(len(p))
    w=np.column_stack([c[row,which],a[row,which],b[row,which]])
    return which,w,corners[which]
def interpolate(points,w,ids):return (points[ids]*w[:,:,None]).sum(axis=1)
class Chart:
    def __init__(self,d,side,posed,base,c,u,angle,t=.5):
        self.f=1 if side=='L' else -1
        self.side=side
        self.c=c;self.angle=angle;self.base=base;self.u=u
        self.P=roll(posed[0]*1000,side)
        self.V=sim(posed[1]*1000,side,d['hero_axes'])
        self.H=c+(self.P-base)@rot(angle)*u
        self.T=d['tri'+side]
        self.faces=np.array([k for k in range(120) if k%20 in ([18,19,0,1,2,3] if side=='L' else [18,19,0,1,2])])
        self.corners=self.T[np.repeat(self.faces,2)*2+np.tile([0,1],len(self.faces))]
        self.U=self.H*(1-t)+self.V*t
        self.pose=posed
    def describe(self,x,z,width,length,tilt):
        graphic=ORIGINAL
        points=graphic*[width,length]@rot(np.deg2rad(tilt))+[x,z]
        which,w,ids=transform(points,self.U,self.corners)
        a=interpolate(self.P,w,ids);b=interpolate(self.V,w,ids)
        stats=dict(rest=fit_error(graphic,a),guard=fit_error(graphic,b),outside=int((w.min(1)<-1e-4).sum()))
        stats['row_range']=np.round(np.array([np.min((w*(ids//20)).sum(1)),np.max((w*(ids//20)).sum(1))]),3).tolist()
        stats['xrange']=[b[:,0].min(),b[:,0].max()]
        stats['zrange']=[b[:,1].min(),b[:,1].max()]
        stats['min_determinant']=np.min(abs(np.linalg.det(self.U[self.corners[:,1:]]-self.U[self.corners[:,0:1]])))
        return stats
def chart(d,source,idx,s,t=.5):
    entry=lambda k:source[str(idx)+k+s]
    return Chart(d,s,source[s][idx],entry('base'),entry('center'),entry('ratio'),entry('angle'),t)
def fmt(st):
    return ' '.join(f"{st[tag]['x']:.0f},{st[tag]['z']:.0f} {st[tag]['width']:.1f}x{st[tag]['height']:.1f} {st[tag]['aspect']:.3f} a{st[tag]['anisotropy']:.3f} e{st[tag]['rms']:.1f}°{st[tag]['tilt']:.1f}" for tag in ['rest','guard'])+f" {st['outside']} {st['row_range']}"
if __name__=='__main__':
    out=BASE/'evidence'/sys.argv[-2]
    d=dict(np.load(out/'UV_input.npz'));raw=dict(np.load(out/'UV_estudo'/(sys.argv[-1]+'.npz')))
    for s in 'LR':
        for i in range(1,len(raw[s])):
            z=chart(d,raw,i,s)
            for sample in [[*z.c,128,122,13],[*z.c,118,122,18]]:
                print(s,i,fmt(z.describe(*sample)))

