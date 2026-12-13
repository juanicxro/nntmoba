"""Paleta, grafismos, campos de escultura em milímetros e mapa térmico. Python externo."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter as blur, distance_transform_edt as distance
from PIL import Image
from forma import P
import look_insignia as badge
BASE=Path(__file__).resolve().parent;N=2048;pi=np.pi
COL={**P,'derme':'B7683F','luz':'D28554','sombra':'773622','labio':'97482E','barba':'291A24','cabelo':'321622',
     'vinho':'761C36','cereja':'57162C','rubi':'90233E','veludo':'43182A','trigo':'EAC5A1','pano':'F2E1CF',
     'prega':'C6A790','corda':'EDCFAB','sola':'E3C4A6','borracha':'4B3637','couro':'503646','biqueira':'3A293C',
     'ouro':'F6AF42','prata':'E2D6D3','ziper':'F0D5B0','ameixa':'3E193E','uva':'58264F','lilas':'803F76',
     'dente':'FFF8E6','pupila':'180F18','iris':'703325','carvao':'3D2931','brasa':'FF7D26'}
def rgb(hexstr):
    return np.array(list(bytes.fromhex(COL.get(hexstr,hexstr))),np.float32)
def bell(x,w=1.):
    return np.exp(-(x/w)**2)
def saturate(x):
    return np.clip(x,0,1)
def smooth(x):
    x=saturate(x);return x*x*(3-2*x)
def radial(x,c,n):
    return (x-c+n*.5)%n-n*.5
def depth(j,c,w=.1):
    return bell(j-c,w)
def to_u8(img):
    return np.clip(img+.5,0,255).astype(np.uint8)
def get(it,k):
    return json.loads((BASE/'evidence'/it/k).read_text(encoding='utf8'))
def partparams(color,name):
    if color in ('derme','labio','luz','sombra'):return .69,0,1
    if color in ('ouro','prata','ziper'):return .335,.785,2
    if name.startswith(('Solado','Cabedal','Lingueta','Couro')):return .744,0,3
    if name.startswith(('Dread','Franja','Tranca','No','Raiz','Cavanhaque','Sobrancelha','Costeleta')):return .825,0,4
    if name.startswith(('Olho','Iris','Boca','Narina','Cilio')):return .42,0,5
    if name.startswith(('Cigarro',)):return .797,0,6
    return .875,0,0
def texture(name,o,layout,front=False):
    m=o['cols'];h=o['rows']
    v,u=np.array(layout['v']),np.array(layout['u'])
    _,__,w,H=layout['front' if front else '0']
    X,Y=np.meshgrid(np.arange(w,dtype=np.float32)+.5,np.arange(H,dtype=np.float32)+.5)
    I=np.interp(X,u,np.arange(m+1)).astype(np.float32);J=np.interp(Y,v,np.arange(h+1)).astype(np.float32)
    col=np.zeros((H,w,3),np.float32)
    rough=np.zeros((H,w),np.float32);metal=rough.copy();kind=rough.copy()
    height=rough.copy();mask=rough.copy();gold=rough.copy()
    if front:
        origin=layout['projection']
        I=X/2+origin[0];J=Y/2+origin[1]
        col[:]=rgb('uva');rough[:]=.876
    else:
        for j in range(h):
            for i in range(m):
                c=o['colors'][j*m+i]
                reg=np.s_[v[j]:v[j+1],u[i]:u[i+1]]
                col[reg]=rgb(c);rough[reg],metal[reg],kind[reg]=partparams(c,name)
    rr=np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8],16))
    fib=rr.normal(size=(H,w)).astype(np.float32)
    paint=blur(fib,2.2)*7.
    macro=blur(fib,7.4)*18.
    angle=I*2*pi/m
    rings=np.array(o['points'])
    if len(rings)==h:rings=np.concatenate([rings,rings[:1]],axis=0)
    t=np.interp(J,np.arange(h+1),rings[:,:,2].mean(1)) if not front else 445.+(J-550)*.9
    anchor=1.044-.054*smooth((t-132.)/433.)-.171*smooth((t-563.)/292.)
    gain=np.ones_like(X)+.007*paint+.009*macro
    micro=np.zeros_like(gain)
    hue=np.zeros_like(col)
    def f(i,j,a,b):
        return bell(radial(I,i,m),a)*bell(J-j,b)
    def warm(z):
        hue[:]+=z[...,None]*[17.1,-6,-4.8]
    def shade(z):
        hue[:]+=z[...,None]*[-10,-6,2.8]
    def stroke(start,end,j0,j1,width,bow,taper=.82,offset=.0):
        nonlocal mask
        # Largura angular contínua, inclusive na costura traseira do antebraço.
        x=((I-start)%m)/(end-start)
        t=saturate(x)
        center=j0+(j1-j0)*t+bow*np.sin(t*pi)+.072*np.sin(2.0*pi*t+offset)*np.sin(t*pi)
        half=width*.5*np.maximum(.001,np.sin(pi*t))**taper*(.91+.22*t)
        d=(J-center)/half
        z=saturate(1.-np.abs(d+.078*np.sin(5*t+offset)))
        # Perfil do carvão à brasa. A faixa de branco fica apenas no interior.
        ember=np.where((z>0)&(x<1),.392+.339*np.power(z,.68)+.41*np.power(z,7.3),0.)
        mask=np.maximum(mask,saturate(ember))
        return np.where((x>0)&(x<1),z,0.)
    if name.startswith('Deltoide'):
        # Feixes anatômicos assimétricos em torno do úmero e do rádio.
        cut=bell(J-4.28-.36*np.sin(angle*2+.65),.27)*bell(radial(I,8.6,14),3.25)
        groove=bell(radial(I,9.03-.34*(J-4),14),.42)*bell(J-3.96,1.63)
        bulge=f(7.85,2.62,1.43,1.59)+f(10.8,2.92,1.53,1.39)+f(6.51,5.76,1.7,1.26)+f(12,5.43,1.55,1.62)
        d=radial(I,.16+.76*(J-10),14)
        fore=bell(d-1.17,1.19)*bell(J-10.9,2.2)+.89*bell(d+1.28,1.16)*bell(J-10.5,2.24)
        tendon=bell(d,.34)*bell(J-10.96,1.76)
        elbow=bell(J-8.22-.28*np.sin(angle*2),.44)
        gain+=.109*bulge-.134*cut-.093*groove-.092*elbow+.083*fore-.084*tendon
        height+=2.75*bulge-1.95*cut-1.42*groove+2.34*fore-1.38*tendon-1.12*elbow
        warm(.82*bell(J-8.3,.97)+.24*bell(J-2.44,1.25))
        shade(groove+elbow+.4*cut)
        rough-=.051*bell(J-2.51,1.41)+.029*bell(J-10.6,1.8)
        stroke(7.15,13.48,2.99,1.31,.91,-.63,.79,.2)
        stroke(5.86,13.53,4.41,4.5,.96,-.91,.71,-1.2)
        stroke(6.11,13.22,6.04,6.56,.85,-1.02,.78,1.5)
        stroke(9.81,15.56,8.74,10.14,.80,-.31,.78,-.1)
        stroke(10.04,16.44,10.02,12.03,.823,-.16,.76,.1)
        stroke(11.53,17.33,11.81,13.41,.779,.061,.92,1.1)
    if name.startswith('Perna'):
        pat=f(7.,5.76,1.25,.84)
        cre=bell(J-6.89+.31*np.cos(angle*3),.21)*bell(radial(I,7,14),2.43)
        quad=bell(radial(I,8.76-.57*(J-3.46),14),1.1)*bell(J-3.6,1.59)
        vast=f(5.12,4.18,.96,1.12)
        calf=f(9.94,9.48,1.43,1.75)+f(3.32,10.1,1.65,1.97)
        ridge=bell(radial(I,6.84-.18*(J-9),14),.62)*bell(J-9.34,2.58)
        crease=bell(radial(I,8.25-.3*(J-9),14),.48)*bell(J-9.74,2.13)
        gain+=.099*pat-.13*cre+.103*quad+.099*vast+.106*calf+.056*ridge-.081*crease-.105*bell(J-2.4,.79)
        height+=2.67*pat-1.51*cre+2.92*quad+1.96*vast+2.62*calf+1.57*ridge-1.28*crease
        warm(.94*f(7.,5.83,2.83,1.48)+.16*bell(J-3.55,.95))
        shade(crease+.81*cre)
        rough-=.043*pat+.019*calf
        stroke(6.25,12.63,4.94,2.12,.844,-.21,.78,.6)
        stroke(7.91,11.54,5.43,3.89,.61,-.28,.82,1.4)
        stroke(5.91,12.96,10.55,7.32,.926,-.15,.78,1.1)
        stroke(6.13,12.49,12.32,9.21,.94,-.19,.79,-.4)
    if name.startswith(('Deltoide','Perna')):
        line=smooth(mask/.33)
        edge=blur(line,1.16)-line
        height+=.28*line-.48*edge
        gain-=.098*edge
        col=col*(1-line[:,:,None])+rgb('31212B')*line[:,:,None]
        hue*=(1-line[:,:,None])
        rough+=.03*line
    if name=='Rosto':
        dx=np.abs(radial(I,0,24))
        orbit=bell(dx-2.51,1.6)*bell(J-5.78,1.02)
        cheek=bell(dx-3.47,1.59)*bell(J-8.24,1.1)
        jaw=bell(dx-5.,1.6)*bell(J-12.6,1.3)
        fold=bell(dx-3.77+.42*(J-9.86),.38)*bell(J-10.38,1.54)
        side=bell(dx-5.1,1.66)*bell(J-7,4.8)
        chin=f(0,13.49,2.,1.18)
        glabella=bell(dx-.76,.29)*bell(J-4,.8)
        gain+=.139*cheek+.081*jaw+.074*chin-.236*orbit-.097*fold-.081*side-.076*glabella
        gain-=.114*bell(J-2.,.86)+.068*f(0,11.46,2.19,.63)
        height+=1.36*cheek-.85*orbit-.48*fold+.89*jaw+.36*chin-.62*glabella
        warm(cheek*.84+.42*bell(dx-4.2,1.71)*bell(J-6.8,1.18)+.28*chin)
        shade(orbit+fold+side*.5)
        rough-=.061*cheek+.02*chin
    if name in ('Nariz','Labio') or name.startswith(('Orelha','Asa','Helice','Concha')):
        z=bell(J-3.27,1.) if name=='Nariz' else np.full_like(X,.84)
        warm(z*1.12);gain+=.067*z-.109*bell(J-h,.83)
        if name=='Nariz':
            height+=.53*f(0,3,1.,1.03)
            rough-=.057*z
    if name.startswith(('Dedo','Polegar')):
        fold=bell(J-5.95+.08*np.cos(angle*3),.156)+.6*bell(J-7.,.115)
        knot=bell(J-4.65,.97)
        gain+=.083*knot-.17*fold-.095*bell(J-2.96,.19)+.042*np.cos(4*angle)
        warm((kind==1)*(.91*knot+.62*bell(J-h,1.21)))
        height+=.65*knot-.54*fold
        col[(J<3)&(kind==0)]=rgb('FBE4CC')
    if name.startswith('Cigarro'):
        mask[J>=4]=1.
        gain-=.4*bell(J-3.75,.27)
        height+=.146*np.sin(X*1.93)*bell(J-3.74,.44)
    if name=='Clavicula_Regata':
        front_light=np.clip(np.cos(angle),0,1)**2
        garment=J>=4.
        rib=np.cos(angle*80+.18*np.sin(J*2))
        abs_fold=bell(J-9.03+.22*np.cos(6*angle),.275)+.77*bell(J-10.56+.1*np.cos(angle*5),.3)+.68*bell(J-12.12+.13*np.cos(angle*5),.26)
        chest=bell(J-7.39,1.46)*bell(np.abs(radial(I,0,m))-1.15,1.27)
        neck=bell(np.abs(radial(I,0,m))-.53-.53*(J-2.4),.32)*bell(J-2.95,.92)
        seam=bell(J-4.7,.17)+bell(J-5.53,.16)
        gain+=front_light*(.066*chest-.125*abs_fold-.065*bell(np.sin(angle),.055)-.126*neck)
        gain+=garment*(.022*rib+.012*np.cos(2*angle*80)-.099*seam)-.12*bell(J-1.3,.52)
        height+=front_light*(2.84*chest-1.78*abs_fold-.92*bell(np.sin(angle),.063)-1.16*neck)
        height+=garment*(.224*rib+.53*seam)
        micro+=.115*rib*garment
        warm(.31*neck)
    if name=='Cos_elastico':
        flex=np.cos(106*angle+.19*np.sin(J*1.54))
        boundary=bell(np.sin(J*pi),.21)
        gain+=.05*flex+.024*np.sin(angle*47)+.039*np.cos(2.4*Y)-.098*boundary
        height+=.35*flex-.47*boundary
        micro+=.185*flex
    if name.startswith('Calçao'):
        if front:
            st=1 if name.endswith('L') else -1
            # Dobras inclinadas partindo do cós e da abertura lateral.
            dx=(I-(411 if st>0 else 307))*st
            dy=(J-507)
            gold=badge.symbol(layout,name[-1])[0].astype(np.float32)/255.
            pinch=np.cos((dx-dy*.20)*.481)*bell(dy,25.)
            pull=bell(dy-53+.53*(dx-38),3.6)*bell(dx-51.,18.1)
            fold=bell(dy-63+ .44*(dx-38),5.4)*bell(dx-53.,24.)
            luster=.052*np.sin(.101*dx+.034*dy)*np.cos(.11*dy-.044*dx)
            gain+=.095*pinch-.149*pull+.093*fold+luster-.078*bell(dy,11.)
            height+=1.10*pinch-1.64*pull+1.24*fold+.54*gold
            rough+=.014*np.sin(dx*.35)*bell(dy,18.)
        else:
            gold=badge.base(o,layout).astype(np.float32)/255.
            p=.32*np.cos(9*angle-1.62*J)+.55*np.sin(21*angle+.67*J)
            pull=bell(J-4.38+1.1*np.abs(I-5),.27)*bell(I-5,1.61)
            gain+=.096*p*bell(J-1.,1.81)-.106*pull-.103*bell(J-7.99,.27)-.061*bell(J-5.93,.21)
            height+=1.55*p*bell(J-.92,2.3)-1.5*pull+.7*gold
        col=rgb('uva')*(1-gold[:,:,None])+rgb('ouro')*gold[:,:,None]
        if not front:col[J>8.]=rgb('ameixa')
        rough=.884*(1-gold)+.327*gold;metal=.789*gold
        kind=np.where(gold>.5,2,0)
        gain+=.092*(gold-blur(gold,1.65))+.034*gold*np.sin(.127*X-.04*Y)

    if name in ('Jaqueta','Capuz') or name.startswith('Lapela'):
        th=np.minimum(I,m-I)
        layer=np.sin(2.42*I+.48*J)+.36*np.cos(4.96*I-.85*J)
        if name=='Jaqueta':
            vfold=bell(th-5.12+.26*np.cos(J*1.13),.35)*bell(J-7.33,3.68)
            pushed=bell(J-9.4+.54*(th-6.83),.25)*bell(th-6.65,1.95)
            ridge=bell(J-9.79+.59*(th-6.83),.36)*bell(th-6.65,1.7)
            stitch=bell(J-10.68,.059)*np.maximum(0,np.cos(X*.94))
            seam=bell(th-3.63,.21)
            wear=bell(J-10.82,.16)+.64*bell(th-3.27,.21)
            gain+=.048*layer-.152*vfold-.214*pushed+.095*ridge+.163*wear+.162*stitch-.12*seam
            height+=1.19*layer-1.81*vfold-2.86*pushed+2.34*ridge+.82*stitch+.96*wear-.83*seam
            # Pano cobre o zíper antigo, o novo trilho fica em relevo.
            tape=(th>=1)&(th<3)&(J>=3)
            col[tape]=rgb('veludo');rough[tape]=.883;metal[tape]=0;kind[tape]=0
            gain+=.081*np.cos(Y*1.46)*tape
            scuff=(bell(th-5.8+.29*(J-9.72),.062)*bell(J-9.78,.61)+
                   bell(th-6.12-.12*(J-9.9),.04)*bell(J-9.89,.34))
            gain+=.295*scuff
        elif name.startswith('Lapela'):
            seam=bell(I-2.78+.24*np.cos(J),.26)
            press=bell(I-4.06+.25*J,.52)*bell(J-2.83,1.93)
            ridge=bell(I-1.58,.49)
            gain+=.07*layer-.138*seam-.126*press+.117*ridge
            height+=1.84*ridge-1.8*seam-1.52*press+.89*layer
        else:
            ridge=bell(J-4.54+.28*np.cos(.74*I),.7)
            dart=bell(I-7,.095)
            gain+=.049*layer+.123*ridge-.135*dart-.162*bell(J-6.12,.49)
            height+=2.13*ridge-1.17*dart+1.35*layer-1.1*bell(J-6.12,.45)
    if name.startswith('Trilho'):
        teeth=np.tanh(np.cos(Y*1.14)*2.8)
        height+=.73*teeth;gain+=.235*teeth
        rough+=.018*teeth;micro+=.27*teeth
    if name.startswith(('Dread','Tranca','Franja')):
        g=angle*3.0+1.27*J+.21*np.sin(2*angle-.64*J)
        vein=np.cos(g)+ .44*np.sin(2*g-.86)+.21*np.cos(4*g+.28)
        lock=bell(np.sin(1.85*J-.48*angle),.28)
        gain+=.095*vein+.028*np.cos(11*angle+.51*J)+.016*paint-.092*lock-.22*bell(J,.83)-.074*bell(J-h,.73)
        height+=1.04*vein-.85*lock+.173*np.cos(7*angle+.65*J)
        micro+=.097*np.cos(10*angle+.42*J)
        hue[:,:,0]+=3.*np.sin(5*angle+.18*J)
    if name in ('Cavanhaque','Raiz') or name.startswith(('Costeleta','Sobrancelha')):
        thread=np.cos(12.*angle+.78*J)
        gain+=.068*thread+.041*macro
        height+=.24*thread
    if name.startswith(('Fita','Bandagens','Laco','Meia','Vies')):
        if name.startswith('Fita'):
            lip=bell(J-1.04,.47)+.8*bell(J-2.98,.47)
            trench=bell(J-.75,.46)+bell(J-3.47,.36)
            tension=bell(J-1.5-.23*np.sin(3*angle),.22)
            gain+=.068*lip-.141*trench-.067*tension+.028*np.cos(6*angle+J*.3)
            height+=.36*lip-.42*trench-.37*tension
        elif name.startswith('Bandagens'):
            gain-=.025+.086*bell(J-h,.52)
            height+=.31*np.sin(4.6*J+angle)
        else:
            gain+=.043*np.cos(3*angle+J*.27)
        gain+=.019*np.sin(1.63*Y+.23*np.sin(angle*2))
    if name.startswith(('Solado','Cabedal','Lingueta','Couro')):
        side=np.abs(radial(I,0,m))
        if name.startswith('Solado'):
            grime=bell(J-1.,1.44)
            grip=bell(np.sin(11*angle+.062*J),.2)*bell(J-1.23,.95)
            gain-=.085*grime+.047*grime*paint+.04*grime*macro+.112*grip
            hue[:,:,0]+=grime*3.
            height-=1.16*grip
            gain+=.087*bell(J-4.88,.49)
        if name.startswith('Cabedal'):
            panel=bell(side-1.75-.43*(J-2.8),.132)*bell(J-2.9,1.77)
            track=bell(J-1.76,.106)+bell(J-5.67,.12)
            stitch=(track+.76*panel)*smooth(2.7*np.sin(1.02*X-.5*Y))
            gain+=.29*stitch-.13*panel-.096*track+.12*bell(J-6.73,.29)
            height+=.79*stitch-.62*panel-.47*track
            micro+=.29*stitch
            # Pespontos e ilhoses laterais.
            for j in [2.98,3.63,4.26,4.97]:
                dist=np.sqrt(((side-1.43+.128*(j-3.))/.20)**2+((J-j)/.213)**2)
                ring=bell(dist-1.,.35)
                col=col*(1-ring[:,:,None])+rgb('prata')*ring[:,:,None]
                metal+=.703*ring;rough-=.396*ring
                height+=.84*ring;gain-=.36*bell(dist,.55)
        if name.startswith('Lingueta'):
            gain+=.061*np.sin(1.16*I)-.105*bell(J-.62,.14)
            height+=.53*bell(J-.66,.16)
    # Panos com trama controlada em escala de texel. As cavidades recebem tinta por oclusão no acabamento.
    weave=.5*np.sin(2.22*X+.46*Y)+.5*np.sin(2.02*Y-.34*X)
    gain+=(kind==0)*(.011*weave+.006*fib)+(kind==1)*.003*fib
    micro+=(kind==0)*(.052*weave+.022*paint)+(kind==3)*.032*paint
    rough+=.008*paint+.006*weave*(kind==0)+.007*macro
    for i,lo,hi in [(0,.82,.92),(1,.62,.72),(2,.28,.38),(3,.65,.8)]:
        k=(kind==i)
        if i==3:k=k&(metal<.1)
        rough[k]=np.clip(rough[k],lo,hi)
    alb=(col*gain[:,:,None]+hue)*np.asarray(anchor)[...,None]
    # As pontas nas emendas não recebem saliências artificiais.
    if front:
        height*=.83
    return dict(albedo=to_u8(alb),rough=rough,metal=metal,mask=mask,height=height,micro=micro,kind=kind,anchor=anchor)
def draw(it,src):
    out=BASE/'evidence'/it
    data=get(src,'A_atlas.json')
    a=dict(albedo=np.zeros((N,N,3),np.uint8),kind=np.full((N,N),255,np.uint8))
    a['albedo'][:]=rgb('362036')
    for n in ('rough','metal','height','mask','micro','anchor'):
        a[n]=np.full((N,N),.88 if n=='rough' else 0.,np.float32)
    area=np.zeros((N,N),np.uint8);ids=np.zeros((N,N),np.int16)
    def put(box,img,index):
        x,y,w,h=box
        sl=np.s_[y-5:y+h+5,x-5:x+w+5]
        assert not np.any(area[sl])
        area[sl]+=1;ids[sl]=index
        for key,v in img.items():
            if np.isscalar(v) or v.ndim==1:a[key][sl]=v
            else:a[key][sl]=np.pad(v,[(5,5),(5,5)]+([(0,0)] if v.ndim==3 else []),mode='edge')
    names=['']
    for n,o in data['parts'].items():
        names.append(n)
        cell=data['maps'][n]
        put(cell['0'],texture(n,o,cell),len(names)-1)
        if o['caps']:
            for j in (1,2):
                c=o['colors'][j-3];rough,metal,kind=partparams(c,n)
                anchor=1.044-.054*smooth((np.array(o['points'][0 if j==1 else -1])[:,2].mean()-132.)/433.)-.171*smooth((np.array(o['points'][0 if j==1 else -1])[:,2].mean()-563.)/292.)
                put(cell[str(j)],dict(albedo=to_u8(rgb(c)*anchor),rough=rough,metal=metal,kind=kind,anchor=anchor,mask=float(c=='brasa')),len(names)-1)
        if 'front' in cell:put(cell['front'],texture(n,o,cell,True),len(names)-1)
    # Calcular o campo de elevação separado da cor original.
    stats=dict(relief_mm=[float(a['height'].min()),float(a['height'].max())],islands_padding_overlap=int((area>1).sum()),coverage=int(area.sum()),
          active=[names[i] for i in np.unique(ids[a['mask']>0])],gradation={n:float(a['anchor'][ids==names.index(n)].mean()) for n in ['Solado.L','Perna.L','Bandagens.R','Dread_00']})
    with open(out/'B_fields.json','x',encoding='utf8') as h:json.dump(stats,h,ensure_ascii=False,indent=2)
    with open(out/'B_relief.npy','xb') as f:np.save(f,a.pop('height').astype('f4'))
    with open(out/'B_pigment.npz','xb') as f:np.savez_compressed(f,**a,ids=ids,names=names)
    print(stats)
if __name__=='__main__':draw(*sys.argv[-2:])

