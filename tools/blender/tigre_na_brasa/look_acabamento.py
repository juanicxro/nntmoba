"""Últimas veladuras no albedo, vinculadas aos relevos da versão densa."""
from pathlib import Path
import numpy as np,json
def bell(x,w):
    return np.exp(-(x/w)**2)
def glaze(base,raw,alb,ids,names,k):
    a=json.loads((base/'A_atlas.json').read_text(encoding='utf8'))
    elevation=np.load(raw/'B_relief.npy')
    # Realçar planos de luz, sem gravar a posição das luzes da cena no atlas.
    plane=(k==1)&(alb[:,:,0]>76)
    alb[plane]*=(1.+.036*np.clip(elevation[plane],-2.7,2.9))[:,None]
    for i,name in enumerate(names):
        if not name:continue
        spec=a['parts'][name];m=spec['cols'];rows=spec['rows'];cell=a['maps'][name]
        x,y,w,h=cell['0']
        Y,X=np.mgrid[-5:h+5,-5:w+5]+.5
        I=np.interp(X,cell['u'],np.arange(m+1))
        J=np.interp(Y,cell['v'],np.arange(rows+1))
        T=np.minimum(I,m-I)
        region=np.s_[y-5:y+h+5,x-5:x+w+5]
        tile=alb[region]
        relief=elevation[region]
        if name=='Clavicula_Regata':
            tile*=np.where(J[:,:,None]>=5.5,(1+.051*relief[:,:,None]),1.)
        if name.startswith(('Dread','Tranca','Franja')):
            tile*=1.+.041*relief[:,:,None]
            tile[:,:,0]*=.966
            tile[:,:,1]*=.968
        if name.startswith(('Fita','Bandagens')):
            seam=bell(J-1.06,.241)+bell(J-2.92,.221) if name.startswith('Fita') else np.zeros_like(I)
            tile*=(1.018+.045*relief-.092*seam)[:,:,None]
        if name.startswith('Lingueta'):
            # Patch bordado acompanhando a linha do tênis.
            cap=np.clip((1.-T)*11,0.,1.)*np.clip((1.51-J)*8,0.,1.)
            tile*=1.-cap[:,:,None]*np.array([.21,.61,.53])
            v=bell(J-1.+T*.36,.081)*cap
            border=bell(J-.29,.042)+bell(T-.875,.032)
            tile+=((98*v+27*border)*cap)[:,:,None]*np.array([1.,.884,.73])
            tape=bell(T,.21)*cap
            tile+=tape[:,:,None]*[45.,106.,83.]
        if name.startswith('Dedo'):
            tile*=(1.-.114*bell(J-4.25,.162))[:,:,None]
        if name.startswith('Cabedal'):
            inset=bell(T-3.52,.44)*bell(J-3.83,1.2)
            tile+=inset[:,:,None]*[39,1.5,5.]
        if name.startswith('Lapela') or name in ('Jaqueta','Capuz','Vies'):
            tile*=[.926,.872,.927]
            tile*=1.+np.clip(relief,-2.1,2.1)[:,:,None]*.039
            if name=='Jaqueta':
                # Marcas curtas de desgaste na borda do colete.
                s=bell(J-10.7,.087)+.6*bell(T-3.73,.109)
                flecks=.3+.7*np.clip(np.sin(1.02*X+.67*Y)+.52,0,1)
                tile+=(s*flecks)[:,:,None]*np.array([38.,21.,14.])
        if name.startswith(('Olho','Iris')):
            tile*=1.095
        if name=='Rosto':
            tile*=(1.+.04*relief)[:,:,None]
        if name.startswith('Perna'):
            tibia=bell(I-6.94+.29*(J-9.9),.41)*bell(J-9.14,2.39)
            muscles=bell(I-8.29+.42*(J-9.06),.65)*bell(J-9.22,2.03)
            tile*=(1.+.055*tibia-.066*muscles)[:,:,None]
    return alb

