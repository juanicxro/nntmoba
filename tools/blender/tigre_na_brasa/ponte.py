"""Entrada pelo Blender Bridge. Salva só a cena do personagem em uma biblioteca isolada."""
from pathlib import Path
import bpy,bmesh,numpy as np,runpy
from mathutils import Vector
base=Path(__file__).resolve().parent

def create(output,iteration):
    geom=runpy.run_path(str(base/'forma.py'))
    specs=geom['build']()
    t_min=min(float(o['pts'][:,2].min()) for o in specs)
    t_max=max(float(o['pts'][:,2].max()) for o in specs)
    scale=1.90/(t_max-t_min)
    scene=bpy.data.scenes.new('Tigre_v0_'+iteration)
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.render.fps=24
    scene['reference_scale']=scale; scene['floor_t']=t_max
    coll=bpy.data.collections.new('Tigre_na_Brasa')
    scene.collection.children.link(coll)
    colors={}
    for key,hexcode in geom['P'].items():
        mat=bpy.data.materials.new('Estudo_'+key)
        mat.use_nodes=True
        shader=mat.node_tree.nodes.get('Principled BSDF')
        color=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1.,)
        shader.inputs['Base Color'].default_value=color
        shader.inputs['Roughness'].default_value=.43 if key in ('ouro','prata') else .85
        mat.diffuse_color=color
        colors[key]=mat
    for ix,o in enumerate(specs):
        mesh=bpy.data.meshes.new(o['name'])
        points=o['pts'].copy()
        points[:,2]=t_max-points[:,2]
        mesh.from_pydata((points*scale).tolist(),[],o['faces'])
        if mesh.validate(verbose=True): raise ValueError(o['name'])
        palette=list(dict.fromkeys(o['mats']))
        for col in palette: mesh.materials.append(colors[col])
        for f,col in zip(mesh.polygons,o['mats']):
            f.material_index=palette.index(col)
            f.use_smooth=len(f.vertices)==4
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        for edge in bm.edges:
            a,b=[v.index//o['n'] for v in edge.verts]
            if (a==b and a in o['sharp']) or any(len(f.verts)>4 for f in edge.link_faces):
                edge.smooth=False
        bm.to_mesh(mesh);bm.free();mesh.update()
        obj=bpy.data.objects.new(o['name'],mesh)
        obj['part_index']=ix;obj['part']=o['name'];obj['region']=o['group']
        coll.objects.link(obj)
    if bpy.context.window:
        bpy.context.window.scene=scene
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.region_3d.view_distance=3.05
                sp.region_3d.view_location=(0,0,.96)
                sp.region_3d.view_rotation=Vector((-.25,1,-.14)).to_track_quat('-Z','Y')
                sp.shading.color_type='MATERIAL'
                sp.overlay.show_overlays=False
    bpy.data.libraries.write(str(output),{scene},fake_user=True,compress=True)
    print('Tigre',scene.name,len(scene.objects),Path(output).name)

