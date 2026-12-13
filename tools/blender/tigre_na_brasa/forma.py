"""Geometria autoral. Coordenadas de desenho no plano frontal, profundidade positiva para trás."""
from math import *
import numpy as np

P = {
 'derme':'af5c33','luz':'d88650','sombra':'853f29','labio':'984830','cabelo':'321925',
 'barba':'2b1c21','vinho':'711932','rubi':'92203c','cereja':'59162b','veludo':'481b32',
 'trigo':'f0ca9f','ouro':'eda741','uva':'54234f','ameixa':'3b163c','lilas':'713064',
 'pano':'f6e6d5','prega':'c2a38d','corda':'f5dcba','sola':'e3c4a9','borracha':'533d40',
 'couro':'493240','biqueira':'352534','dente':'fff3d8','pupila':'211320','iris':'894327',
 'prata':'e4dada','brasa':'ce5220','filtro':'c37b38','ziper':'e7c4a3','carvao':'3e2a29'
}
pecas=[]
def unit(a):
    a=np.array(a,dtype=float)
    return a/max(np.linalg.norm(a),1e-12)
def sig(a,k=1):
    return copysign(abs(a)**k,a)
def circle(n,phase=0):
    return [2*pi*i/n+phase for i in range(n)]
def side(s):
    return '.L' if s==1 else '.R'
def grid(name,group,rows,paint,closed=True,caps=True,sharp=()):
    a=np.array(rows,dtype=float)
    h,n=a.shape[:2]
    m=n if closed else n-1
    faces=[]; mats=[]; uv=[]
    def add(indices,col,st):
        faces.append(indices); mats.append(col); uv.append(st)
    for j in range(h-1):
        for i in range(m):
            k=(i+1)%n
            c=paint(j,i) if callable(paint) else paint[j] if not isinstance(paint,str) else paint
            add([j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i],c,[(i,j),(i+1,j),(i+1,j+1),(i,j+1)])
    if closed and caps:
        for r,c in [(0,mats[0]),(h-1,mats[-1])]:
            add(list(range(r*n,r*n+n)),c,[(i,r) for i in range(n)])
    obj=dict(name=name,group=group,pts=a.reshape((-1,3)),faces=faces,mats=mats,uv=uv,
             dims=(m,h-1),sharp=sharp,n=n,closed=closed,caps=caps and closed)
    pecas.append(obj)
    return obj
def lathe(name,g,rows,n,col,power=1,warp=None,phase=0,sharp=()):
    rings=[]
    for j,(x,y,t,rx,ry) in enumerate(rows):
        ring=[]
        for a in circle(n,phase):
            p=(x+rx*sig(sin(a),power),y-ry*sig(cos(a),power),t)
            ring.append(warp(*p,j,a) if warp else p)
        rings.append(ring)
    return grid(name,g,rings,col,sharp=sharp)
def tube(name,g,path,n,col,ref=(0,-1,0),width=1,spin=0,flute=0,sharp=()):
    xyz=np.array([p[:3] for p in path],float)
    rings=[]
    prev=unit(ref)
    for j,p in enumerate(path):
        tang=unit(xyz[min(j+1,len(path)-1)]-xyz[max(0,j-1)])
        v=unit(np.cross(tang,prev))
        if not v.any(): v=unit(np.cross(tang,[1.,0,0]))
        u=unit(np.cross(v,tang))
        prev=u
        rings.append([xyz[j]+p[3]*(u*cos(a)+width*v*sin(a))*(1+flute*cos(a*3+j*1.3)) for a in circle(n,spin*j)])
    return grid(name,g,rings,col,sharp=sharp)
def oval(name,g,center,radii,col,n=8,bands=5,rot=0):
    x,y,t=center
    rx,ry,rz=radii
    def warp(X,Y,T,j,a):
        return x+(X-x)*cos(rot)-(T-t)*sin(rot),Y,t+(X-x)*sin(rot)+(T-t)*cos(rot)
    return lathe(name,g,[(x,y,t+rz*sin(v),rx*cos(v),ry*cos(v)) for v in np.linspace(-1.36,1.36,bands)],n,col,warp=warp)
def mirror(rows,s):
    return [(s*x,y,t,*r) for x,y,t,*r in rows]
