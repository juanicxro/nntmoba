"""Pintura do atlas a partir das coordenadas paramétricas dos anéis. Executar com Python, Pillow e NumPy."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
import numpy as np
from forma import build,P
N=2048
PAD=5
BASE=Path(__file__).resolve().parent
RGB={k:tuple(bytes.fromhex(v)) for k,v in P.items()}

def size(o):
    m,h=o['dims']; n=o['n']
    r=o['pts'].reshape(-1,n,3)
    if len(r)==h:r=np.concatenate([r,r[:1]],axis=0)
    ring=np.concatenate([r,r[:,:1]],axis=1) if o['closed'] else r
    dx=np.linalg.norm(np.diff(ring,axis=1),axis=2).mean(0)
    dy=np.linalg.norm(np.diff(r,axis=0),axis=2).mean(1)
    # A mesma escala angular em cada volta do membro
    if o['closed']:dx[:]=dx.mean()
    boost=1.
    if o['name']=='Rosto':boost=1.34
    if o['name'].startswith(('Dread','Tranca','Cabedal')):boost=.80
    if o['name']=='Cigarro':boost=2.8
    return dx*boost,dy*boost,r

def pack(specs,scale):
    boxes=[];maps={}
    for o in specs:
        name=o['name']
        dx,dy,r=size(o)
        u,v=[np.r_[0,np.cumsum(np.maximum(3,np.rint(a*scale)).astype(int))] for a in (dx,dy)]
        boxes.append((int(u[-1]),int(v[-1]),name,0))
        maps[name]=dict(u=u.tolist(),v=v.tolist())
        if o['caps']:
            for i,j in enumerate([0,-1]):
                length=np.linalg.norm(r[j]-r[j].mean(0),axis=1).mean()*scale
                d=max(8,min(64,int(round(length*1.35))))
                boxes.append((d,d,name,i+1))
    skyline=np.zeros(N,dtype=int)
    for w,h,key,ix in sorted(boxes,key=lambda b:(-b[1],-b[0],b[2])):
        width=w+PAD*2;height=h+PAD*2
        if width>N:return
        a=np.lib.stride_tricks.sliding_window_view(skyline,width).max(1)
        x=int(np.argmin(a));y=int(a[x])
        if y+height>N:return
        skyline[x:x+width]=y+height
        maps[key][str(ix)]=[x+PAD,y+PAD,w,h]
    return maps

def emblema(draw,x,y,w,h,ink,ground):
    # Emblema de uma cabeça de tigre rugindo em negativo no cetim
    def poly(verts,col=ink):
        draw.polygon([(round(x+i*w/100),round(y+j*h/100)) for i,j in verts],fill=col)
    poly([(0,39),(12,26),(17,19),(24,18),(32,9),(54,6),(66,0),(78,2),(75,13),(93,20),(100,34),(82,26),(68,27),(91,39),(100,58),(80,46),(64,43),(82,57),(88,76),(75,62),(61,54),(50,51),(38,55),(23,52),(14,60),(2,51),(13,47),(0,42)])
    poly([(86,81),(70,67),(53,62),(41,63),(30,70),(31,80),(45,88),(54,84),(49,94),(38,100),(60,98),(73,91),(61,89),(55,83),(58,76),(67,77)])
    poly([(15,52),(17,67),(24,55)])
    poly([(29,83),(21,76),(26,89),(38,92)])
    poly([(17,34),(25,22),(49,17),(40,26),(33,33)],ground)
    poly([(25,28),(30,24),(34,26),(30,29)])
    poly([(59,12),(65,6),(72,6),(67,13)],ground)
    poly([(45,36),(54,32),(73,38),(51,37)],ground)

def island(o,layout):
    name=o['name'];m,h=o['dims']
    u=np.array(layout['u']);v=np.array(layout['v'])
    w,H=u[-1],v[-1]
    im=Image.new('RGB',(w,H)); ink=ImageDraw.Draw(im)
    mask=Image.new('L',(w,H)); hot=ImageDraw.Draw(mask)
    for j in range(h):
        for i in range(m):
            color=RGB[o['mats'][j*m+i]]
            ink.rectangle([u[i],v[j],u[i+1],v[j+1]],fill=color)
    # Funções em unidades de anel. Emendas ficam no lado de dentro ou traseiro.
    def U(x):return np.interp(x,range(len(u)),u)
    def V(t):return np.interp(t,range(len(v)),v)
    def stripe(a,b,t0,t1,width,bow,tip=.04):
        t=np.linspace(0,1,101)
        y=t0+(t1-t0)*t+bow*np.sin(np.pi*t)
        half=width*.5*(tip+(1-tip)*np.sin(np.pi*t)**.76)
        xs=U(a+t*(b-a))
        poly=list(zip(xs,V(y-half)))+list(zip(xs[::-1],V(y+half)[::-1]))
        hot.polygon(poly,fill=255)
    if name.startswith('Deltoide'):
        stripe(7.45,13.85,2.88,1.55,1.36,-.85)
        stripe(5.52,13.02,4.28,4.40,1.20,-1.28)
        stripe(6.00,12.5,5.95,6.10,1.09,-1.09)
        stripe(7.7,13.6,8.72,8.85,1.03,-1.35)
        stripe(6.4,12.8,11.71,9.65,1.15,-1.18)
        stripe(5.9,13.3,13.30,11.65,1.04,-1.00)
    if name.startswith('Perna'):
        stripe(6.9,13.36,4.59,2.03,1.13,-.3)
        stripe(7.45,11.86,5.7,3.41,.77,-.41)
        stripe(7.2,13.05,10.76,7.25,1.09,-.1)
        stripe(7.77,13.29,12.32,9.06,1.08,-.42)
        stripe(9.4,13.85,12.9,10.82,.64,-.32)
    if name=='Cigarro':hot.rectangle((0,v[4],w,H),fill=255)
    if name.startswith('Calçao'):
        # Centro frontal da perna no corte da ilha
        tmp=Image.new('RGBA',(w,H))
        for xx in (0,w):
            emblema(ImageDraw.Draw(tmp),xx-U(1.82),V(1.42),U(5.35),V(5.85)-V(1.42),RGB['ouro'],RGB['uva'])
        im.paste(tmp,(0,0),tmp)
        for i in [3.85,6.15]:
            ink.line([(U(i),V(1)),(U(i+.35 if i<5 else i-.35),V(5.6))],fill=RGB['ouro'],width=max(1,round(w/64)))
    if name=='Jaqueta':
        for pos in (2.5,25.5):
            for y in range(round(V(3)),H,4):
                ink.line((U(pos-.72),y,U(pos+.65),y),fill=RGB['prega'],width=2)
        for side in [1,-1]:
            for coords in [[(4.7,10.65),(5,9.45),(6.3,8.78),(6.22,9.51),(5.75,9.86),(5.47,10.37)],[(6.55,10.2),(6.83,9.89),(6.72,10.65)]]:
                ink.polygon([(U(x if side>0 else 28-x),V(t)) for x,t in coords],fill=RGB['veludo'])
    # Cor local, oclusão pintada e textura fina de fibra
    X,Y=np.meshgrid(np.arange(w)+.5,np.arange(H)+.5)
    I=np.interp(X,u,range(m+1)); J=np.interp(Y,v,range(h+1))
    dx,dy,r=size(o)
    base_t=np.interp(J,range(h+1),r[:,:,2].mean(1))
    gain=1.06-.19*base_t/866
    a=I/m*2*np.pi
    rng=np.random.default_rng(sum(ord(c) for c in name))
    gain+=rng.normal(0,.008,size=gain.shape)
    def bell(k,s):return np.exp(-(k/s)**2)
    if name=='Clavicula_Regata':
        f=np.clip(np.cos(a),0,1)**3
        gain+=f*((J>5)*(.016*np.sin(69*a)-.123*bell(J-9.06+.34*np.cos(a*6),.33)-.065*bell(J-11,.3)-.072*bell(J-12.65,.21)-.05*bell(np.sin(a),.05))-.1*bell(J-3.8,.24))
        gain-=.17*bell(J-1.38,.77)
    if name=='Cos_elastico':
        gain+=.05*np.sin(105*a)+.03*np.sin(83*a)+.041*np.sin(2.65*Y)
    if name.startswith('Calçao'):
        gain+=.115*np.cos(a*21+J*.42)*bell(J-.6,2.4)-.105*bell(J-.6,.8)+.032*np.sin(a*11)*np.sin(J)
    if name in ('Jaqueta','Capuz') or name.startswith('Lapela'):
        gain+=.052*np.cos(I*2.9+J*.29)+.025*np.sin(I*6.4+J*.21)-.09*bell(J-1,1.2)
    if name.startswith('Deltoide'):
        gain-=.14*bell(J-4.42+.34*np.sin(3*a),.44)+.09*bell(J-8.25,.37)
        gain+=.055*np.sin(4*a)*np.sin(J*1.42)
    if name.startswith('Perna'):
        gain-=.17*bell(J-2.5,.72)+.1*bell(J-7.4+.46*np.cos(3*a),.63)
        gain+=.055*np.cos(a*5+.5*J)*np.sin(.82*J)
    if name.startswith(('Tranca','Dread','Franja')):
        gain+=.063*np.cos(5*a+2*J)+.039*np.sin(13*a+.51*J)-.18*bell(J,.84)-.095*bell(J-h,.65)
    if name.startswith(('Bandagens','Fita')):
        gain+=.02*np.cos(.83*Y+2*np.sin(a))-.07*bell(J%1,.18)
    if name=='Rosto':
        gain-=.18*bell(J-5.65,.91)*bell(np.sin(a*1.5),.98)+.07*bell(J-10.2,1.45)
    img=np.asarray(im).astype(float)
    if name.startswith(('Deltoide','Perna')):img[np.array(mask)>0]=[43,28,35]
    return np.clip(img*gain[:,:,None],0,255).astype('uint8'),np.asarray(mask)

def paint(out):
    specs=build()
    for val in range(128,30,-1):
        maps=pack(specs,val/100)
        if maps:break
    albedo=np.full((N,N,3),[48,27,42],dtype='uint8')
    mask=np.zeros((N,N),dtype='uint8')
    def put(rect,col,bw):
        x,y,w,h=rect
        target=np.s_[y-PAD:y+h+PAD,x-PAD:x+w+PAD]
        albedo[target]=np.pad(col,((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')
        # A dilatação de cor não pinta pixels de pele de outras ilhas.
        mask[target]=np.pad(bw,PAD,mode='edge')
    for o in specs:
        d=maps[o['name']]
        col,bw=island(o,d)
        put(d['0'],col,bw)
        if o['caps']:
            for j in (1,2):
                x,y,w,h=d[str(j)]
                c=o['mats'][j-3]
                put(d[str(j)],np.full((h,w,3),RGB[c],dtype='uint8'),np.full((h,w),255 if c=='brasa' else 0,dtype='uint8'))
    for n,a in [('Albedo',albedo),('EmissiveMask',np.repeat(mask[:,:,None],3,axis=2))]:
        path=out/f'T_Tigre_{n}.png'
        if path.exists():raise FileExistsError(path)
        Image.fromarray(a).save(path)
    (out/'ilhas.json').write_text(json.dumps(dict(size=N,maps=maps,padding=PAD,density=val/100),ensure_ascii=False),encoding='utf8')
if __name__=='__main__': paint(BASE/'evidence'/sys.argv[-1])

