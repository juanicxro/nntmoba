"""Escolha da posição e da escala da matriz comum de bordado nos novos painéis."""
from look_badge_fit import *
def tune(z):
    left=z.side=='L'
    rest_xy=[133.,878.]
    guard_xy=[93.,790.] if left else [172.,764.]
    p0=np.array([*z.c,136*z.u,132*z.u,np.rad2deg(z.angle)+5,.53])
    tol=np.array([9.,8.,7.5,7.,5.,.165])
    lim=np.array([16.,15.,13.,13.,9.,.285])
    def cost(x,show=False):
        z.U=z.H*(1-x[5])+z.V*x[5]
        k=z.describe(*x[:5])
        a=k['rest'];b=k['guard']
        loss=np.concatenate([(x-p0)/tol,np.array([
            (a['x']-rest_xy[0])/9,(a['z']-rest_xy[1])/7.,
            (b['x']-guard_xy[0])/6,(b['z']-guard_xy[1])/5.,
            (a['width']-128.5)/5,(a['height']-136.5)/6.,
            (b['width']-118.5)/5,(b['height']-130.)/6.,
            (a['aspect']-.94)/.011,(b['aspect']-.92)/.010,
            (a['tilt']-4.5)/4.,(b['tilt']-13.5)/4.,
            (a['anisotropy']-1.)/.045,(b['anisotropy']-1.)/.033,
            a['rms']/1.65,b['rms']/1.65,
            max(k['row_range'][1]-5.73,0.)*18.,max(2.2-k['row_range'][0],0.)*12.,
            max(0,12-k['xrange'][0])*2.,max(0,k['zrange'][1]-(858 if left else 842))*.63,
            k['outside']*4.])])
        return (k,loss) if show else loss
    sol=least_squares(cost,p0,bounds=(p0-lim,p0+lim),x_scale=tol,diff_step=.00035,max_nfev=35,ftol=1e-6)
    k,r=cost(sol.x,True)
    return dict(parameters=sol.x.tolist(),metrics=k,cost=float(np.linalg.norm(r)))
def process(out,batch):
    inp=dict(np.load(out/'UV_input.npz'))
    q=dict(np.load(out/'UV_estudo'/(batch+'.npz')))
    d=json.loads((out/'UV_estudo'/(batch+'.json')).read_text(encoding='utf8'))
    allcases={}
    for s in 'LR':
        stats={}
        for i in range(len(q[s])):
            if 'contacts' in d[i]['metrics'][s] and d[i]['metrics'][s]['contacts']:continue
            if d[i]['metrics'][s]['reversed_normals']:continue
            z=chart(inp,q,i,s)
            rows=tune(z)
            stats[i]=rows
            print(s,i,round(rows['cost'],2),fmt(rows['metrics']),np.round(rows['parameters'],2),flush=True)
        allcases[s]=stats
    with (out/'UV_estudo'/(batch+'_shapes.json')).open('x',encoding='utf8') as h:json.dump(allcases,h,indent=2)
if __name__=='__main__':
    out=BASE/'evidence'/sys.argv[-2]
    for k in sys.argv[-1].split(','):process(out,k)