def ring(name,g,ctr,axes,r,thick,col,n=12,k=5):
    u,v=map(unit,axes)
    w=unit(np.cross(u,v))
    rings=[]
    for a in circle(n):
        d=u*cos(a)+v*sin(a)
        rings.append([np.array(ctr)+(r+thick*cos(b))*d+w*thick*sin(b) for b in circle(k)])
    obj=grid(name,g,rings+[rings[0]],col,caps=False)
    obj['faces']=[[i%(n*k) for i in f] for f in obj['faces']]
    obj['pts']=obj['pts'][:n*k]
    return obj

def torso():
    # Regata e decote. O mesmo perfil faz a transição para clavícula e pescoço.
    profiles=[(0,3,116,32,33),(0,4,150,34,35),(0,5,174,40,43),
      (0,3,190,78,54),(0,1,201,99,62),(0,0,205,107,66),
      (0,-1,211,101,69),(0,-3,245,101,82),(0,0,263,99,79),
      (0,3,278,97,71),(0,1,304,89,65),(0,2,329,82,63),
      (0,1,342,82,64),(0,1,351,83,63),(0,1,375,78,59)]
    def anatomy(x,y,t,j,a):
        f=max(0,cos(a))
        if 3<=j<=6: t+= (13 if j>=4 else 9)*f**5
        if 5<=j<=8: y+=5*max(0,1-abs(x)/25)*f
        if j==8: t+=6*f*abs(sin(a*2))
        if 10<=j<=13: y+=3*cos(a*8)*f**3
        return x,y,t
    lathe('Clavicula_Regata','Tronco',profiles,24,['derme']*4+['prega','pano']+['pano']*8,.94,anatomy)
    # Painéis da jaqueta, costura traseira contínua e revel virado na frente.
    # t, abertura, prof. frente, largura, costas
    drape=[(164,50,-19,77,60),(179,54,-42,101,75),(194,62,-61,118,82),
           (211,65,-72,116,84),(232,56,-84,111,86),(253,48,-87,110,86),
           (280,43,-80,106,81),(308,44,-77,101,78),(346,50,-75,111,79),
           (372,54,-75,121,82),(387,56,-76,115,82),(412,60,-77,124,82)]
    rows=[]
    for j,(t,d,y,w,b) in enumerate(drape):
        half=[(d+5,y+12),(d,y+3),(d,y-1),(d+4,y-2),(d+10,y-2),
              (d+(w-d)*.48,y+5),(w-9,y*.69),(w-3,y*.50),(w+1,-16),
              (w,9),(w-4,b*.5),(w*.78,b*.82),(w*.49,b*.94),(w*.23,b*.99),(0,b)]
        rr=[]
        for i,(x,Y) in enumerate(half):
            z=t
            if j in (2,3,4,5,6) and 6<=i<=10:
                x+=[2,0,-2,-1,0][j-2]
                Y+=(-6 if i<8 else 5) if j in (3,4) else 0
            if j>=7 and i in (5,7,11): Y+= (5 if i<8 else -4)
            if j==11: z+=[4,5,5,4,2,-4,-14,-9,4,-1,-12,-6,-15,-13,-10][i]
            if j==10 and i in (7,9): x-=10
            if i==0: z+=(-4 if j==11 else 3)
            rr.append((x,Y,z))
        rows.append(rr+[(-x,y,t) for x,y,t in rr[-2::-1]])
    def dye(j,i):
        k=min(i,27-i)
        if k==0: return 'veludo'
        if k in (1,2) and j>=3: return 'ziper'
        if k==3: return 'cereja'
        if k in (6,10) and j>=7: return 'cereja'
        return 'vinho'
    grid('Jaqueta','Tronco',rows,dye,False,False)
    for s in (-1,1):
        # Lapelas dobradas sobre os ombros
        panel=[
          [(65,-76,228),(76,-78,211),(90,-68,211),(97,-60,225)],
          [(55,-62,192),(69,-74,193),(89,-66,184),(111,-45,181)],
          [(47,-31,164),(65,-40,159),(83,-35,169),(107,-12,173)],
          [(39,9,151),(62,6,150),(76,14,154),(93,27,173)],
          [(28,59,155),(54,62,152),(69,65,159),(92,70,186)]]
        grid('Lapela'+side(s),'Tronco',[mirror(r,s) for r in panel],lambda j,i:['vinho','rubi','vinho'][i],False,False)
        tube('Cursor'+side(s),'Tronco',mirror([(59,-80,399,3),(62,-81,407,4),(64,-81,420,3.4)],s),5,'prata',width=.55)
    hood=[]
    for j,(t,w,y,bend) in enumerate([(151,56,41,6),(151,70,63,17),(159,82,87,20),
               (168,95,105,30),(179,102,108,44),(184,99,103,51),(189,95,100,46),(195,94,102,54),(201,88,94,60),(206,79,80,46),(207,65,65,38)]):
        hood.append([(w*k,y-(y-11)*abs(k)**3.5+10*(1-k*k),t+bend*(1-abs(k)**1.35)) for k in np.linspace(-1,1,15)])
    grid('Capuz','Tronco',hood,['veludo','cereja','rubi','vinho','vinho','cereja','vinho','vinho','cereja','cereja'],False,False)

