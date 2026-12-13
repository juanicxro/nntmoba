"""Utilitários Blender para os três portões do passe de lookdev."""
import sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from provas import *
from exportar import select
HERO=(0,-.035,.895)
YAW=11
PITCH=10
RES=(912,1248)
N=2048
def source(it):
    return BASE/'evidence'/it/'Versions'/('base_lookdev_'+it[-2:]+'.blend')
def restore(path):
    s=fresh(path)
    r=next(o for o in s.objects if o.type=='ARMATURE')
    for o in s.objects:
        if o.get('part'):o.name=o['part']
        else:o.name=re.sub(r'\.\d+$','',o.name)
        if o.data:o.data.name=o.name
    for a in bpy.data.materials:a.name=re.sub(r'\.\d+$','',a.name)
    for tr in r.animation_data.nla_tracks:
        tr.strips[0].action.name=tr.name
    play(s,r,'Idle_Combat',1)
    return s,r
def gpu(s,samples=28):
    s.render.engine='CYCLES';s.cycles.samples=samples
    s.cycles.use_denoising=True;s.cycles.max_bounces=5
    s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=2
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
    s.render.resolution_percentage=100
    s.render.film_transparent=False
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.use_compositing=True
    s.render.filter_size=1.12
def lights(scene,clay=False):
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.10
    params=[
        ('Key',(-2.05,-3.2,4.7),278,(1.,.874,.783),2.15),
        ('Fill',(3.25,-2.25,2.8),128,(.753,.827,1.),2.8),
        ('Rim',(1.45,1.93,3.0),327,(1.,.74,.495),1.65),
        ('Edge',(-2.05,.6,2.48),128,(.834,.810,1.),1.38)]
    for name,xyz,e,c,size in params:
        o=scene.objects[name];o.location=xyz;look(o,(0,-.03,1.10))
        o.data.energy=e;o.data.size=size;o.data.color=(1.,1.,1.) if clay else c
        if clay:
            xyz,energy,diameter={
                'Key':((-3.2,-2.2,4.37),332,1.34),
                'Fill':((2.65,-2.54,2.4),76,2.6),
                'Rim':((2.0,1.42,3.4),197,1.6),
                'Edge':((-2.25,.9,2.9),66,1.43)}[name]
            o.location=xyz;look(o,(0,-.03,1.10));o.data.energy=energy;o.data.size=diameter
    w=scene.world.node_tree.nodes.get('Background')
    w.inputs[0].default_value=(.55,.55,.55,1.) if clay else (.51,.45,.525,1.)
    w.inputs[1].default_value=.19 if clay else .365
def floor(scene,olive=False):
    fl=scene.objects['Piso_Auditoria'];fl.hide_render=False
    p=fl.active_material.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(.178,.166,.121,1) if olive else (.135,.131,.146,1)
    p.inputs['Roughness'].default_value=.96
    return fl
def hero(scene,size=RES,scale=2.013):
    return camera(scene,'Cam_Hero',HERO,yaw=YAW,pitch=PITCH,ortho=scale,dim=size)
def coords(scene,obj):
    inv=scene.camera.matrix_world.inverted()
    return np.array([inv@Vector(v) for v in points([obj])])[:,:2]*[520,-520]+[380,520]
def mat_simple(name,color,rough=.74,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*color,1.)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m
def replace(s,material):
    for o in model(s):
        for sl in o.material_slots:sl.material=material
def loadmeta(f):
    return json.loads(Path(f).read_text(encoding='utf8'))
def evidence(it):
    return BASE/'evidence'/it

