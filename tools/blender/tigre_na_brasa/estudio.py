from pathlib import Path
import bpy,sys,json,math,numpy as np,bmesh,hashlib
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

BASE=Path(__file__).resolve().parent
ASSET=BASE.parents[2]/'assets/characters/tigre_na_brasa'
def fresh(path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path:
        with bpy.data.libraries.load(str(path)) as (src,dst): dst.scenes=src.scenes
        old=bpy.context.scene
        bpy.context.window.scene=dst.scenes[0]
        bpy.data.scenes.remove(old)
    return bpy.context.scene

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,data):
    with open(path,'x',encoding='utf8') as f: json.dump(data,f,ensure_ascii=False,indent=2,sort_keys=True)
def model(scene):
    return [o for o in scene.objects if o.type=='MESH' and o.get('part')]
def points(objects):
    dep=bpy.context.evaluated_depsgraph_get()
    return np.array([ob.matrix_world@v.co for ob in [obj.evaluated_get(dep) for obj in objects] for v in ob.data.vertices])
def bbox(objects):
    p=points(objects)
    return dict(min=p.min(0).tolist(),max=p.max(0).tolist(),min_z=float(p[:,2].min()),max_z=float(p[:,2].max()),height=float(p[:,2].ptp() if hasattr(p[:,2],'ptp') else np.ptp(p[:,2])),size=np.ptp(p,axis=0).tolist())
def census(objects):
    dep=bpy.context.evaluated_depsgraph_get()
    res={}
    for o in objects:
        mesh=o.evaluated_get(dep).data
        mesh.calc_loop_triangles()
        bm=bmesh.new();bm.from_mesh(mesh)
        res[o.get('part',o.name)]=dict(vertices=len(mesh.vertices),faces=len(mesh.polygons),
            triangles=len(mesh.loop_triangles),quads=sum(len(p.vertices)==4 for p in mesh.polygons),
            boundaries=sum(e.is_boundary for e in bm.edges),multi_face=sum(len(e.link_faces)>2 for e in bm.edges),
            zero_area=sum(f.calc_area()<1e-11 for f in bm.faces))
        bm.free()
    return dict(meshes=res,totals={k:sum(m[k] for m in res.values()) for k in next(iter(res.values()))},bbox=bbox(objects))
def look(ob,at):
    ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
def studio(scene):
    scene.render.engine='CYCLES'
    scene.cycles.samples=16
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=True
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.12
    scene.world=bpy.data.worlds.new('Luz ambiente')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.54,.55,.60,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.55
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices: d.use=d.type=='OPTIX'
        if any(d.use for d in prefs.devices):scene.cycles.device='GPU'
    except Exception as e: print(e)
    for name,loc,power,rgb,size in [('Key',(-3,-4,5),420,(1,.84,.69),3),('Fill',(4,-2.5,3),245,(.78,.84,1),3),
                                   ('Rim',(1,2.5,4),480,(1,.74,.54),2.1),('Edge',(-3,1,2.5),130,(.8,.83,1),1.7)]:
        lamp=bpy.data.lights.new(name,'AREA'); lamp.energy=power;lamp.color=rgb;lamp.shape='DISK';lamp.size=size
        o=bpy.data.objects.new(name,lamp);scene.collection.objects.link(o)
        o.location=loc;look(o,(0,0,1))
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0001))
    floor=bpy.context.object;floor.name='Piso_Auditoria'
    mat=bpy.data.materials.new('Estudio_Cinza_Oliva')
    mat.use_nodes=True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.175,.171,.126,1.)
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
    floor.data.materials.append(mat)
    return floor
def camera(scene,name,at=(0,0,.95),yaw=0,pitch=0,dist=5,ortho=2.07,dim=(960,1120)):
    cam=scene.objects.get(name)
    if not cam:
        cam=bpy.data.objects.new(name,bpy.data.cameras.new(name));scene.collection.objects.link(cam)
    a=math.radians(yaw);b=math.radians(pitch)
    cam.location=Vector(at)+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*dist
    look(cam,at);cam.data.lens=78;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=24
    cam.data.type='ORTHO' if ortho else 'PERSP'
    if ortho:cam.data.ortho_scale=ortho
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=dim
    bpy.context.view_layer.update()
    return cam
def projection(scene,objects):
    cam=scene.camera
    a=np.array([world_to_camera_view(scene,cam,Vector(x)) for x in points(objects)])
    return dict(pitch=math.degrees(math.asin((cam.matrix_world.to_quaternion()@Vector((0,0,1))).z)),
                lens_mm=cam.data.lens,coverage=float(np.ptp(a[:,1])),location=list(cam.location),
                camera=cam.name,bounds_xy=[a[:,:2].min(0).tolist(),a[:,:2].max(0).tolist()])
def render(scene,path):
    if Path(path).exists():raise FileExistsError(path)
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
def add_wire(scene,objects):
    curve=bpy.data.curves.new('Arestas da malha','CURVE')
    curve.dimensions='3D';curve.resolution_u=1;curve.bevel_depth=.00102;curve.bevel_resolution=0
    mat=bpy.data.materials.new('Aresta');mat.use_nodes=True
    sh=mat.node_tree.nodes['Principled BSDF'];sh.inputs['Base Color'].default_value=(.002,.006,.016,1)
    sh.inputs['Roughness'].default_value=1.
    curve.materials.append(mat)
    for obj in objects:
        if obj['region'] in ('Head','Rabo','Cigarro') or obj['region'].startswith(('Dedo','Tenis','Palma','Polegar')):continue
        mesh=obj.data
        for e in mesh.edges:
            line=curve.splines.new('POLY')
            line.points.add(1)
            for i,k in enumerate(e.vertices):
                v=mesh.vertices[k]
                line.points[i].co=(*v.co,1)
    ob=bpy.data.objects.new('Wire',curve);scene.collection.objects.link(ob)
    white=bpy.data.materials.new('Clay');white.use_nodes=True
    white.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.57,.66,.74,1)
    for obj in objects:
        for m in obj.material_slots:m.material=white
    return ob
def gate1(it):
    out=BASE/'evidence'/it
    src=out/'Versions'/('geometria_'+it+'.blend')
    scene=fresh(src)
    objs=model(scene)
    measured=census(objs)
    head=bbox([o for o in objs if o['region'] in ('Head','Rabo')])
    measured.update(version=bpy.app.version,source_sha256=sha(src),head=head,head_ratio=measured['bbox']['height']/head['height'],metric=[scene.unit_settings.system,scene.unit_settings.scale_length],
       soles={side:bbox([o for o in objs if o['part']=='Solado.'+side]) for side in ('L','R')},
       ponytail=bbox([o for o in objs if o['part'].startswith('Dread_')]))
    floor=studio(scene)
    floor.hide_render=True
    measured.update(engine=scene.render.engine,device=scene.cycles.device,views={})
    for name,yaw in [('01_front_apose',0),('02_side_apose',90),('03_back_apose',180)]:
        camera(scene,'Orto',yaw=yaw,dim=(980,1180))
        measured['views'][name]=projection(scene,objs)
        render(scene,out/(name+'.png'))
    add_wire(scene,objs)
    camera(scene,'Articulacoes',at=(0,0,1.025),yaw=11,pitch=4,ortho=1.16,dim=(1120,1260))
    render(scene,out/'04_wireframe_joints.png')
    write(out/'geometria.json',measured)
if __name__=='__main__':gate1(sys.argv[-1])

