"""Ajuste conjunto dos painéis de tecido e da posição da estampa nas vistas frontal e de combate."""
from pathlib import Path
import sys,json,os
os.environ['OPENBLAS_NUM_THREADS']='1'
from scipy.optimize import least_squares
import numpy as np
BASE=Path(__file__).resolve().parent
def unit(v):
    return v/np.maximum(1e-9,np.linalg.norm(v,axis=-1,keepdims=True))
def rot(a):
    c=np.cos(a);s=np.sin(a)
    return np.array([[c,s],[-s,c]])
def sim(xyz,side,axes):
    return (xyz@axes)[:,:2]*[1 if side=='L' else -1,1]
def skin(P,W,M):
    v=np.column_stack([P/1e3,np.ones(len(P))])
    return (np.einsum('fbij,nb,nj->fni',M[:,:,:3],W,v)*1000)
def roll(p,side):
    return p[:,[0,2]]*[1 if side=='L' else -1,1]

def fit(inp,side,options=None):
    cfg={} if options is None else options
    f=1. if side=='L' else -1.
    pp=inp['local'+side]*1000
    ww=inp['w'+side]
    mm=inp['transforms'+side]
    poses=inp['original'+side]*1000
    axes=inp['hero_axes']
    base=np.array(cfg.get('base'+side,[126.,890.]),float)
    goal=np.array([98.,798.]) if side=='L' else np.array([164.,774.])
    goal=np.array(cfg.get('goal'+side,goal),float)
    a0=cfg.get('scale'+side,.845 if f>0 else .89)
    angle=np.deg2rad(cfg.get('angle'+side,17 if f>0 else 19))
    jj,ii=np.mgrid[1:7,-1:4]
    ids=(jj*20+ii%20).ravel()
    change=np.array([j*20+i%20 for j in range(1,11) for i in range(-1,4)])
    key=np.arange(50).clip(0,29)
    key[30:]=np.tile(np.arange(25,30),4)
    n=len(ids)
    grid=pp[ids]
    xy=roll(grid,side)
    dist=np.maximum(abs(xy[:,0]-base[0]),abs(xy[:,1]-base[1]))
    attention=np.interp(dist,[0,69,87,106,140],[1,1,.6,.10,0])
    if f<0:attention*=np.interp(xy[:,0],[0,100,175,205],[1.,1.,.86,.17])
    attention[:5]*=.02
    attention[-5:]*=.45
    # Grupos existentes. O cós não se move. A bainha e o forro têm os mesmos pesos.
    prior=ww[ids,:3]
    x0=np.column_stack([np.zeros((n,3)),prior[:,0],prior[:,2]])
    limits=np.array([4,11,13,12,10,3])[jj.ravel()-1,None]*np.array([.74,1.,.7])[None,:]
    limits[:,1]*=cfg.get('flex',1.18)
    low=np.column_stack([-limits,np.zeros((n,2))])
    high=np.column_stack([limits,np.ones((n,2))])
    high[:,3]=np.repeat([1.,1.,.84,.48,.19,.005],5)
    high[:,4]=np.repeat([.015,.28,.52,.98,1.,1.],5)
    low[:,3]=np.repeat([.84,.24,.0,.0,.0,.0],5)
    low[:,4]=np.repeat([0.,0.,.0,.0,.24,.823],5)
    # Proteger o centro perto da virilha e as dobras das bordas.
    scale_w=np.repeat([.11,.32,.39,.37,.28,.125],5)
    scale_w*=np.tile([.61,1.,1.,1.,.68],6)
    trans0=np.r_[goal,a0,angle]
    x0=np.r_[x0.ravel(),trans0]
    bounds=(np.r_[low.ravel(),trans0-[19,16,.135,.245]],np.r_[high.ravel(),trans0+[19,16,.145,.205]])
    if cfg.get('lock',False):
        # Deslocamento muito pequeno junto à bainha e ao forro.
        h=high.copy();l=low.copy()
        h[-5:,:3]=.26;l[-5:,:3]=-.26
        l[-5:,4]=.997
        bounds=(np.r_[l.ravel(),bounds[0][-4:]],np.r_[h.ravel(),bounds[1][-4:]])
    def unpack(x):
        q=x[:-4].reshape(-1,5)
        p=grid+q[:,:3]
        w=np.column_stack([q[:,3],1.-q[:,3]-q[:,4],q[:,4],np.zeros(n)])
        return p,w,x[-4:-2],x[-2],x[-1]
    def get(x):
        p,w,c,u,a=unpack(x)
        xyz=skin(p,w,mm[1:2])[0]
        v=sim(xyz,side,axes)
        return v,c+(roll(p,side)-base)@rot(a)*u
    def smooth(x):
        a=x.reshape(6,5,-1)
        b=np.zeros((8,7,a.shape[-1]))
        b[1:-1,1:-1]=a
        return np.concatenate([np.diff(b,2,axis=k).ravel() for k in range(2)])
    pose_cost=cfg.get('pose_cost',0)
    tolerance=cfg.get('tolerance',2.)
    factor=cfg.get('relative',1.)
    st=np.array(cfg.get('cost_target',1.))
    vx=cfg.get('sx',1.)
    wp=cfg.get('wp',1.)
    subset=[1,13,26,29,32,35,38,39,41,48,54,57]
    precision=cfg.get('precision',0)
    panel_data={}
    def projection_map():
        from look_badge_fit import ORIGINAL,transform
        corners=inp['tri'+side]
        valid=np.array([k for k in range(120) if k%20 in [18,19,0,1,2,3]])
        t=corners[np.repeat(valid,2)*2+np.tile([0,1],len(valid))]
        temp_angle=cfg.get('template_tilt',3.)
        pts=base+ORIGINAL*np.array(cfg.get('emblem',[136.,135.]))@rot(np.deg2rad(temp_angle))
        _,wq,idq=transform(pts,roll(pp,side),t)
        interp=np.zeros((len(pts),len(pp)))
        for j in range(3):
            interp[np.arange(len(pts)),idq[:,j]]=wq[:,j]
        U=interp[:,ids]
        panel_data.update(U=U[::6],hull=U[:44],edge=interp[:44],pts=pts[:44])
        coeff=np.linalg.pinv(np.column_stack([pts-base,np.ones(len(pts))]))
        bounders=[np.argmax(pts[:,0]),np.argmin(pts[:,0]),np.argmax(pts[:,1]),np.argmin(pts[:,1])]
        uv2=(pts-base)@rot(angle)
        edge_ids=np.unique([np.argmax(uv2[:,0]),np.argmin(uv2[:,0]),np.argmax(uv2[:,1]),np.argmin(uv2[:,1]),*bounders])
        # Diferenciar a rotação esperada da imagem e a deformação do desenho.
        return np.concatenate([coeff[:2]@U*142.,coeff[2:]@U*1.8,
           U[edge_ids]*cfg.get('ends',.62),U[::12]*cfg.get('spread',.12)],axis=0)
    panel=projection_map() if precision else np.zeros((1,len(ids)))
    seltris=inp['tri'+side]
    reverse=np.full(len(pp),-1,'i')
    reverse[ids]=np.arange(n)
    active=np.any(reverse[seltris]>=0,axis=1)
    tris=seltris[active]
    orig=poses[subset][:,tris]
    leg=inp['legs'+side]
    def cross(tri):
        return np.cross(tri[:,:,1]-tri[:,:,0],tri[:,:,2]-tri[:,:,0])
    normals=cross(orig)
    normvec=normals/np.maximum(1.,np.sum(normals**2,axis=2,keepdims=True))
    adj=cfg.get('orientation',0.)
    def rim_span(x):
        width,height=np.ptp(x,axis=0)
        return np.array([width-cfg.get('desired_ratio',.932)*height])
    def loss(x):
        p,w,c,u,a=unpack(x)
        actual,ideal=get(x)
        dp=p-grid
        dw=w[:,:3]-prior
        delta=actual-ideal
        ds=skin(p,w,mm[subset])-poses[subset][:,ids]
        norms=np.linalg.norm(ds,axis=2)
        orient=[]
        if adj:
            local=poses[subset].copy();local[:,ids]+=ds
            polar=(cross(local[:,tris])*normvec).sum(2)
            orient=[np.minimum(polar-.28,0.).ravel()*adj]

        target=cfg.get('max_delta',21.)
        if cfg.get('balance',0):
            full=panel_data['edge']
            patch=panel_data['hull']
            edge=panel_data['pts']-base
            foot=patch@roll(dp,side)
            # Corrigir a diferença entre as proporções das duas caixas sem forçar as rotações a zero.
            face0=edge+foot
            face1=(face0@rot(a))*u+patch@delta
            relative=rim_span(face1)-rim_span(face0)*u
            orient.append(relative*cfg['balance'])
        if cfg.get('pin',False):
            vv=np.array([4,9,14,19,24]) if f>0 else np.array([5,10,15,20,6,11,16,21])
            if f<0:
                orient.append(np.maximum(np.linalg.norm(ds[:,vv],axis=2)-np.array([16.,26.,5.,7.,24.,42.,12.,9.]),0.).ravel()*1.46)
                orient.append(np.maximum(dp[vv,1]-np.array([3.,3.,2.,2.,3.,3.,2.,2.]),0.)*4.)
            else:
                orient.append(np.maximum(dp[:,1]-3.,0.)*1.7)
        return np.concatenate(orient+[
          (delta*attention[:,None]*[vx,1.]/tolerance).ravel(),
          ((panel@delta)*precision/tolerance).ravel(),
          np.maximum(norms-target,0.).ravel()*pose_cost/12.,
          np.maximum(norms-2*target,0.).ravel()*pose_cost/4.,
          ((x[-4:]-trans0)/[6.,5.,.047,.080])*st,
          (dp/np.array([8.,9.,7.])).ravel()*factor,
          (dw/scale_w[:,None]).ravel()*wp,
          smooth(dp)*factor/10.,smooth(dw)*wp/.37,
          np.minimum(w[:,1],0.)*1500.,
          np.maximum(dp[:,1]-cfg.get('back',3.),0.)/1.35,
          np.minimum(dp[:,1]+11.,0.),
        ])
    best=least_squares(loss,x0,bounds=bounds,x_scale='jac',max_nfev=cfg.get('steps',65),ftol=1e-7,xtol=1e-7)
    p,w,c,u,a=unpack(best.x)
    w=w.clip(0,1);w/=w.sum(1,keepdims=True)
    P=pp.copy();W=ww.copy()
    P[change]+=(p-grid)[key]
    W[change]=w[key]
    if cfg.get('seam',False):
        P[96,0]=f*7.75;P[116,0]=f*8.4
    moved=skin(P,W,mm)
    v=sim(moved[1],side,axes)
    # Levar a malha aberta à métrica da câmera de guarda, com o mesmo ângulo no gráfico inteiro.
    H=c+(roll(P,side)-base)@rot(a)*u
    delta=np.linalg.norm((v-H)[ids],axis=1)
    report=dict(side=side,cost=float(best.cost),scale=float(u),rotation=float(np.rad2deg(a)),center=c.tolist(),
      max_motion_mm=float(np.linalg.norm(moved-poses,axis=2).max()),mean_panel_error_mm=float(np.average(delta,weights=attention)),
      weighted_error_mm=np.round((delta*attention).reshape(6,5),1).tolist(),maximum_rest_delta_mm=float(np.linalg.norm(p-grid,axis=1).max()))
    return dict(P=P,W=W,H=H,V=v,center=c,angle=a,ratio=u,base=base),report

def fit_pair(it):
    out=BASE/'evidence'/it
    inp=np.load(out/'UV_input.npz')
    data={};report={}
    for side in 'LR':
        result,report[side]=fit(inp,side)
        data.update({k+side:v for k,v in result.items()})
    return data,report
if __name__=='__main__':
    it=sys.argv[-1];out=BASE/'evidence'/it
    data,report=fit_pair(it)
    print(report)
    if '--final' in sys.argv:
        with (out/'UV_pattern.npz').open('xb') as h:np.savez_compressed(h,**data)
        with (out/'UV_pattern.json').open('x') as h:json.dump(report,h,indent=2)