def shorts():
    belt=[(0,1,t,w,d) for t,w,d in [(357,84,66),(361,88,69),(365,89,69),
       (372,89,69),(379,90,70),(387,91,71),(391,92,71),(396,92,70)]]
    lathe('Cos_elastico','Bacia',belt,32,['ameixa','uva','ouro','uva','ouro','uva','ameixa'],.9,sharp=[1,6])
    # Pernas unidas no gancho por costura sagital. A seção inferior abre num V no lado externo.
    for s in [-1,1]:
        rows=[]
        for j,(t,c,w,d) in enumerate([(389,41,48,67),(399,44,50,71),(419,47,54,75),
                  (443,49,59,80),(468,52,61,77),(490,56,62,74),(515,58,65,73),
                  (528,59,67,74),(530,59,67,74),(526,59,63,69),(509,59,61,67)]):
            rr=[]
            for i,a in enumerate(circle(20)):
                x=c+w*sig(sin(a),.91); y=2-d*sig(cos(a),.94)
                if j<=3 and 11<=i<=19:
                    f=(i-10)/10
                    x=.255*(w+c) if i in (11,19) else 0
                    y=1+d*(copysign(.981,1-2*f) if i in (11,19) else (1-2*f)/.6)
                elif j<=3:
                    u=.495+(pi-.99)*i/10
                    x=(c+w)*sin(u)
                    y=1-d*cos(u)
                if j>=4:
                    x=max(.1,x) if j==4 else max(.75,x)
                z=t
                if j>=4:
                    z-=((x-c)*.13+max(0,1-abs(i-5)/1.13)*36)*[.27,.58,.86,1,1,1,.88][j-4]
                    y-= (j-4)*1.25
                rr.append((s*x,y,z))
            rows.append(rr)
        def dye(j,i):
            if j>=8:return 'ameixa'
            if j>=6 or i in (4,5) and j>=5: return 'ouro'
            return 'uva'
        grid('Calçao'+side(s),'Coxa'+side(s),rows,dye,caps=False,sharp=[8])


