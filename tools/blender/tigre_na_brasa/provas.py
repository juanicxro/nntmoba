from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from rig import *
from intersecoes import verify,intersections

def capture(scene):
    """Captura linear do Cycles. As pranchas só agrupam os quadros em tamanho nativo."""
    fmt=scene.render.image_settings
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'quadro.exr'
        fmt.file_format='OPEN_EXR';fmt.color_depth='16'
        render(scene,path)
        im=bpy.data.images.load(str(path))
        a=np.empty(len(im.pixels),np.float32)
        im.pixels.foreach_get(a)
        a=a.reshape((im.size[1],im.size[0],4)).copy()
        bpy.data.images.remove(im)
        fmt.file_format='PNG';fmt.color_depth='8';fmt.color_mode='RGB'
        return a
def panel(scene,out,rows):
    if out.exists():raise FileExistsError(out)
    array=np.vstack([np.hstack(row) for row in rows[::-1]])
    h,w=array.shape[:2]
    im=bpy.data.images.new('Contact',width=w,height=h,alpha=True,float_buffer=True)
    im.pixels.foreach_set(np.ascontiguousarray(array).ravel())
    im.save_render(str(out),scene=scene)
    bpy.data.images.remove(im)
def detail(scene,yaw,pitch,at=(0,0,.91),size=(680,840),scale=2.04):
    camera(scene,'Close',at,yaw,pitch,ortho=scale,dim=size)
def game(scene,size):
    scene.camera=scene.objects['Cam_MOBA_56']
    scene.render.resolution_x,scene.render.resolution_y=size
    bpy.context.view_layer.update()
def footpos(objs):
    return {s:float(points([o for o in objs if o['part']=='Solado.'+s])[:,2].min()) for s in ['L','R']}
def frame_state(scene,rig,objs):
    ob=rig.ob
    root=ob.pose.bones['Root'];hip=ob.pose.bones['Hips'];neck=ob.pose.bones['Neck']
    thigh=ob.pose.bones['Thigh.R']
    return dict(root=list(root.head),root_local=list(root.location),floor=footpos(objs),
        forward_tilt=math.degrees(math.atan2(hip.head.y-neck.head.y,neck.head.z-hip.head.z)),
        right_thigh_from_down=math.degrees(thigh.vector.angle(V((0,0,-1)))),
        sockets={n:list(obj.matrix_world.translation) for n,obj in rig.sockets.items()})
def check_weights(objs):
    weights=[[g.weight for g in v.groups if g.weight>0] for o in objs for v in o.data.vertices]
    return dict(max_bone_influences=max(map(len,weights)),min_bone_influences=min(map(len,weights)),
          max_weight_sum_error=max(abs(1-sum(a)) for a in weights),vertices=len(weights))
def audit(scene,rig,objs):
    ob=rig.ob
    a=dict(weights=check_weights(objs),bones=[b.name for b in ob.data.bones if b.use_deform],frames={},
          nla={t.name:[t.strips[0].frame_start,t.strips[0].frame_end] for t in ob.animation_data.nla_tracks},
          fps=scene.render.fps,sockets={n:v.parent_bone for n,v in rig.sockets.items()},loops={})
    for n,(length,fn) in clips.items():
        states={}
        for f in range(1,length+1):
            play(scene,ob,n,f)
            states[f]=frame_state(scene,rig,objs)
            if f==1:
                first=points(objs)
                if n=='Idle_Combat':idle_first=first
                if n=='AA1_JabCross':a['strike_enter_max_vertex_delta']=float(np.max(abs(first-idle_first)))
        a['frames'][n]=states
        a['loops'][n]=float(np.max(abs(points(objs)-first)))
    a['max_root_error']=max(abs(x) for states in a['frames'].values() for state in states.values() for x in state['root']+state['root_local'])
    return a

def gate3(it,geom,atlas):
    out=BASE/'evidence'/it
    scene,rig=setup(geom,atlas)
    ob=rig.ob;objs=model(scene)
    scene.cycles.samples=12
    floor=scene.objects['Piso_Auditoria']
    floor.hide_render=True
    states=[];imgs=[]
    for c,yaw in [(dict(idle(),closed=True),8),(dict(idle(),kick=1,shift=(57,5,-30),twist=-8,yaw=0,lean=-6),56)]:
        rig.pose(c)
        detail(scene,yaw,7,at=(0,-.13 if c.get('kick') else 0,.92),size=(830,900),scale=2.05)
        states.append(dict(frame_state(scene,rig,objs),cloth_intersections=intersections(scene)))
        imgs.append(capture(scene))
    panel(scene,out/'08_stress_poses.png',[imgs])
    animate(rig)
    a=audit(scene,rig,objs)
    write(out/'intersecoes.json',verify(scene,ob))
    a['stress']=states
    a['views']={}
    for i,shots in enumerate([[('Idle_Combat',1),('Run',3)],[('AA1_JabCross',6),('AA1_JabCross',13)]]):
        top=[];lower=[]
        for j,(n,f) in enumerate(shots):
            play(scene,ob,n,f)
            floor.hide_render=False
            game(scene,(960,720))
            a['views'][f'{n}_{f}']=projection(scene,objs)
            top.append(capture(scene))
            floor.hide_render=True
            yaw=8 if i==0 and j==0 else (50 if i==0 else (49 if j==0 else -52))
            detail(scene,yaw,10,at=(0,-.15 if i else 0,.9),size=(960,990),scale=2.03)
            lower.append(capture(scene))
        panel(scene,out/('09_anim_idle_run.png' if i==0 else '10_anim_jab_cross.png'),[top,lower])
    # Verificar rotação da guarda e as passadas de perfil.
    extra=[]
    for n,frames in [('Idle_Combat',[1,13]),('Run',[1,5,9,13]),('AA1_JabCross',[3,6,10,13,17,20])]:
        for f in frames:
            play(scene,ob,n,f)
            detail(scene,(-25 if f==1 else 78) if n=='Idle_Combat' else (64 if n=='Run' else 23),
                   10,at=(0,-.08,.91),size=(390,470),scale=2.13)
            extra.append(capture(scene))
    panel(scene,out/'10b_movimento.png',[extra[i:i+4] for i in range(0,12,4)])
    write(out/'rig.json',a)
    play(scene,ob,'Idle_Combat',1)
    floor.hide_render=False
    game(scene,(1920,1080))
    bpy.data.libraries.write(str(out/'Versions'/'animacao.blend'),{scene},fake_user=True,compress=True)
if __name__=='__main__':gate3(*sys.argv[-3:])

