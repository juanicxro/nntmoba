"""Ajuste fino por marcos do bordado. Mantém fixa a carta UV enquanto resolve as duas silhuetas."""
from look_badge_fit import *

def design(out,sc,side,ix,inp,source,settings,config):
    f=1 if side=='L' else -1
    dest=settings[side][str(ix)]['parameters']
    x,z,w,h,angle,t=dest
    x+=config.get('offset'+side,[0.,0.])[0]
    z+=config.get('offset'+side,[0.,0.])[1]
    angle+=config.get('rotate'+side,0.)
    scale=config.get('stretch'+side,[1.,1.]);w*=scale[0];h*=scale[1]
    body=chart(inp,source,ix,side,t)
    ink=ORIGINAL*[w,h]@rot(np.deg2rad(angle))+[x,z]
    _,bary,which=transform(ink,body.U,body.corners)
    interp=np.zeros((len(ink),len(body.P)))
    for k in range(3):interp[np.arange(len(ink)),which[:,k]]=bary[:,k]
    pick=np.nonzero(interp.max(0)>0)[0]
    pick=pick[(pick//20>1)&(pick//20<6)]
    P=source[str(ix)+'P'+side].copy()
    W=source[str(ix)+'W'+side].copy()
    n=len(pick)
    M=inp['transforms'+side]
    R=inp['hero_axes']
    tri=inp['tri'+side];tri=tri[np.any(np.isin(tri,pick),axis=1)]
    frame=[1,13,26,27,29,30,31,32,33,34,35,37,38,39,40,42,46,48,52,54,55,58]
    pre=source[side][ix][frame]*1e3
    orig=inp['original'+side][frame]*1e3
    def cross(z):
        C=z[:,tri]
        return np.cross(C[:,:,1]-C[:,:,0],C[:,:,2]-C[:,:,0])
    norm=cross(orig)
    norm/=np.maximum(1.,(norm**2).sum(2,keepdims=True))
    view=[roll(P,side),sim(pre[0],side,R)]
    rest,hero=[interp@q for q in view]
    restcenter,herocenter=(np.array([139,878]),np.array([90.,790.])) if f>0 else (np.array([126,879]),np.array([174.,764.]))
    dimsA,dimsB=config.get('dims',([128.,137.],[116.,126.]))
    angleA,angleB=config.get('angles',(5.,14.))
    def target(center,span,tilt):
        A=ORIGINAL@rot(np.deg2rad(tilt))
        return center+A*(np.array(span)/np.ptp(A,axis=0))
    ref0=target(restcenter,dimsA,angleA)
    ref1=target(herocenter,dimsB,angleB)
    r0=interp[:,pick]
    I=np.arange(n)
    D=np.zeros((n,4))
    for i,k in enumerate(pick):
        row=W[k]
        L,Ri=(0,1) if row[0]>.03 and row[2]<.10 else (1,2)
        D[i,L]=-1.;D[i,Ri]=1.
    protect=np.isin(pick,[79,99,119]) if side=='R' else np.isin(pick,[79,99,100,101])
    low=-np.ones((n,4))*[7.,8.,6.,.14];high=-low.copy()
    high[:,1]=2.
    low[:,3]=np.maximum(low[:,3],-W[pick][D>0])
    high[:,3]=np.minimum(high[:,3],W[pick][D<0])
    low[protect]*=config.get('keep',.17);high[protect]*=config.get('keep',.17)
    high[:,3]=np.maximum(high[:,3],1e-8);low[:,3]=np.minimum(low[:,3],-1e-8)
    def apply(data):
        q=data.reshape(n,4);dp=q[:,:3]
        w=W[pick]+D*q[:,3:4]
        shifted=skin(P[pick]+dp,w,M[frame])
        d=shifted-pre[:,pick]
        a=rest+r0@roll(dp,side)
        b=hero+r0@sim(d[0],side,R)
        return q,w,d,a,b
    def residual(data):
        q,w,ds,a,b=apply(data)
        moved=pre.copy();moved[:,pick]+=ds
        orient=(cross(moved)*norm).sum(2)
        dt0=a-ref0;dt1=b-ref1
        ratio=lambda span,goal:span[0]-(goal[0]/goal[1])*span[1]
        sa,sb=np.ptp(a,axis=0),np.ptp(b,axis=0)
        return np.concatenate([
          (q/[4.,5.,4.,.062]).ravel()*config.get('regular',1.),
          np.minimum(orient-.25,0.).ravel()*26.,
          np.maximum(np.linalg.norm(ds,axis=2)-config.get('limit',9.),0.).ravel()*.37,
          dt0.ravel()*.014,dt1.ravel()*.014,
          dt0.mean(0)*.28,dt1.mean(0)*.34,
          (sa-dimsA)/2.8,(sb-dimsB)/3.,
          np.array([ratio(sa,dimsA),ratio(sb,dimsB)])*config.get('penalty',1.6),
          np.array([max(0.,b[:,1].max()-(858 if f>0 else 839))*.7])
        ])
    best=least_squares(residual,np.zeros(n*4),bounds=(low.ravel(),high.ravel()),x_scale='jac',max_nfev=55,ftol=1e-7)
    q,weight,ds,a,b=apply(best.x)
    P[pick]+=q[:,:3]
    W[pick]=np.maximum(weight,0.)
    W/=W.sum(1,keepdims=True)
    poses=skin(P,W,M)/1000.
    metric=dict(cost=float(best.cost),max_new_delta_mm=float(np.linalg.norm(ds,axis=2).max()),
                max_delta_v4_mm=float(np.linalg.norm(poses-inp['original'+side],axis=2).max()*1e3),
                rest=fit_error(ORIGINAL,a),guard=fit_error(ORIGINAL,b),
                extent=[b.min(0).tolist(),b.max(0).tolist()],off_panel=int(np.sum(np.min(bary,axis=1)<-1e-4)))
    return dict(P=P,W=W,chart=body.U,graphic=np.array([x,z,w,h,angle]),posed=poses),metric

def study(it,batch,sc,cases):
    out=BASE/'evidence'/it;folder=out/'UV_estudo'
    inp=dict(np.load(out/'UV_input.npz'))
    source=dict(np.load(folder/(sc+'.npz')))
    settings=json.loads((folder/(sc+'_shapes.json')).read_text(encoding='utf8'))
    arr={};report=[]
    for i,cfg in enumerate(cases):
        rec=dict(index=i,case=cfg,base=sc)
        for side in 'LR':
            ix=cfg.get(side,0)
            sol,met=design(out,sc,side,ix,inp,source,settings,cfg)
            rec[side]=met
            arr.setdefault(side,[]).append(sol.pop('posed'))
            for k,v in sol.items():arr[str(i)+k+side]=v
        report.append(rec)
        print(i,flush=True)
    with (folder/(batch+'.npz')).open('xb') as h:np.savez_compressed(h,**arr,configs=json.dumps(report))