def limbs(s):
    suf=side(s); g='Perna'+suf; ga='Braco'+suf
    def muscle(x,y,t,j,a):
        outer=sin(a)
        if 1<=j<=4:
            t+=(-11*outer if j==3 else 0)
            y-=max(0,cos(a))**2*7*abs(sin(2*a+.6))
        if 5<=j<=8: y-=8*max(0,cos(a))**6
        if 8<=j<=13:
            x+=3*sin(a*2+1.2); t-=outer*7
            y+=4*cos(2*a+.6)
        return x*s,y,t
    lathe('Perna'+suf,g,[(48,3,435,42,45),(53,0,470,51,58),(60,-2,510,55,61),
          (65,-3,537,51,55),(69,-5,560,43,48),(73,-7,577,38,41),(74,-9,588,37,39),
          (75,-6,603,37,38),(76,2,620,41,41),(78,9,638,47,48),(81,11,656,48,50),
          (83,9,675,44,45),(86,6,697,35,38),(89,3,720,29,31),(90,0,750,27,28)],14,'derme',warp=muscle,phase=-pi)
    rings=[]
    for j,(x,y,t,w,d,degrees) in enumerate([(94,0,204,12,19,41),(111,0,217,39,41,43),
                (125,0,234,47,51,44),(136,0,249,46,50,43),(143,1,265,39,43,42),
                (151,0,277,40,46,41),(160,-1,289,40,43,41),(169,0,302,33,36,42),
                (178,0,312,32,33,44),(186,-3,321,34,36,45),(195,-6,331,37,41,46),
                (206,-11,343,37,41,45),(217,-14,356,33,37,43),(231,-18,371,28,31,42),
                (241,-21,383,22,22,42),(250,-22,395,21,21,40)]):
        rr=[]; b=radians(degrees)
        for a in circle(14,-pi):
            dr=w*sin(a)
            dt=0
            if j==4: dt=4*sin(a*2)
            if 5<=j<=6 and cos(a)>0: dr-=5*cos(a)
            if 10<=j<=12: dr+=4*cos(a+.3)
            rr.append((s*(x+cos(b)*dr),y-d*cos(a)*(1+.055*cos(3*a+.6)),t-sin(b)*dr+dt))
        rings.append(rr)
    grid('Deltoide_Biceps_Ulna'+suf,ga,rings,'derme')
    # Faixas sobrepostas e mão aberta, polegar em oposição
    rows=[]
    for j,(x,t,w,d,b) in enumerate([(230,371,29,32,42),(231,373,32,34,42),(238,383,31,31,42),
           (239,384,29,30,42),(240,386,31,31,42),(247,396,29,29,42),(248,398,27,27,42),
           (249,399,29,28,40),(256,411,29,27,34),(261,422,33,26,29),(267,436,36,25,24),
           (272,450,37,22,22),(273,454,35,20,22)]):
        b=radians(b); rr=[]
        for a in circle(12,-pi):
            k=sin(a)
            z=t-w*k*sin(b)+(3*k if j in [2,3,5,6] else 0)
            rr.append((s*(x+w*k*cos(b)),-20-min(9,j)-d*sig(cos(a),.84),z))
        rows.append(rr)
    grid('Bandagens'+suf,'Palma'+suf,rows,['prega','pano','prega','pano','pano','prega','pano','pano','pano','pano','pano','prega'])
    for j,c in enumerate([[(230,-35,406,3),(246,-47,413,5),(263,-56,422,6),(281,-51,435,6),(303,-32,440,3)],
                          [(234,-37,441,3),(252,-51,435,5),(269,-55,431,6),(288,-50,420,5),(293,-36,411,4)]]):
        tube('Fita_%d'%j+suf,'Palma'+suf,mirror(c,s),5,'pano',width=1.28)
    for i in range(4):
        x0=249+15.6*i; z0=459-6*i
        reach=[43,52,55,48][i]
        dx=[9,15,22,27][i]
        path=[(x0+dx*u,-30-5*u+5*u*u,z0+u*reach,r) for u,r in [(-.24,9.1),(.05,9.2),(.14,8),(.5,8.1),(.8,7.9),(.94,7),(1,4.8)]]
        tube('Dedo%d'%i+suf,'Dedo%d'%i+suf,mirror(path,s),7,['pano','prega','derme','derme','derme','derme'])
    tube('Polegar'+suf,'Polegar'+suf,mirror([(276,-35,419,15),(288,-45,424,15),(299,-49,431,13),
           (303,-50,434,11),(311,-50,440,10),(321,-46,443,9),(327,-44,442,5)],s),8,['pano','pano','prega','derme','derme','derme'])

