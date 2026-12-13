"""Rig FK com trajetórias resolvidas por cadeias analíticas. Tudo é amostrado a 24 fps."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import materiais as mat
from materiais import *
from mathutils import Quaternion,Matrix
from math import radians as rad,cos,sin,pi,sqrt
from forma import side

V=Vector
I=Quaternion()
def qx(deg):return Quaternion((1,0,0),rad(deg))
def qy(deg):return Quaternion((0,1,0),rad(deg))
def qz(deg):return Quaternion((0,0,1),rad(deg))
def clamp(x,a=0,b=1):return min(b,max(a,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def ortho(d,n):
    a=d.normalized()
    b=(n-a*a.dot(n)).normalized()
    return Matrix((a,b,a.cross(b))).transposed().to_quaternion()
def align(u,v,p,q):
    return ortho(p,q)@ortho(u,v).inverted()
def solve(a,b,l,h,pole):
    d=b-a
    n=d.normalized();l1=clamp(d.length,abs(l-h)+.001,l+h-.001)
    f=(l*l-h*h+l1*l1)/(2*l1)
    v=(pole-n*pole.dot(n)).normalized()
    return a+n*f+v*sqrt(max(0,l*l-f*f)),a+n*l1

class Rig:
    def __init__(self,scene):
        self.scene=scene;self.k=scene['reference_scale'];self.floor=scene['floor_t']
        self.r={};self.b={};self.offsets={}
        data=bpy.data.armatures.new('Tigre_Humanoid')
        self.ob=ob=bpy.data.objects.new('Tigre_Rig',data);scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active=ob;ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        def bone(key,par,head,tail):
            e=data.edit_bones.new(key)
            e.head=self.p(head);e.tail=self.p(tail)
            if par:e.parent=data.edit_bones[par]
            e.use_deform=True
            self.r[key]=(par,e.head.copy(),e.tail.copy())
        bone('Root',None,(0,0,self.floor),(0,0,self.floor-55))
        bone('Hips','Root',(0,0,425),(0,0,366))
        bone('Spine','Hips',(0,0,366),(0,0,310))
        bone('Spine2','Spine',(0,0,310),(0,0,258))
        bone('Chest','Spine2',(0,0,258),(0,0,184))
        bone('Neck','Chest',(0,0,184),(0,0,137))
        bone('Head','Neck',(0,0,137),(0,0,54))
        bone('PonyBase','Head',(0,56,65),(0,88,64))
        bone('PonyTip','PonyBase',(0,88,64),(0,117,103))
        for s in (1,-1):
            t=side(s)
            def limb(key,par,head,tail):
                bone(key+t,par if par in ('Hips','Chest','Spine') else par+t,(head[0]*s,*head[1:]),(tail[0]*s,*tail[1:]))
            limb('Clavicle','Chest',(23,0,200),(115,0,231))
            limb('UpperArm','Clavicle',(115,0,231),(178,0,312))
            limb('Elbow','UpperArm',(178,0,312),(187,0,320))
            limb('Forearm','UpperArm',(178,0,312),(248,-22,397))
            limb('TwistA','Forearm',(178,0,312),(206,-9,346))
            limb('TwistB','Forearm',(178,0,312),(230,-16,374))
            limb('Hand','Forearm',(248,-22,397),(273,-30,450))
            for i in range(4):
                x=249+i*15.6;z=459-i*6;dx=[9,15,22,27][i];dz=[43,52,55,48][i]
                mid=(x+dx*.5,-31,z+dz*.5)
                limb('Finger%d'%i,'Hand',(x,-30,z),mid)
                limb('Tip%d'%i,'Finger%d'%i,mid,(x+dx,-30,z+dz))
            limb('Thumb','Hand',(279,-36,421),(301,-49,432))
            limb('ThumbTip','Thumb',(301,-49,432),(327,-44,442))
            limb('Thigh','Hips',(49,0,425),(74,-9,588))
            limb('Liner','Thigh',(58,-2,504),(59,-2,512))
            limb('Shorts','Hips',(49,0,425),(61,0,489))
            limb('Hem','Spine',(88,-42,333),(104,-55,404))
            limb('Knee','Thigh',(74,-9,588),(74,-11,605))
            limb('Shin','Thigh',(74,-9,588),(90,0,750))
            limb('Foot','Shin',(90,0,750),(97,-73,844))
            limb('Toe','Foot',(97,-73,844),(102,-127,844))
        bpy.ops.object.mode_set(mode='OBJECT')
        data.display_type='OCTAHEDRAL';ob.show_in_front=False
        self.rest={n:d.matrix_local.copy() for n,d in data.bones.items()}
        self.ob.pose.bones['Root'].lock_location=(True,True,True)
        self.sockets={}
        for name,parent,xyz in [('Cigarette','Head',(38,-90,137.7)),('HandL','Hand.L',(273,-30,450)),
              ('HandR','Hand.R',(-273,-30,450)),('ElbowR','Forearm.R',(-178,0,312)),
              ('KneeR','Shin.R',(-74,-9,588)),('FootR','Foot.R',(-97,-73,844))]:
            so=bpy.data.objects.new('Socket_'+name,None)
            scene.collection.objects.link(so)
            so.empty_display_type='PLAIN_AXES';so.empty_display_size=.038
            so.parent=ob;so.parent_type='BONE';so.parent_bone=parent
            so.matrix_parent_inverse=Matrix.Identity(4)
            b=self.rest[parent].copy();b.translation=self.r[parent][2]
            so.matrix_basis=b.inverted()@Matrix.Translation(self.p(xyz))
            self.sockets[so.name]=so
        self.bind()
        self.solados={s:[v.co.copy()-self.start('Foot'+s) for v in next(o for o in model(scene) if o['part']=='Solado'+s).data.vertices] for s in ('.L','.R')}
        self.ob.animation_data_create()
        self.previous={}
        bpy.context.view_layer.update()
    def p(self,v):
        return V((v[0],v[1],self.floor-v[2]))*self.k
    def bind(self):
        specs=build()
        for ob in model(self.scene):
            o=specs[ob['part_index']]
            g=ob['region'];part=ob['part']
            groups={}
            for vert in ob.data.vertices:
                x,y,t=o['pts'][vert.index];x=abs(x);j=vert.index//o['n']
                suf=g[-2:]
                def pair(a,b,k,s=suf):
                    return {a+s:1-k,b+s:k}
                if g in ('Head','Cigarro'):w={'Head':1}
                elif g=='Rabo':
                    w=pair('PonyBase','PonyTip',smooth((j-1.5)/3.5),'')
                elif g=='Tronco':
                    if part=='Clavicula_Regata' and t<200:
                        w=pair('Chest','Neck',smooth((200-t)/44),'')
                    elif t<=247:w={'Chest':1}
                    elif t<=306:w=pair('Chest','Spine2',smooth((t-247)/59),'')
                    elif t<=355:w=pair('Spine2','Spine',smooth((t-306)/49),'')
                    else:w=pair('Spine','Hips',smooth((t-355)/42),'')
                    if (part=='Jaqueta' or part.startswith('Cursor')) and t>325:
                        k=.93*smooth((t-325)/76)*smooth((x-20)/37)
                        w={key:a*(1-k) for key,a in w.items()}
                        w['Hem'+side(1 if vert.co.x>0 else -1)]=k
                elif g=='Bacia':w={'Hips':1}
                elif g.startswith('Coxa'):
                    w={ 'Hips':1 }
                    if j==2:w={'Hips':.77,'Shorts'+suf:.23}
                    if j==3:w={'Hips':.31,'Shorts'+suf:.69}
                    if j==4:w=pair('Shorts','Thigh',.47)
                    if j==5:w=pair('Shorts','Thigh',.87)
                    if j>=6:w={'Thigh'+suf:1}
                    if j<=3 and x<.1:w={'Hips':1}
                elif g.startswith('Perna'):
                    if j<=2:w=pair('Liner','Thigh',[0.,.14,.68][j])
                    elif j<5:w={'Thigh'+suf:1}
                    elif j<=6:w=pair('Thigh','Knee',.48 if j==5 else 1)
                    elif j<9:w=pair('Knee','Shin',.53 if j==7 else .9)
                    else:w=pair('Shin','Foot',smooth((t-693)/45))
                elif g.startswith('Tenis'):
                    w=pair('Foot','Toe',smooth((-y-64)/41))
                elif g.startswith('Braco'):
                    if j<2:w=pair('Clavicle','UpperArm',[.33,.86][j])
                    elif j<7:w={'UpperArm'+suf:1}
                    elif j<=8:w=pair('UpperArm','Elbow',.46 if j==7 else 1.)
                    elif j<=10:w=pair('Elbow','Forearm',.46 if j==9 else .9)
                    elif j==11:w=pair('Forearm','TwistA',.73)
                    elif j==12:w=pair('TwistA','TwistB',.48)
                    elif j==13:w=pair('TwistB','Hand',.10)
                    else:w=pair('TwistB','Hand',.75 if j==14 else 1)
                elif g.startswith('Palma'):
                    if part.startswith('Bandagens'):
                        w=pair('TwistB','Hand',smooth((j+.85)/3.75))
                    else:w={'Hand'+suf:1}
                elif g.startswith('Polegar'):
                    w=pair('Thumb','ThumbTip',smooth((j-1)/3)) if j>0 else {'Hand'+suf:1}
                elif g.startswith('Dedo'):
                    i=g[4];w=pair('Finger'+i,'Tip'+i,smooth((j-2)/2))
                    if j==0:w={'Hand'+suf:1}
                    if j==1:w=pair('Hand','Finger'+i,.65)
                else:raise ValueError(g)
                assert abs(sum(w.values())-1)<1.e-5
                for name,val in w.items():
                    if val<.00001:continue
                    if name not in groups:groups[name]=ob.vertex_groups.new(name=name)
                    groups[name].add([vert.index],float(val),'REPLACE')
            ob.parent=self.ob
            mod=ob.modifiers.new('Tigre • Linear','ARMATURE');mod.object=self.ob
            mod.use_deform_preserve_volume=False
    def start(self,key):return self.r[key][1]
    def d(self,key):return self.r[key][2]-self.r[key][1]
    def pos(self,key):return self.b[key]@self.start(key)
    def end(self,key):return self.b[key]@self.r[key][2]
    def put(self,key,q=None,at=None):
        par,a,b=self.r[key]
        tmp=self.b[par] if par else Matrix.Identity(4)
        loc=tmp@a if at is None else at
        rot=q if q is not None else tmp.to_quaternion()
        self.b[key]=Matrix.Translation(loc)@rot.to_matrix().to_4x4()@Matrix.Translation(-a)
    def keyframe(self,f=None):
        for name,(par,a,b) in self.r.items():
            delta=self.b[name]
            if par:delta=self.b[par].inverted()@delta
            basis=self.rest[name].inverted()@delta@self.rest[name]
            p=self.ob.pose.bones[name]
            q=basis.to_quaternion()
            if name in self.previous and q.dot(self.previous[name])<0:q.negate()
            self.previous[name]=q.copy()
            p.rotation_mode='QUATERNION'
            p.rotation_quaternion=q
            p.location=basis.translation if basis.translation.length>1.e-6 else (0,0,0)
            p.scale=basis.to_scale() if name.startswith('Liner') else (1,1,1)
            if f is not None:
                for k in ['rotation_quaternion','location']:p.keyframe_insert(k,frame=f,group=name)
                if name.startswith('Liner'):p.keyframe_insert('scale',frame=f,group=name)
        if f is None:bpy.context.view_layer.update()


    def legs(self,s,c):
        t=side(s);k=self.k
        hip=self.b['Hips']@self.start('Thigh'+t)
        leg=self.d('Thigh'+t); shin=self.d('Shin'+t)
        qh=self.b['Hips'].to_quaternion()
        kick=c.get('kick',0) if s<0 else 0
        if kick:
            q1=qz(-7)@qx(-104)@qy(8)
            q2=qz(-7)@qx(-80)
            qf=qz(-7)@qx(-69)
            knee=hip+q1@leg; ankle=knee+q2@shin
        else:
            x=153 if s==1 else -165
            y=-77 if s==1 else 86
            yaw=15 if s==1 else -29
            elev=0;toe=0
            if 'run' in c:
                ph=(c['run']+(0 if s==1 else .5))%1
                x=s*(76-10*cos(ph*2*pi))
                yaw=s*4
                if ph<.42:
                    y=-123+ph/.42*259
                    toe=15*smooth((ph-.27)/.16)
                else:
                    u=(ph-.42)/.58
                    y=6+130*cos(pi*u)+61*sin(pi*2*u)
                    elev=sin(pi*u)**1.16*(64+24*cos(pi*u))
                    toe=(15*(1-u)+18*sin(pi*u))*max(0,cos(pi*max(0,u-.44)))*(1-.90*math.exp(-((u-.5)/.23)**2))
            elif s<0:
                yaw+=38*c['cross']-6*c['jab']
                x+=29*c['cross']-4*c['jab']
                y-=8*c['cross']+8*c['jab']
                toe=10*c['cross']
            qf=qz(yaw)@qx(toe)
            lift=-min((qf@pt).z for pt in self.solados[t])/k-116
            target=self.p((x,y,750-elev-lift))
            if 'run' in c:
                # Preservar a folga entre a panturrilha e a barra. Limitar o encurtamento da cadeia.
                dl=(target-hip)/k
                if dl.length<249:
                    target.z=hip.z-k*sqrt(249**2-dl.x**2-dl.y**2)
            pole=V((s*(.47 if 'run' not in c else .09),-1,.04))
            knee,ankle=solve(hip,target,leg.length,shin.length,pole)
            normal=(knee-hip).cross(ankle-knee).normalized()
            restNormal=leg.cross(shin).normalized()
            q1=align(leg,restNormal,knee-hip,normal)
            q2=align(shin,restNormal,ankle-knee,normal)
        self.put('Thigh'+t,q1)
        self.put('Liner'+t,q1)
        self.b['Liner'+t] = (self.b['Liner'+t] @ Matrix.Translation(self.start('Liner'+t)) @ Matrix.Scale(.32,4) @ Matrix.Translation(-self.start('Liner'+t)))
        if kick:
            self.b['Liner'+t]=Matrix.Translation(V((0,-13.5,-27))*k)@self.b['Liner'+t]
        self.put('Shin'+t,q2)
        self.put('Knee'+t,q1.slerp(q2,.5))
        self.put('Foot'+t,qf);self.put('Toe'+t,qf)
        # Ponte do cós. A orla acompanha a raiz da coxa apenas no início da flexão.
        rise=clamp((-((knee-hip).normalized().y)-.51)/.48)
        if kick:rise=1
        if kick:self.put('Shorts'+t,qh.slerp(q1,.60),hip+V((0,-25,10))*k)
        else:self.put('Shorts'+t,qh.slerp(q1,.45),hip+V((0,-31*rise,9*rise))*k)
        hem=self.b['Hips']@self.start('Hem'+t)
        self.put('Hem'+t,qh@qx(-rise*20),hem+qh@V((s*6*rise,-11*rise,19*rise))*k)

    def arms(self,s,c):
        t=side(s);k=self.k
        hit=c['jab'] if s>0 else c['cross']
        chest=self.b['Chest'].to_quaternion()
        self.put('Clavicle'+t,chest@qz(-s*(4+hit*13))@qy(-s*(3+hit*7)))
        shoulder=self.end('Clavicle'+t)
        anchor=self.pos('Neck')
        u=self.d('UpperArm'+t);v=self.d('Forearm'+t)
        z= -22-10*s+4*c['breath']
        guard=V((s*(84+3*s),-127-17*s,z))
        pole=V((.87*s,.06,-1))
        if c.get('closed'):
            guard=V((s*72,-126-11*s,2+4*s))
        if 'run' in c:
            swing=cos(2*pi*c['run'])*s
            guard=V((s*103,-101+swing*76,-62-33*swing))
            pole=V((.5*s,.58,-1))
        other=c['cross'] if s>0 else c['jab']
        guard+=V((-s*4*other,-8*other,17*other))
        target=anchor+guard*k
        reach=V((-s*.337,-1,.135 if s>0 else .175)).normalized()
        target=target.lerp(shoulder+reach*(u.length+v.length)*.998,hit)
        pole=pole.lerp(V((s*.45,.11,-1)),hit)
        elbow,wrist=solve(shoulder,target,u.length,v.length,pole)
        d1=elbow-shoulder;d2=wrist-elbow
        norm=d1.cross(d2).normalized()
        q1=align(u,u.cross(V((0,-1,0))),d1,norm)
        q2=align(v,v.cross(V((0,-1,0))),d2,norm)
        self.put('UpperArm'+t,q1)
        self.put('Elbow'+t,q1.slerp(q2,.5))
        self.put('Forearm'+t,q2)
        handdir=V((-s*.36,-.45,.86)).normalized()
        if 'run' in c:handdir=V((-s*.25,-.75,.63)).normalized()
        handdir=handdir.lerp(reach,hit).normalized()
        palm=V((-s,.23,-.17)).lerp(V((-.52*s,0,-.85)),hit).normalized()
        qhand=align(self.d('Hand'+t),V((0,-1,0)),handdir,palm)
        foredir=d2.normalized()
        aligned=(qhand@v).rotation_difference(foredir)@qhand
        twist=aligned@q2.inverted()
        angle=2*math.atan2(V((twist.x,twist.y,twist.z)).dot(foredir),twist.w)
        angle=(angle+pi)%(2*pi)-pi
        self.put('TwistA'+t,Quaternion(foredir,angle/3)@q2)
        self.put('TwistB'+t,Quaternion(foredir,angle*2/3)@q2)
        self.put('Hand'+t,qhand)
        curl=Quaternion(V((1,0,.42*s)).normalized(),rad(-94))
        bend=Quaternion(V((1,0,.42*s)).normalized(),rad(-191))
        for i in range(4):
            self.put('Finger%d'%i+t,qhand@curl)
            self.put('Tip%d'%i+t,qhand@bend)
        self.put('Thumb'+t,qhand@self.d('Thumb'+t).rotation_difference(V((s*5,-22,-16))))
        self.put('ThumbTip'+t,qhand@self.d('ThumbTip'+t).rotation_difference(V((-s*23,-7,-14))))

    def pose(self,c,f=None):
        k=self.k
        self.b.clear()
        self.put('Root',I)
        yaw=c['yaw'];lean=c['lean']; twist=c['twist']
        self.put('Hips',qz(yaw),self.start('Hips')+V(c['shift'])*k)
        self.put('Spine',qz(yaw*.72+twist*.28)@qx(lean*.59))
        self.put('Spine2',qz(yaw*.4+twist*.6)@qx(lean*.88))
        self.put('Chest',qz(twist)@qx(lean)@qy(c['roll']))
        self.put('Neck',qz(twist*.54)@qx(lean*.61))
        self.put('Head',qz(c['head'])@qx(c['nod']))
        q=self.b['Head'].to_quaternion()
        self.put('PonyBase',q@qx(c['hair']*.38))
        self.put('PonyTip',q@qx(c['hair'])@qy(c['roll']))
        for s in (1,-1):
            self.legs(s,c)
            self.arms(s,c)
        self.keyframe(f)

def idle(p=0):
    f=p*2*pi
    a=sin(f);b=cos(f)
    return dict(yaw=-17+1.4*a,twist=-23+2*a,lean=8+1.4*a,roll=1+1.1*a,
        shift=(5*a,-2+6*a,-49+6*b),head=-10+1.8*a,nod=3+1.5*a,
        hair=-3+5*sin(f-.7),breath=b,jab=0,cross=0)
def run(p):
    f=p*2*pi; a=cos(f);b=sin(f); c=cos(2*f)
    return dict(yaw=-11*a,twist=15*a,lean=23.5+1.5*c,roll=-5*b,
        shift=(9*b,1,-34-11*sin(2*f)),head=3*a,nod=4+2*b,
        hair=12+11*sin(2*f-1),breath=c,jab=0,cross=0,run=p)
def strike(f):
    c=idle()
    # antecipação, dois quadros de contato do jab, três do direto, recuperação
    keys=[(1,0,0,0),(3,0,0,1),(6,1,0,0),(7,1,0,0),(10,0,0,0),(13,0,1,0),(15,0,1,0),(20,0,0,0)]
    for (l,*a),(r,*b) in zip(keys,keys[1:]):
        if l<=f<=r:
            t=smooth((f-l)/(r-l))
            j,d,u=(x+(y-x)*t for x,y in zip(a,b))
            break
    c.update(jab=j,cross=d,twist=-23-19*j+57*d+8*u,yaw=-17-6*j+38*d+6*u,
            lean=8+6*j+12*d-4*u,roll=1-4*j+5*d,
            shift=(14*j+21*d,-2-26*j-49*d+10*u,-43-5*j-8*d-11*u),
            head=-10+6*j+13*d,nod=3+3*j+5*d,hair=c['hair']+13*j+17*d-9*u)
    return c
clips={'Idle_Combat':(25,lambda f:idle((f-1)/24)),'Run':(17,lambda f:run((f-1)/16)),'AA1_JabCross':(20,strike)}
def animate(rig):
    ob=rig.ob
    ad=ob.animation_data
    for name,(n,fn) in clips.items():
        action=bpy.data.actions.new(name)
        ad.action=action
        rig.previous={}
        for f in range(1,n+1):rig.pose(fn(f),f)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for pt in curve.keyframe_points:pt.interpolation='LINEAR'
        ad.action=None
        track=ad.nla_tracks.new()
        track.name=name
        strip=track.strips.new(name,1,action)
        strip.name=name;strip.extrapolation='NOTHING';strip.blend_type='REPLACE'
        track.mute=True
    rig.scene.frame_start=1;rig.scene.frame_end=25
    play(rig.scene,ob,'Idle_Combat',1)

def play(scene,ob,name,f):
    for tr in ob.animation_data.nla_tracks:tr.mute=(tr.name!=name)
    scene.frame_set(f)
    bpy.context.view_layer.update()
def setup(geometry,atlas):
    folder=BASE/'evidence'/geometry
    scene=fresh(folder/'Versions'/f'geometria_{geometry}.blend')
    mat.HOT=2.25
    apply_uv(scene,BASE/'evidence'/atlas)
    studio(scene)
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None';scene.view_settings.exposure=-.55
    moba(scene,model(scene),dim=(1920,1080))
    rig=Rig(scene)
    return scene,rig

