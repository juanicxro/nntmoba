"""Passe de planos na cópia da v0, acionado pelo Blender Bridge. Não modifica a cena ativa."""
import sys, runpy, math, json, bpy, bmesh
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BASE=Path(__file__).resolve().parent
F=runpy.run_path(str(BASE/'forma.py'))
specs={o['name']:o for o in F['build']()}
grid=F['grid']; tube=F['tube']; unit=F['unit']
pi=np.pi
def bell(x,w):
    return np.exp(-np.square(x/w))
def unit_rows(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def corners(p):
    return np.array(p,dtype=float)
def modulo_angle(x):
    return (x+pi)%(2*pi)-pi
def mix_weights(pairs):
    weights={}
    for d,v in pairs:
        for k,w in d.items(): weights[k]=weights.get(k,0.)+w*v
    positive=sorted(((k,w) for k,w in weights.items() if w>1e-6),key=lambda p:-p[1])[:4]
    total=sum(v for k,v in positive)
    return {k:v/total for k,v in positive}
def adjacent(xs,t,cycle=False):
    if not cycle:t=np.clip(t,0,len(xs)-1)
    i=math.floor(t);f=t-i
    return xs[i%len(xs)]*(1-f)+xs[(i+1)%len(xs)]*f
def remap(a,t):
    return np.interp(t,np.arange(len(a)),a)
def wblend(name,other,k):
    return mix_weights([({name:1},1-k),({other:1},k)])
def world(points,scale):
    p=np.array(points,float).copy();p[...,2]=866.-p[...,2]
    return p*scale
def drawn(points,scale):
    p=np.array(points,float)/scale;p[...,2]=866.-p[...,2]
    return p
def wmap(ob,i):
    return {ob.vertex_groups[p.group].name:p.weight for p in ob.data.vertices[i].groups if p.weight>0}
def strip(s):
    return s.rsplit('.',1)[0] if s[-3:].isdigit() and s[-4]=='.' else s

class Atelier:
    def __init__(self,scene):
        self.s=scene; self.scale=scene['reference_scale']
        self.parts={o['part']:o for o in scene.objects if o.get('part')}
        self.rig=next(o for o in scene.objects if o.type=='ARMATURE')
        self.m={strip(mat.name):mat for p in self.parts.values() for mat in p.data.materials}
        self.custom={}
        self.intended={}
        self.moved={}
    def get(self,name):
        p=self.parts[name]
        return drawn([v.co for v in p.data.vertices],self.scale).reshape(-1,specs[name]['n'],3)
    def change(self,name,q):
        ob=self.parts[name]
        target=world(q,self.scale).reshape(-1,3)
        base=np.array([v.co for v in ob.data.vertices])
        self.moved[name]=[len(base),float(np.max(np.linalg.norm(base-target,axis=1)))]
        ob.data.vertices.foreach_set('co',np.ascontiguousarray(target,dtype=np.float32).ravel())
        ob.data.update()
    def add(self,o,weights,mat='Tigre_Tecido',normal=None):
        name=o['name'];n=o['n'];m,h=o['dims']
        me=bpy.data.meshes.new('ld_'+name)
        me.from_pydata(world(o['pts'],self.scale).tolist(),[],o['faces'])
        if me.validate(verbose=True):raise ValueError(name+' invalid')
        if name in self.parts:
            ob=self.parts[name];ob.data=me;ob.vertex_groups.clear()
        else:
            ob=bpy.data.objects.new('ld_'+name,me)
            self.parts['Jaqueta'].users_collection[0].objects.link(ob)
            ob.parent=self.rig
            mod=ob.modifiers.new('Deform','ARMATURE');mod.object=self.rig
            ob['part_index']=-1;ob['part']=name;ob['region']=o['group']
            self.parts[name]=ob
        me.materials.append(self.m[mat])
        for p in me.polygons:p.use_smooth=p.index<m*h
        bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        for e in bm.edges:
            i,j=[v.index//n for v in e.verts]
            if (i==j and i in o['sharp']) or any(f.index>=m*h for f in e.link_faces):e.smooth=False
        if normal:
            bm.faces.ensure_lookup_table()
            k,aim=normal
            if bm.faces[k].normal.dot(Vector(aim))<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.to_mesh(me);bm.free();me.update()
        groups={}
        for i,v in enumerate(me.vertices):
            wk=weights(i//n,i%n) if callable(weights) else weights
            for nm,w in wk.items():
                assert nm in self.rig.data.bones,(name,nm)
                if nm not in groups:groups[nm]=ob.vertex_groups.new(name=nm)
                groups[nm].add([i],float(w),'REPLACE')
        self.custom[name]=dict(n=n,cols=m,rows=h,caps=o['caps'],closed=o['closed'],colors=o['mats'])
        specs[name]=o
        return ob
    def face(self):
        p=self.get('Rosto')
        for j,row in enumerate(p):
            for i,pt in enumerate(row):
                k=min(i,24-i)
                if k>8:continue
                x,y,t=pt
                f=1 if i<12 else -1
                # Sulco intersuperciliar, rebordo orbital, têmpora e arco zigomático
                y-=bell(j-4,.91)*(3.45*bell(k-2.2,2.2)+1.4*bell(k,1))
                y+=bell(j-6,1.08)*bell(k-2.65,1.85)*2.05
                y-=bell(j-8.28,.95)*bell(k-3.95,1.58)*4.6
                y+=bell(j-10.75,1.25)*bell(k-4,1.3)*2.3
                x+=f*(2.15*bell(j-8.25,1.6)*bell(k-5,1.52)-1.45*bell(j-5,.98)*bell(k-5.3,1.4))
                x+=f*(3.7*bell(j-12.65,1.32)*bell(k-6,1.7)+1.5*bell(j-14.8,1.12)*bell(k-3.3,1.55))
                y-=2.15*bell(j-14.1,.82)*bell(k,2.3)
                t+=1.8*bell(j-8,.87)*bell(k-3,1.6)-1.6*bell(j-12.2,1.6)*bell(k-6,2)
                if k==0:x=0.
                pt[:]=(x,y,t)
        self.change('Rosto',p)
        p=self.get('Nariz')
        p[:,:,0]*=np.array([1.45,1.26,1.05,.88,.94,1])[:,None]
        p[:,:,1]-=np.outer([3.8,2.3,1.75,1.1,.5,0],np.maximum(0,np.cos(np.arange(10)*pi/5)))
        p[3,0,2]-=1.65;p[4,0,2]-=.65
        self.change('Nariz',p)
        p=self.get('Cavanhaque')
        for i,row in enumerate(p):
            k=abs(i-5)
            row[:,1]-=np.array([1.4,2.4,2.1,1.,0])*(1.6 if k%2==0 else .7)
            row[0,2]+=[0,-.7,1,-1.1,1,-.5][k];row[3,2]+=[2.6,1.,1.8,0,1,0][k]
            row[:4,0]*=1.028
            if k>=4:
                row[0,1]+=(k-3)*2.1
                row[0,2]+=1.85*(k-3)
            if k==5:row[1:,1]+=2.48
        self.change('Cavanhaque',p)
        for suf,f in [('.L',1),('.R',-1)]:
            p=self.get('Olho'+suf)
            p[:,:,1]+=np.outer([0,1,1,1,.3],[.42,.14,.55])
            p[:,2,2]+=[.2,.55,.97,.9,.2]
            # Retour physique du globe et arcade contre le visage.
            q=np.stack([p[:,0]+[0,6,-1],p[:,0],p[:,1]+[0,-.48,0],p[:,2],p[:,2]+[0,5,1]],axis=1)
            self.add(grid('Olho'+suf,'Head',q,'dente',False,False),{'Head':1},'Tigre_Pele',(5,(0,-1,0)))
            p=self.get('Palpebra'+suf);p[:,:,2]+=.61
            self.change('Palpebra'+suf,p)
            p=self.get('Sobrancelha'+suf)
            p[:,:,1]-=np.outer([1,1,1,.92,.8,.27],[2.3,3.6,2.0])
            p[:,0,2]-=[.75,.8,.7,.25,.65,0]
            p[:,2,2]+=[.25,.2,.12,.15,0,0]
            p[-1,:,2]=[95.1,96.1,97.85];p[-1,:,1]=p[-1,1,1]+np.array([.8,-.85,0.])
            p[-1,:,0]=34.4*f
            # Seção sólida da sobrancelha. O dorso retorna à órbita.
            q=np.stack([p[:,0]+[0,7,1],p[:,0],p[:,1],p[:,2],p[:,2]+[0,6,-1]],axis=1)
            self.add(grid('Sobrancelha'+suf,'Head',q,'barba'),{'Head':1})
            p=self.get('Cilio'+suf);p[:,:,1]-=.45;self.change('Cilio'+suf,p)
            p=self.get('Asa'+suf);p[:,:,0]+=f*.5;p[:,:,1]-=.65;self.change('Asa'+suf,p)
            p=self.get('Narina'+suf);p[:,:,0]+=f*.35;p[:,:,1]-=1;self.change('Narina'+suf,p)
            # Linha saliente da maçã até a têmpora e sobrancelha com brinco
            p=self.get('Orelha'+suf);p[2:4,:,0]+=1.15*f;self.change('Orelha'+suf,p)
        p=self.get('Piercing');p[:,:,1]-=2.75;self.change('Piercing',p)
    def anatomy(self,suf,f):
        p=self.get('Deltoide_Biceps_Ulna'+suf)
        for j,row in enumerate(p):
            for i,pt in enumerate(row):
                a=pi*(i/7-1)
                def bump(J,W,I,U):
                    return bell(j-J,W)*bell(modulo_angle(a-I)*7/pi,U)
                # Deltoide com feixes anterior/lateral distintos e sulco de inserção oblíquo.
                r=5.35*bump(2.5,1.62,.24,1.55)+4.7*bump(2.85,1.30,1.67,1.5)
                r-=3.0*bump(2.6,.98,1.03, .63)+3.4*bump(4.15+.39*np.sin(a*2),.61,.9,2.8)
                r+=5.2*bump(5.39,1.3,-.33,1.52)+3.95*bump(5.7,1.65,2.7,1.65)
                r-=3.55*bump(5.56,1.60,.92,1)+3.0*bump(7.25,.7,.27,2)
                r+=4.9*bump(9.9,1.7,1.18-.22*(j-10),1.07)+3.8*bump(11.2,1.47,-.52,1.33)
                r-=3.05*bump(10.3,1.99,.17-.16*(j-10),.72)
                r+=3.6*bump(10.43,1.58,-2.22,1.4)-2.6*bump(11,1.6,2.25,1)
                if j<1 or j>12:r=0.
                pt+=r*np.array([f*.713*math.sin(a),-math.cos(a),-.7*math.sin(a)])
                pt[2]-=2.65*bump(3,1.03,.8,1.5)
        # Adoucir o ressalto externo sem apagar os dois feixes anteriores.
        q=p.copy()
        for j in [1,2,3,4,5,6,7,8,9,10,11,12]:
            for i in range(14):
                a=pi*(i/7-1)
                g=.085+.33*bell(j-4.,2.3)*bell(modulo_angle(a-1.6),1.62)
                adj=(p[j+1,i]+p[j-1,i]+p[j,(i+1)%14]+p[j,(i-1)%14])*.25
                q[j,i]=(1-g)*p[j,i]+g*adj
        self.change('Deltoide_Biceps_Ulna'+suf,q)
        ob=self.parts['Deltoide_Biceps_Ulna'+suf]
        for j in range(3,14):
            for i in range(4,11):
                across=max(0.,1-((i-7.)/3.5)**2)
                along=max(0.,1.-max(0.,abs(j-8.)-2.5)/3.5)
                w=.50*across*along
                vi=j*14+i
                final=mix_weights([(wmap(ob,vi),1.-w),({'Elbow'+suf:1.},w)])
                for k,v in final.items():ob.vertex_groups[k].add([vi],v,'REPLACE')
        p=self.get('Perna'+suf)
        for j,row in enumerate(p):
            for i,pt in enumerate(row):
                a=pi*(i/7-1)
                def b(J,W,I,U):
                    return bell(j-J,W)*bell(modulo_angle(a-I)*7/pi,U)
                if j<3 or j>12:continue
                r=4.2*b(3.34,.98,1.12,1.2)+4.25*b(4.12,.97,-.85,1.02)
                r-=3.45*b(4.36,.80,.49,1)-2.25*b(3,1.06,-.12,1.23)
                # Patela em losango, duas concavidades laterais e canela com crista.
                r+=4.46*b(5.7,1.,0,1.3)-4.65*b(6.15,1.16,1.1,.86)-4.8*b(6.3,1.1,-1.1,.84)
                r-=3.8*b(7.15,.54,0,1.55)
                r+=4.8*b(9.24,1.52,1.78,1.17)+4.85*b(10.1,1.75,-2.1,1.39)
                r-=4.15*b(10.6,1.81,3.08,1.13)+3.88*b(10.3,2.0,.59,1.0)
                r+=2.2*b(10.5,2.7,-.11,.75)
                pt+=r*np.array([f*math.sin(a),-math.cos(a),0])
                pt[2]+=3.1*b(6.5,.94,0,.95)-2.64*b(5.5,.8,1.23,1.05)-3.03*b(9.8,1.31,2.5,2.05)
        p[6,7,1]-=3.1;p[6,7,2]+=1.82
        p[5,6:9,1]-=1.82;p[7,7,1]+=1.32
        p[10,6:8,1]-=1.51
        self.change('Perna'+suf,p)
    def hair(self):
        top=min(self.get(n)[:,:,2].min() for n in self.parts if n.startswith('Dread'))
        for index,name in enumerate(n for n in self.parts if n.startswith(('Dread','Tranca','Franja'))):
            p=self.get(name)
            axis=p.mean(1)
            phase=.94*index
            for j,row in enumerate(p):
                dr=row-axis[j]
                u=unit(dr[0]);v=unit(dr[len(row)//4])
                q=unit(np.cross(u,v))
                turn=.19*math.sin(j*1.42+phase)
                rad=np.arange(len(row))*2*pi/len(row)
                mag=1.+.082*np.sin(3*rad+j*1.43+phase)+.048*np.sin(2*rad-.72*j)
                if name.startswith('Dread'):
                    mag*= [1.,1.01,.975,1.04,1.,.84,.65][j]
                    axis[j]+=u*(1.37*math.cos(phase+j*.88))
                row[:]=axis[j]+(dr*math.cos(turn)+np.cross(q,dr)*math.sin(turn))*mag[:,None]
            if name.startswith('Dread'):
                p[:,:,2]=np.maximum(p[:,:,2],top)
                if name=='Dread_00':p[:,:,2]-=p[:,:,2].min()-top
            self.change(name,p)

    def hands(self,suf,f):
        # Punho contínuo. Uma única manga recebe quatro voltas diagonais de tecido.
        name='Bandagens'+suf
        ob=self.parts[name]
        p=self.get(name)
        center=p.mean(1)
        ring=p-center[:,None,:]
        for j in range(len(p)):
            rr=ring[j]
            rr*=np.array([1.,1.,1.])*[1.,.983,1.0,1.062,1.,1.03,1.083,1.06,1.025,1.,1.,.975,1.03][j]
            rr[:,1]+=np.sin(np.arange(12)*pi/6+j*.27)*1.24
            if j>=9:rr[:,1]*=1.05
            p[j]=center[j]+rr
        for j in range(2,5):p[j]=p[1]*(5-j)/4+p[5]*(j-1)/4
        for j in range(6,8):p[j]=p[5]*(8-j)/3+p[8]*(j-5)/3
        center=p.mean(1)
        self.change(name,p)
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
        for j,a in enumerate([.48,.455,.38,.315,.245,.178,.125,.077,.028,0.,0.,0.,0.]):
            ids=list(range(j*12,(j+1)*12))
            ob.vertex_groups['TwistB'+suf].add(ids,a,'REPLACE')
            ob.vertex_groups['Hand'+suf].add(ids,1.-a,'REPLACE')
        wr=[wmap(ob,12*j) for j in range(len(p))]
        def band_surface(i,t,offset):
            j=np.interp(t,d,np.arange(len(p)))
            lo=min(int(j),len(p)-2);a=j-lo
            v=p[lo,i]*(1-a)+p[lo+1,i]*a
            normal=unit(v-adjacent(center,j))
            v=v+normal*offset
            wg=mix_weights([(wr[lo],1-a),(wr[lo+1],a)])
            return v,wg
        for ix,(c,travel,width,depth) in enumerate([(.16,.048,.236,2.35),(.385,.096,.24,2.61),(.662,-.159,.235,3.15),(.807,.124,.224,4.23)]):
            q=[];weights=[]
            for a,off in [(-.5,-1.1),(-.437,.81),(.03,1.),(.478,.84),(.51,-1.2)]:
                line=[];w=[]
                for i in range(12):
                    angle=(i-1.45)*pi/6
                    base=c+travel*np.sin(angle)+.014*np.cos(angle*2+ix)
                    fraction=np.clip(base+a*width*(1+.077*np.sin(angle*2+ix)),.009,.987)
                    h=depth*(1+.14*np.sin(2*angle+ix))*off
                    if ix==3 and off>0:h+=.94*bell(np.sin(angle),.64)
                    v,k=band_surface(i,fraction*d[-1],h)
                    if ix==0 and a==-.5:v-=unit(v-center[0])*1.48
                    line.append(v);w.append(k)
                q.append(line);weights.append(w)
            n=f'Fita_{ix}'+suf
            # No centro da frente (coluna 6), normal para -Y em repouso.
            self.add(grid(n,'Palma'+suf,q,['prega','pano','pano','prega'],caps=False),
                lambda j,i:weights[j][i],normal=(17,(0,-1,0)))
        # Esculpir na guarda e inverter a matriz linear de cada peso traz os nós de volta à A-pose.
        rig=self.rig
        def mat(name):
            bone=rig.pose.bones[name]
            return np.array(bone.matrix@bone.bone.matrix_local.inverted(),float)
        hand='Hand'+suf; HM=mat(hand)
        D=np.array([f*.387,0,.922]);B=np.array([f*.922,0,-.387]);Fwd=np.array([0,-1,0])
        for finger in range(4):
            n='Dedo'+str(finger)+suf
            fingerbone='Finger'+str(finger)+suf;tip='Tip'+str(finger)+suf
            M,N=mat(fingerbone),mat(tip)
            root=np.array([f*(249+finger*15.6),-30,459-6*finger])
            length=[21.9,26.1,28.4,25.8][finger]
            # Distância desde o metacarpo, avanço palmar e raios dos planos chanfrados
            profile=[(-10.,-.1,8.4,10.),(-.45,-1.,8.65,10.25),(4.25,4.,8.15,9.25),
                     (4.65,11.,7.94,8.32),(4.15,length-4.,8.22,8.6),
                     (1.7,length,8.35,9.),(-5.,length+1.4,8.05,8.3),
                     (-16.3,length+1.35,7.7,7.45),(-21.4,length-.15,6.05,5.3)]
            wm=[{hand:1.},wblend(hand,fingerbone,.25),wblend(hand,fingerbone,.77),{fingerbone:1.},
                wblend(fingerbone,tip,.16),wblend(fingerbone,tip,.49),wblend(fingerbone,tip,.90),{tip:1.},{tip:1.}]
            q=[]
            # Centros da silhueta e tangentes em espaço da palma
            for j,(z,v,w,h) in enumerate(profile):
                rr=[]
                angle=np.deg2rad([0,17,62,90,102,135,168,180,184][j])
                perp=Fwd*np.cos(angle)-D*np.sin(angle)
                A=sum({'Hand':HM,'Finger':M,'Tip':N}[k.split('.')[0].rstrip('0123')]*a for k,a in wm[j].items())
                inv=np.linalg.inv(A)@HM
                for x,y in [(-1,-.53),(-.65,-1),(.63,-1),(1,-.62),(1,.64),(.58,1),(-.62,1),(-1,.56)]:
                    vs=root+D*z+Fwd*v+B*w*x+perp*h*y
                    # Suporte interno arredondado na flexão do metacarpo.
                    if y>0 and j<=3:
                        depth=[-10.5,-6.9,-4.64,-3.96][j]
                        forward=[6.4,6.85,8.3,11.1][j]
                        z2=(z-h*math.sin(angle))*(1-y)+depth*y
                        v2=(v+h*math.cos(angle))*(1-y)+forward*y
                        vs=root+D*z2+Fwd*v2+B*w*x
                    rv=inv@np.r_[world(vs,self.scale),1.]
                    rr.append(drawn(rv[:3],self.scale))
                q.append(rr)
            self.add(grid(n,n,q,['pano','pano','prega']+['derme']*5),lambda j,i:wm[j],'Tigre_Pele')
        n='Polegar'+suf
        p=self.get(n);axis=p.mean(1)
        for j,row in enumerate(p):
            v=row-axis[j]
            e1=unit(v[0]);e2=unit(v[2])
            x=v@e1;y=v@e2
            a=np.array([1.01,1.02,1.04,1.13,1.05,1.07,1.14])[j]
            row[:]=axis[j]+a*(v+.155*np.outer(np.sin(4*np.arctan2(y,x)),-e2)*.67)
            if j>=3:row[:,0]-=f*[.25,.8,1.2,1.85][j-3]
            if j>=4:row[:,1]+=.9*(j-3)
        path=[(f*x,y,z,r) for x,y,z,r in [(277,-34,418,14.),(283,-45,425,14.),(284,-54,432,12.),
              (281,-60,437,11.),(274,-63,441,10.5),(266,-63,446,9.0),(260,-62,449,6.)]]
        form=tube('_polegar','Polegar'+suf,path,8,'pano',ref=(0,0,-1),width=.97)
        thumb=form['pts'].reshape(-1,8,3)
        for j,row in enumerate(thumb):
            A=sum(mat(k)*w for k,w in wmap(self.parts[n],j*8).items())
            inv=np.linalg.inv(A)@HM
            q=(world(row,self.scale)@inv[:3,:3].T+inv[:3,3])
            p[j]=drawn(q,self.scale)
        self.change(n,p)
    def jacket(self):
        p=self.get('Clavicula_Regata')
        for j,row in enumerate(p):
            for i,pt in enumerate(row):
                k=min(i,24-i)
                if k<=5:
                    pt[1]-=3.4*bell(j-7.,1.1)*bell(k-1.2,1.58)
                    pt[1]+=1.55*bell(j-9,.66)*bell(k,2.1)+1.03*bell(j-4,.7)*bell(k,2.8)
                    pt[2]+=1.6*bell(j-6,.71)*bell(k,1.72)
        self.change('Clavicula_Regata',p)
        p=self.get('Jaqueta')
        for j,row in enumerate(p):
            for i,pt in enumerate(row):
                k=min(i,28-i);f=1 if i<14 else -1
                if 3<=k<=12:
                    pt[1]-=bell(k-4,.79)*(2.7+2.0*np.cos(.84*j))
                    pt[1]+=bell(k-5,1.1)*(4.5*bell(j-8.8,1.6)-4*bell(j-10.4,.70))
                    pt[0]+=f*(2.78*np.cos(j*1.45+k*.91))*bell(j-9.6,2.45)
                    pt[2]+=3.2*bell(j-10.74,.9)*np.cos(k*1.99+f*.32)
                    pt[1]+=4.8*bell(k-5.25,.68)*bell(j-3,1.22)
                if 6<=k<=11 and j<=3:pt[0]-=f*4*bell(j-2.,1.45)
                if 11<=k<=13:pt[1]+=np.sin(j*.69+k*1.13)*4.6
        self.change('Jaqueta',p)
        hood=self.get('Capuz')
        for j,row in enumerate(hood):
            for i,pt in enumerate(row):
                edge=abs(i-7)/7
                pt[0]*=1-.129*edge**5
                pt[1]+=15.5*edge**5+3*bell(j-4.,1.2)*np.cos(i*.82)
                pt[2]+=4*bell(j-6,1.1)*np.sin(i*.75)+6.5*edge**4
        for _ in range(2):
            hood[1:-1]=.70*hood[1:-1]+.15*(hood[2:]+hood[:-2])
        self.change('Capuz',hood)
        coat=self.parts['Jaqueta']
        for suf,f in [('.L',1),('.R',-1)]:
            # Revers acolchoado com seção enrolada contínua sobre o ombro.
            path=np.array([(60,-76,236,4,3),(65,-78.5,223,14.5,7.7),(73,-74,203,24.3,10.3),
                     (79,-62,188,28,12.2),(77,-43,174,29.4,12.3),(72,-19,165,30.3,13.2),
                     (68,7,162,31.7,13.7),(65,32,165,31.1,14.),(62,58,171,28.6,12.7),
                     (56,75,180,22,11.),(50,77,193,12,4.)])
            sections=[]
            for j,(x,y,z,w,d) in enumerate(path):
                tangent=unit(path[min(len(path)-1,j+1),:3]-path[max(0,j-1),:3])
                up=unit(np.cross(tangent,[-1.,0,0]))
                if j==0 and up[1]>0:up=-up
                # Normal exterior aponta para frente no peito e para cima sobre o ombro.
                up=unit(np.cross(tangent,[1,0,0]))
                b=unit(np.cross(up,tangent))
                twist=.25+.32*bell(j-2.,2.4)
                a=b*np.cos(twist)-up*np.sin(twist)
                c=b*np.sin(twist)+up*np.cos(twist)
                rr=[]
                for u,v in [(-1.,.25),(-.87,.88),(-.55,1.),(-.21,.74),(.22,.78),(.71,.39),(.98,.08),(1.,-.39),(.57,-.90),(-.66,-.94)]:
                    q=np.array([x,y,z])+a*w*u+c*d*v
                    q[0]*=f
                    rr.append(q)
                sections.append(rr)
            self.add(grid('Lapela'+suf,'Tronco',sections,lambda j,i:'rubi' if i in [1,2] else ('cereja' if i>=7 else 'vinho')),{'Chest':1})
            # Dentes/cremalheira em perfil de seis lados, cursor com elo e puxador recortado.
            col=2 if f>0 else 26
            path=[]
            for j in range(3,12):
                q=p[j,col].copy();q+=np.array([f*1.61,-2.02,0.])
                path.append([*q,2.72 if j<11 else 2.5])
            w=lambda j,i:wmap(coat,(j+3)*29+col)
            self.add(tube('Trilho'+suf,'Tronco',path,6,'ziper',width=1.05),w,'Tigre_Ouro')
            j=10
            c=p[j,col]+np.array([f*1.34,-4.11,3.6])
            row=[]
            for z,d,w in [(-6.,2.,3.2),(-4.4,3.1,4.6),(1.8,3.4,4.3),(5.6,2.3,3.4)]:
                row.append([c+[w*f*x,d*y,z] for x,y in [(-.85,-1),(.85,-1),(1,0),(.74,1),(-.74,1),(-1,0)]])
            self.add(grid('Caixa'+suf,'Tronco',row,'prata'),wmap(coat,j*29+col),'Tigre_Ouro')
            cursor=self.get('Cursor'+suf)
            for j,row in enumerate(cursor):
                dr=row-row.mean(0)
                row[:]=c+np.array([f*1.47*j,-3.1-1.38*j,1.15+8.5*j])+dr*np.array([1.15,.87,1.])
            self.change('Cursor'+suf,cursor)
        # Pesponto volumétrico, costurado no contorno da barra.
        seam=[]
        for i in range(2,27):
            v=p[11,i]*.81+p[10,i]*.19
            v+=unit(v*[1,1,0])*1.27
            seam.append([*v,1.77])
        self.add(tube('Vies','Tronco',seam,4,'rubi',ref=(0,0,1),width=.88),
                lambda j,i:mix_weights([(wmap(coat,11*29+j+2),.81),(wmap(coat,10*29+j+2),.19)]))
        for suf,f in [('.L',1),('.R',-1)]:
            p=self.get('Calçao'+suf)
            for j,row in enumerate(p):
                for i,pt in enumerate(row):
                    if 0<i<10:
                        u=i*pi*.1
                        out=np.array([f*np.sin(u),-np.cos(u),0])
                        b=2.8*np.sin(3.68*i+.71*j)*bell(j-1.85,1.11)
                        b+=3.43*bell(j-4.35,1.02)*bell(i-4,.85)-2.25*bell(i-5,.88)*bell(j-3.5,1.4)
                        pt+=out*b
                        pt[2]+=2.15*np.cos(i*2-.35*j)*bell(j-2.,.97)
            # Manter a virada dentro da própria bainha, inclusive no V e junto à virilha.
            for j in range(4,8):
                for i in (13,14,15,16,17):
                    p[j,i,0]=f*max(abs(p[j,i,0]),1.75+((15-i)**2)*2.75)
                for i in (4,5,6):
                    p[j,i,2]-=(j-3)*[1.48,.75,1.48][i-4]
                p[j,4,1]-=1.55*(j-3);p[j,6,1]+=1.55*(j-3)
            for i in range(20):
                a=i*math.pi/10
                out=np.array([f*np.sin(a),-np.cos(a),0.])
                along=unit(p[7,i]-p[6,i])
                p[8,i]=p[7,i]+along*1.76-out*1.22
                p[9,i]=p[7,i]+along*.14-out*3.84
                p[10,i]=p[7,i]*.59+p[6,i]*.41-out*4.4
            self.change('Calçao'+suf,p)
            cloth=self.parts['Calçao'+suf]
            for j in [4,5]:
                for i,k in zip([16,17,18,19,0],[.26,.8,1.,.72,.28]):
                    w=(.47 if j==4 else .87)-.75*k*(.42 if j==4 else .27)
                    cloth.vertex_groups['Thigh'+suf].add([j*20+i],w,'REPLACE')
                    cloth.vertex_groups['Shorts'+suf].add([j*20+i],1-w,'REPLACE')

    def shoes(self,suf,f):
        p=self.get('Solado'+suf)
        for j,row in enumerate(p):
            if j in (1,2,3,4,5):
                c=row.mean(0);row[:]=c+(row-c)*[1.008,1.008,1]
            if j==1:row[:,2]-=.8
            if j==2:row[:,2]+=1.2
            if j==3:row[:,2]-=.72
        self.change('Solado'+suf,p)
        name='Lingueta'+suf
        p=self.get(name)
        for j,row in enumerate(p):
            c=row.mean(0)
            row[:]=c+(row-c)*[1.12 if j else 1.35,.76,1.0]
            row[:,1]-=1.5+3.1*bell(j-2.,1.55)
            row[:,2]-=3.8*bell(j-.26,.74)
        self.change(name,p)
        # Lançar cada laçada contra língua e cabedal. As extremidades entram no couro.
        vs=[];faces=[]
        for name in ['Lingueta'+suf,'Cabedal'+suf]:
            pts=self.get(name).reshape(-1,3)
            faces.extend([[v+len(vs) for v in poly] for poly in specs[name]['faces']]);vs.extend(pts.tolist())
        bvh=BVHTree.FromPolygons(vs,faces,all_triangles=False)
        for j in range(5):
            z=[765,778,790,799,806][j]
            y=[-57,-71,-87,-106,-121][j]
            sign=(-1)**j
            path=[]
            for i,x in enumerate([-34,-27,-16,0,16,27,34]):
                aim=unit([0,1.,[.25,.54,.85,1.2,1.7][j]])
                coord=np.array([f*(91+x-.092*y),y+.092*x+sign*.12*x,z-sign*.103*x])
                ray=coord-aim*80
                hit,n,ix,t=bvh.ray_cast(ray,aim,180.)
                if not hit:raise RuntimeError(('cadarço',suf,j,i))
                val=np.array(hit)-aim*([-6.0,1.45,2.65,3.62,2.73,1.45,-6.0][i])
                path.append((*val,3.85 if abs(x)<28 else 3.0))
            def foot(k,i):
                r=np.clip((-path[k][1]-64)/41.,0,1)
                return wblend('Foot'+suf,'Toe'+suf,r*r*(3-2*r))
            self.add(tube('Laco'+str(j)+suf,'Tenis'+suf,path,5,'pano',ref=(0,-1,-1),width=1.18),foot)
        for sign in [-1,1]:
            p=self.get('Couro'+str(sign)+suf)
            p[:,:,0]+=sign*f*.15;p[:,:,2]-=1.3
            p[0,:,0]-=sign*f*4.5;p[-1,:,0]-=sign*f*2.6
            self.change('Couro'+str(sign)+suf,p)
    def repair(self):
        for name,ob in self.parts.items():
            me=ob.data
            if name not in self.custom:
                bm=bmesh.new();bm.from_mesh(me)
                bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
                # A face frontal dos tecidos abertos deve olhar para a câmera.
                test=None
                if name=='Capuz':test=(7*14+7,(0,1,0))
                if name=='Jaqueta':test=(5*28+6,(0,-1,0))
                if name.startswith('Calçao'):test=(3*20,(0,-1,0))
                if name in ('Cavanhaque','Boca','Sorriso') or name.startswith(('Cilio','Palpebra')):
                    test=(len(bm.faces)//2,(0,-1,0))
                if test:
                    bm.faces.ensure_lookup_table()
                    if bm.faces[test[0]].normal.dot(Vector(test[1]))<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
                bm.to_mesh(me);bm.free();me.update()
            if not me.uv_layers:me.uv_layers.new(name='UV_Tigre')
            me.calc_loop_triangles()
    def sculpt(self):
        self.face();self.jacket();self.hair()
        for suf,f in [('.L',1),('.R',-1)]:
            self.anatomy(suf,f);self.hands(suf,f);self.shoes(suf,f)
        self.repair()
        self.s['look_custom']=json.dumps(self.custom,ensure_ascii=False)
        self.s['look_moved']=json.dumps(self.moved,ensure_ascii=False)
        self.s['look_triangles']=sum(len(o.data.loop_triangles) for o in self.parts.values())
        print('Atelier',len(self.parts),len(self.custom),self.s['look_triangles'])

def create(output,iteration):
    previous=bpy.context.window.scene
    with bpy.data.libraries.load(str(BASE/'tigre_na_brasa_v0_backup.blend')) as (src,dst):
        dst.scenes=src.scenes
    s=dst.scenes[0]
    try:
        bpy.context.window.scene=s
        s.name='Tigre • '+iteration
        r=next(o for o in s.objects if o.type=='ARMATURE')
        r.data.pose_position='POSE'
        for tr in r.animation_data.nla_tracks:tr.mute=tr.name!='Idle_Combat'
        s.frame_set(1);bpy.context.view_layer.update()
        design=Atelier(s);design.sculpt()
        bpy.context.view_layer.update()
        if Path(output).exists():raise FileExistsError(output)
        bpy.data.libraries.write(str(output),{s},fake_user=True,compress=True)
    finally:
        bpy.context.window.scene=previous
        bpy.data.scenes.remove(s)
if __name__=='__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as t:create(str(Path(t)/'check.blend'),'controle')