def shoes(s):
    suf=side(s);g='Tenis'+suf
    def local(x,y,z):
        return s*(91+x-.092*y),y+.092*x,z
    def band(name,rings,col,n=16,sharp=()):
        shape=[]
        for j,(t,y,w,d,p) in enumerate(rings):
            row=[]
            for a in circle(n):
                X=w*sig(sin(a),p)*(1+.09*cos(a));Y=y-d*sig(cos(a),p)
                Z=t
                if name=='Solado':
                    Z-=max(0,-Y-88)*.22
                    if j>=4 and abs(Y+18)<27: Z-=8
                if name=='Cabedal':
                    if j<3: Z-=max(0,-Y-90)*.16
                    if j in [3,4,5]: Z-=max(-1,min(1,Y/45))*9
                row.append(local(X,Y,Z))
            shape.append(row)
        grid(name+suf,g,shape,col,sharp=sharp)
    band('Meia',[(716,1,35,36,.94),(719,1,36,37,.94),(729,1,37,38,.94),
          (731,1,34,36,.94),(746,2,35,36,.94),(772,1,31,34,.94)],['sola','pano','prega','pano','corda'],12)
    band('Solado',[(866,-30,53,102,.58),(864,-30,60,106,.57),(855,-30,61,107,.57),
          (850,-30,62,108,.57),(843,-30,62,107,.59),(834,-31,60,105,.62),(831,-31,58,103,.62)],
          lambda j,i:'borracha' if j<=1 or (j==2 and i in (0,7,8,15)) else ('prega' if j==3 else 'sola'),sharp=[1,2,4,5])
    def upper(j,i):
        if j<2 and i in (0,1,14,15):return 'corda'
        if j==2 and i in (0,15):return 'biqueira'
        if j>=3 and i in (3,4,11,12):return 'vinho'
        if j==5:return 'cereja'
        if j>=6:return 'vinho'
        return 'couro'
    band('Cabedal',[(840,-31,57,102,.63),(824,-33,56,102,.65),(810,-33,54,99,.65),
                    (797,-29,51,82,.72),(778,-7,47,64,.79),(761,0,44,49,.85),
                    (755,1,47,51,.85),(743,1,46,49,.85),(742,2,38,42,.86)],upper,sharp=[5,7])
    tube('Lingueta'+suf,g,[(*local(0,y,t),r) for y,t,r in [(-38,731,8),(-43,740,10),(-51,767,10),(-69,787,9),(-96,804,8)]],8,
        lambda j,i:'sola' if i in (0,7) else 'cereja',width=2.65)
    for a in [-1,1]:
        tube('Couro'+str(a)+suf,g,[(*local(a*x,y,t),r) for x,y,t,r in [(29,50,795,3),(44,31,804,6),(50,3,823,7),(51,-31,830,4)]],5,'sola',ref=(1,0,0),width=1.6)
    for i in range(4):
        z=768+11*i; y=[-56,-71,-88,-108][i]
        a=(-1)**i
        tube('Laco'+str(i)+suf,g,[(*local(x,y+dy,z+d*a),r) for x,dy,d,r in [(-33,12,7,3.3),(-20,0,4,4.3),(0,-4,-2,4.2),(21,0,-5,4),(32,12,-6,3)]],5,'pano')


