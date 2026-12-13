"""Desenho vetorial original em negativo. As duas cópias usam a mesma matriz, refletida."""
from pathlib import Path
import json,numpy as np,sys,math
from PIL import Image,ImageDraw
BASE=Path(__file__).resolve().parent;N=2048
EMBLEMS={'L':(434.,561.,70.,66.,-11.),'R':(295.,572.,70.,66.,-14.)}
def symbol(layout,side):
    a,b,W,H=layout['projection'];x,y,w,h=layout['front']
    cx,cy,sx,sy,deg=layout.get('emblem',EMBLEMS[side])
    r=math.radians(deg);cs=math.cos(r);sn=math.sin(r)
    k=4
    def uv(p):
        u=(p[0]*.01-.5)*sx;v=(p[1]*.01-.5)*sy
        X=(u*cs-v*sn)*(1 if side=='L' else -1)+cx;Y=u*sn+v*cs+cy
        return round((X-a)*w/W*k),round((Y-b)*h/H*k)
    m=Image.new('L',(w*k,h*k));ink=ImageDraw.Draw(m)
    def shape(p,c=255):
        poly=[]
        for seg in p:
            if len(seg)==2:poly.append(seg)
            else:
                start=np.array(poly[-1]);ctrl=np.array(seg[:2]);end=np.array(seg[2:])
                for t in np.linspace(0,1,12)[1:]:
                    poly.append((1-t)**2*start+2*t*(1-t)*ctrl+t*t*end)
        ink.polygon([uv(pt) for pt in poly],fill=c)
    # Perfil de tigre rugindo com orelha rebatida, nariz, presas e três pontas no pescoço.
    shape([(1,41),(16,30),(24,19),(48,10),(57,11),(72,2),(84,0),(81,13),
       (91,19,99,30),(87,24,73,25),(67,28),(85,31,96,49),
       (83,42,63,42),(87,53,91,74),(79,58,57,55),(42,57,33,64),
       (26,74,36,83),(41,83),(48,78),(45,89),(56,87),(48,95),(34,99),
       (31,92),(20,83,20,73),(19,68),(26,58),(35,53,43,50),(22,51),(17,55),(9,53),(1,47),(10,45)])
    shape([(9,51),(16,65),(20,53)])
    shape([(24,84),(16,80),(17,74),(10,78),(14,85),(27,90)])
    shape([(43,61),(68,58,80,83),(65,72,56,72),(49,75),(53,67)])
    shape([(15,32),(23,24),(29,23),(44,20),(39,27),(32,34),(25,34)],0)
    shape([(23,28),(29,26),(34,27),(30,30),(26,30)])
    shape([(18,38),(35,38,44,34),(36,42),(32,41)],0)
    shape([(54,19),(67,9),(75,7),(72,15),(65,13)],0)
    shape([(42,31),(50,24),(62,23),(54,29)],0)
    shape([(1,41),(12,39),(9,44)],0)
    marks=np.array(m.resize((w,h),Image.Resampling.LANCZOS))
    vis=Image.new('L',(w*k,h*k));dr=ImageDraw.Draw(vis)
    for v in layout['uv_faces'].values():
        dr.polygon([((u-a)*w/W*k,(v-b)*h/H*k) for u,v in v],fill=255)
    coverage=np.array(vis.resize((w,h),Image.Resampling.BOX))
    return marks,{'off_panel':int(np.sum((marks>127)&(coverage<127))),'gold_texels':int((marks>127).sum()),'projection':[cx,cy,sx,sy,deg]}
def base(o,layout):
    u=layout['u'];v=layout['v']
    c=np.zeros((v[-1],u[-1]),'uint8')
    for j in range(o['rows']):
        for i in range(o['cols']):
            if o['colors'][j*o['cols']+i]=='ouro':c[v[j]:v[j+1],u[i]:u[i+1]]=255
    if o['region'].startswith('Coxa'):
        d=Image.fromarray(c);ink=ImageDraw.Draw(d)
        for i in [4.29,5.71]:
            ink.line([(i*u[1],v[1]),(i*u[1],v[4]),((i+(.23 if i<5 else -.23))*u[1],v[5]+8)],fill=255,width=6)
        c=np.array(d)
    return c
def preview(it):
    root=BASE/'evidence'/it
    data=json.loads((root/'A_atlas.json').read_text(encoding='utf8'))
    colors=np.zeros((N,N,3),np.uint8);g=colors.copy();metrics={}
    def put(b,m,key):
        x,y,w,h=b
        Y,X=np.mgrid[:h,:w]
        l=m[:,:,None].astype(float)/255
        p=np.array([91.,36.,83.])*(1-l)+l*np.array([246.,172.,60.])
        q=(X//22+Y//22)%2
        check=np.where(q[:,:,None]==0,[123.,73.,128.],[50.,26.,59.])
        if key:
            check=check*(1-l)+l*np.array([253.,186.,72.])
            check[(X%22<1)|(Y%22<1)]*=.69
        else:check=p
        for a,t in [(colors,p),(g,check)]:
            a[y-4:y+h+4,x-4:x+w+4]=np.pad(t,((4,4),(4,4),(0,0)),mode='edge')
    for n,o in data['parts'].items():
        if not n.startswith(('Cos_elastico','Calçao')):continue
        cell=data['maps'][n];put(cell['0'],base(o,cell),False)
        if 'front' in cell:
            logo,metrics[n]=symbol(cell,n[-1])
            put(cell['front'],logo,True)
    print(metrics)
    with open(root/'A_emblemas.json','x',encoding='utf8') as f:json.dump(metrics,f,ensure_ascii=False,indent=2)
    with open(root/'A_malha_quadriculada.npz','xb') as f:np.savez_compressed(f,limpo=colors,grade=g)
if __name__=='__main__':preview(sys.argv[-1])