def head():
    g='Head'
    # Perfil testa, órbita, zigoma, plano da boca e mandíbula. Distribuição mais densa à frente.
    outline=[(47,20,-19,29),(60,36,-38,42),(76,42,-46,47),(86,43,-48,49),
             (96,43,-53,49),(101,42,-51,48),(106,41,-47,48),(111,41,-49,47),
             (116,42,-52,45),(121,40,-53,42),(127,39,-56,37),(132,37,-56,32),
             (138,35,-55,23),(144,32,-57,10),(150,26,-58,-5),(155,17,-55,-21),(158,8,-49,-33)]
    def surface(x,t):
        w,f,b=[np.interp(t,[a[0] for a in outline],[a[i] for a in outline]) for i in [1,2,3]]
        return float(f+(b-f)*.5*(1-sqrt(max(0,1-(abs(x)/w)**2.5))))
    def point(x,t,bias=0):
        return x,surface(x,t)-bias,t
    rows=[]
    for j,(t,w,f,b) in enumerate(outline):
        rr=[]
        for i in range(24):
            a=i*pi/16 if i<=8 else (2*pi+(i-24)*pi/16 if i>=16 else pi+(i-12)*pi/8)
            x=w*sin(a)
            y=surface(x,t) if cos(a)>0 else f+(b-f)*(.5-.5*cos(a))
            z=t
            if j>=10: z-=max(0,1-cos(a))*min(12,(j-10)*3)
            if j in (4,5,6,7): z-=abs(sin(a))*3.5
            rr.append((x,y,z))
        rows.append(rr)
    grid('Rosto',g,rows,'derme')
    nose=[(98,3,-52,-43),(105,4,-56,-43),(113,5,-62,-44),(118,9,-69,-48),
          (121,9.5,-67,-47),(124,4,-57,-49)]
    lathe('Nariz',g,[(0,(b+f)*.5,t,w,(b-f)*.5) for t,w,f,b in nose],10,'derme',.82)
    for s in [-1,1]:
        suf=side(s)
        oval('Asa'+suf,g,(s*6.4,-55.5,119.8),(4,4,3.3),'derme',7,4)
        oval('Narina'+suf,g,(s*6.3,-59,121.2),(2.6,1.4,.88),'sombra',6,3,-.26*s)
        # Sobrancelha em cunha e canto externo elevado
        def feature(name,coords,col):
            grid(name+suf,g,[[point(s*x,z,b) for z,b in pairs] for x,*pairs in coords],col,False,False)
        feature('Olho',[(6,(105,3),(105.2,3.4),(105.6,3)),(12,(103.8,3),(105,3.7),(107.1,3)),
                 (18,(102.2,3),(104,4),(107.4,3)),(23,(101.6,3),(104,4),(106.1,3)),
                 (29,(102,3),(102.4,3),(103,3))],'dente')
        # Íris integrada na face anterior do olho
        for q,(radius,color) in enumerate([(3.3,'barba'),(2.1,'pupila'),(.78,'dente')]):
            cx=16.2*s+(-.95 if q==2 else 0);cz=104.26-(.88 if q==2 else 0)
            oval('Iris'+str(q)+suf,g,(cx,surface(cx,cz)-4.1-.57*q,cz),(radius,.97,radius*.96),color,9 if not q else 7,4)
        feature('Cilio',[(5,(104,4),(105.9,4)),(12,(101.9,4.8),(104.7,5.1)),(19,(100.5,5),(103,5)),
                 (25,(100.4,4),(102.8,4)),(31,(100.2,3),(100.4,3))],'barba')
        feature('Palpebra',[(10,(107,3),(107.5,3)),(18,(107,3),(108.5,3)),(24,(105.1,3),(106.6,3)),(29,(102.5,3),(103,3))],'sombra')
        feature('Sobrancelha',[(3,(97.4,2),(100,4),(103.4,4)),(8,(96.7,4),(100,6),(104,5)),
                 (16,(94.4,3),(97.4,6),(101,5)),(25,(89.8,2),(93.4,5),(98,4)),
                 (29,(89,3),(92,4),(96,3)),(35,(96,2),(96.5,2),(97,2))],'barba')
        oval('Orelha'+suf,g,(s*41,-.4,114),(9,11,15),'derme',9,6,.25*s)
        oval('Concha'+suf,g,(s*45.4,-7.2,114),(4.7,4,9),'sombra',8,4,.25*s)
        tube('Helice'+suf,g,mirror([(41,-11,116,2),(44,-12,110,2),(48,-10,109,2),(49,-8,114,1.7),(45,-8,121,1)],s),5,'luz')
        ring('Argola'+suf,g,(s*39,-4,134),[(.7*s,.71,0),(0,0,1)],8.25,2.4,'prata')
        tube('Costeleta'+suf,g,mirror([(39,-14,81,6),(41,-17,91,6),(40,-18,102,5),(39,-20,114,2)],s),6,'cabelo')
    tube('Piercing',g,[(*point(-x,t,b),r) for x,t,b,r in [(24,90,4,1.2),(26,94,6,1.65),(28,98,4,1.3)]],6,'prata')
    # Sorriso assimétrico
    smile=[(-22,124.5),(-19,128.3),(-12,130),(-3,130.3),(5,130.2),(13,129.6),(20,126.9),(22,123.4)]
    grid('Sorriso',g,[[point(x,t-1,2),point(x,t+.9,2.4),point(x,t+(1.35 if i!=6 else 2),1.5)] for i,(x,t) in enumerate(smile)],['sombra','barba','barba','barba','barba','barba','sombra'],False,False)
    grid('Boca',g,[[point(x,t,2.75),point(x,t+h,2.7)] for x,t,h in [(0,130,0.2),(8,129.6,1.5),(15,128.4,1.6),(20,126.6,.1)]],'dente',False,False)
    tube('Labio',g,[(*point(x,t,1),r) for x,t,r in [(-14,133,.25),(-4,134,1.5),(6,134,1.5),(14,132,.25)]],5,'labio')
    beard=[]
    for x,t in [(0,139),(4,143),(8,145),(13,148),(17,146),(19,143)]:
        beard.append([point(x,t,2),point(x,151-abs(x)*.21,3.8),point(x,158-abs(x)*.25,3.7),(x*.95,-45+abs(x)*.33,161-abs(x)*.31),(x*.7,-31,149-abs(x)*.3)])
    grid('Cavanhaque',g,[[(-x,y,t) for x,y,t in r] for r in beard[:0:-1]]+beard,'barba',False,False)
    tube('Cigarro','Cigarro',[(13,-53,129,1.9),(19,-62,131,2.2),(28,-75,134,2.2),
         (36,-87,137,2.35),(37,-88,137.3,2.35),(38,-90,137.7,2.1)],8,['filtro','corda','pano','carvao','brasa'],sharp=[4])

def hair():
    g='Head'
    def warp(x,y,t,j,a):
        return x,y,t+(1-cos(a))*[2,7,15,24,30,31][j]+5*abs(sin(3*a))
    lathe('Raiz',g,[(0,8,38,22,25),(0,5,40,37,41),(0,1,49,44,50),
                (0,0,62,46,53),(0,0,74,44,52),(0,0,78,41,47)],20,'cabelo',warp=warp)
    # Tranças aderentes do contorno frontal para o nó alto
    for i,pts in enumerate([
         [(0,-51,81,3),(1,-52,69,10),(5,-41,56,12),(9,-18,43,12),(7,12,41,10),(5,43,55,8)],
         [(12,-48,78,4),(16,-50,64,10),(23,-34,52,11),(26,-7,44,11),(22,22,45,10),(14,50,57,8)],
         [(28,-38,85,4),(39,-30,76,8),(43,-11,66,9),(41,14,59,9),(31,34,54,9),(20,51,59,8)],
         [(37,-18,95,2),(44,0,90,8),(46,21,81,9),(37,39,74,10),(19,56,68,8)],
         [(32,19,118,3),(38,33,108,8),(36,46,96,8),(28,53,84,8),(16,58,75,6)]
    ]):
        for s in ([1] if not i else [-1,1]):
            tube('Tranca%d'%i+side(s),g,mirror(pts,s),7,['vinho','rubi','vinho','cereja','cereja'][i],ref=(0,0,-1),spin=.16,flute=.09)
    tube('No',g,[(0,44,69,26),(0,53,66,31),(0,64,63,30),(0,70,61,25)],14,'barba',ref=(0,0,-1))
    # Dez mechas livres, com diferentes curvaturas vistas de perfil
    locks=[
     ('rubi',[(0,61,51),(0,73,34),(5,88,22),(11,105,23),(15,117,33),(18,123,43)]),
     ('trigo',[(9,61,53),(17,78,39),(24,91,31),(32,108,33),(36,121,44),(39,129,53)]),
     ('vinho',[(-9,62,55),(-18,73,38),(-25,86,33),(-32,99,39),(-36,109,52),(-39,115,64)]),
     ('vinho',[(19,57,57),(35,64,47),(46,78,43),(55,96,47),(59,111,57),(60,119,68)]),
     ('trigo',[(-19,60,57),(-33,72,51),(-47,85,56),(-54,99,68),(-56,108,83),(-56,112,90)]),
     ('rubi',[(20,54,68),(39,60,65),(53,65,73),(59,73,86),(62,80,101),(62,84,111)]),
     ('vinho',[(-22,54,61),(-40,54,62),(-51,62,72),(-58,71,88),(-63,81,104),(-63,87,113)]),
     ('trigo',[(10,65,71),(28,82,72),(37,97,81),(45,105,98),(46,110,119),(44,112,130)]),
     ('cereja',[(-13,65,72),(-27,76,77),(-35,86,90),(-42,88,105),(-40,87,123),(-37,90,133)]),
     ('vinho',[(0,65,71),(4,86,76),(6,108,87),(4,119,108),(1,121,135),(0,118,148)])]
    for i,(c,path) in enumerate(locks):
        tube('Dread_%02d'%i,'Rabo',[(x,y,t,w) for (x,y,t),w in zip(path,[9,13.7,13.5,12.5,11.3,7.8])]+[(*tuple(np.array(path[-1])+unit(np.subtract(path[-1],path[-2]))*3.7),3.6)],8,c,ref=(.3,0,-1),spin=.12,flute=.064)
    for s in (-1,1):
        tube('Franja'+side(s),g,mirror([(30,-22,67,7),(39,-26,64,10),(46,-32,72,10),(51,-36,86,9),(51,-37,96,5)],s),7,'vinho' if s<0 else 'rubi',spin=.1,flute=.11)

def build():
    pecas.clear()
    torso();shorts()
    for s in (-1,1):
        limbs(s);shoes(s)
    head();hair()
    return pecas

if __name__=='__main__':
    from collections import Counter
    count=Counter()
    for o in build(): count[o['group']]+=sum(len(f)-2 for f in o['faces'])
    print(count,sum(count.values()))

