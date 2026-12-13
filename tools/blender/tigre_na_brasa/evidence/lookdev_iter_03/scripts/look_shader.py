"""Rede PBR do Tigre e estúdio de leitura. Entradas de dados são Non-Color."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
from look_film import film,scale_fog,rim
HOT=6.65
NORM_SCALE=1.
STOPS=[(0.,'000000'),(.15,'000000'),(.25,'FF3B00'),(.45,'FF3B00'),(.60,'FF9E00'),(.80,'FF9E00'),(.90,'FFF4B8'),(1.,'FFF4B8')]
TEX=('Albedo','Normal','Roughness','Metallic','EmissiveMask')
def lin(col):
    x=np.array(list(bytes.fromhex(col)))/255.
    return (*np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4).tolist(),1.)
def degree_path(out,tag):return out/f'T_Tigre_{tag}.png'
def style(scene):
    gpu(scene,40);lights(scene)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Punchy'
    scene.view_settings.exposure=-.13
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.446
    for name,xyz,e,size,col in [
        ('Key',(-2.85,-3.85,4.9),368,2.25,(1.,.862,.76)),
        ('Fill',(3.7,-3.2,3.45),203,3.3,(.849,.91,1.)),
        ('Rim',(1.43,1.95,3.3),318,1.75,(1.,.803,.60)),
        ('Edge',(-2.22,.89,2.26),137,1.35,(.796,.802,1.))]:
        light=scene.objects[name];light.location=xyz;look(light,(0,-.1,1.1))
        light.data.energy=e;light.data.size=size;light.data.color=col
    for ob in scene.objects:
        if ob.type=='LIGHT':ob.data.use_shadow=True
    stage(scene,False)
    film(scene)
def stage(scene,olive):
    fl=scene.objects['Piso_Auditoria'];fl.hide_render=False
    mat=fl.active_material
    tree=mat.node_tree;tree.nodes.clear()
    new=tree.nodes.new;link=tree.links.new
    out=new('ShaderNodeOutputMaterial');out.location=(500,110)
    diff=new('ShaderNodeBsdfDiffuse');diff.location=(-130,130)
    diff.inputs[0].default_value=(.115,.112,.084,1) if olive else (.143,.14,.144,1)
    gen=new('ShaderNodeNewGeometry');gen.location=(-970,260)
    l=new('ShaderNodeVectorMath');l.operation='LENGTH';l.location=(-745,280)
    link(gen.outputs['Position'],l.inputs[0])
    mapping=new('ShaderNodeMapRange');mapping.interpolation_type='SMOOTHERSTEP';mapping.location=(-470,360)
    link(l.outputs['Value'],mapping.inputs[0])
    mapping.inputs[1].default_value=.46 if not olive else .71
    mapping.inputs[2].default_value=3.35 if not olive else 5.25
    mapping.inputs[3].default_value=0.;mapping.inputs[4].default_value=1.
    constant=new('ShaderNodeEmission');constant.location=(-130,-80)
    constant.inputs[0].default_value=(.167,.156,.115,1) if olive else (.208,.201,.202,1.)
    mx=new('ShaderNodeMixShader');mx.location=(155,115)
    link(mapping.outputs[0],mx.inputs[0]);link(diff.outputs[0],mx.inputs[1]);link(constant.outputs[0],mx.inputs[2])
    link(mx.outputs[0],out.inputs['Surface'])
def bloom(scene):
    group=bpy.data.node_groups.new('Lombra • Fotometria','CompositorNodeTree')
    group.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rl=group.nodes.new('CompositorNodeRLayers');rl.location=(-450,120);rl.scene=scene
    g=group.nodes.new('CompositorNodeGlare');g.name='Lombra • Fog Glow';g.label='Brasa • Fog Glow';g.location=(-125,116)
    for k,v in {'Type':'Fog Glow','Quality':'High','Threshold':1.42,'Smoothness':.17,'Size':.25,'Strength':.44,'Saturation':1.14}.items():g.inputs[k].default_value=v
    end=group.nodes.new('NodeGroupOutput');end.location=(265,116)
    group.links.new(rl.outputs['Image'],g.inputs['Image']);group.links.new(g.outputs['Image'],end.inputs['Image'])
    scene.compositing_node_group=group;scene.render.use_compositing=True
    return g
def glaze(scene,rig,out):
    if 'Lombra' in rig:del rig['Lombra']
    rig['Lombra_Hot']=.0
    rig.id_properties_ui('Lombra_Hot').update(min=0.,max=1.,soft_min=0.,soft_max=1.,
          description='Lombra normalizada. Estado Quente a partir de 0,50. O mesmo controle governa listras e brasa.')
    for mn in MAT_KEYS:
        mat=bpy.data.materials[mn]
        if mat.node_tree.animation_data:mat.node_tree.animation_data_clear()
        mat.node_tree.nodes.clear()
        for k in list(mat.keys()):del mat[k]
    for im in list(bpy.data.images):
        if im.name.startswith('T_Tigre_'):bpy.data.images.remove(im)
    imgs={}
    for tag in TEX:
        path=degree_path(out,tag)
        im=bpy.data.images.load(str(path),check_existing=False);im.name=path.name
        if tag!='Albedo':im.colorspace_settings.name='Non-Color'
        im.pack();imgs[tag]=im
    for mn in MAT_KEYS:
        mat=bpy.data.materials[mn]
        tree=mat.node_tree
        p=tree.nodes.new('ShaderNodeBsdfPrincipled');p.location=(40,355)
        finish=tree.nodes.new('ShaderNodeOutputMaterial');finish.location=(455,355)
        tree.links.new(p.outputs[0],finish.inputs['Surface'])
        p.inputs['Emission Strength'].default_value=0.
        p.inputs['Emission Color'].default_value=(0.,0.,0.,1.)
        def image_tex(tag,position):
            el=tree.nodes.new('ShaderNodeTexImage');el.location=position
            el.image=imgs[tag];el.name=tag;el.label=tag+' · 2048';el.interpolation='Linear'
            el.extension='EXTEND';return el
        alb=image_tex('Albedo',(-880,740));tree.links.new(alb.outputs['Color'],p.inputs['Base Color'])
        met=image_tex('Metallic',(-880,424));tree.links.new(met.outputs['Color'],p.inputs['Metallic'])
        rough=image_tex('Roughness',(-880,109));tree.links.new(rough.outputs['Color'],p.inputs['Roughness'])
        nor=image_tex('Normal',(-880,-210))
        n=tree.nodes.new('ShaderNodeNormalMap');n.location=(-395,-190)
        n.space='TANGENT';n.uv_map='UV_Tigre'
        n.inputs['Strength'].default_value=NORM_SCALE
        tree.links.new(nor.outputs['Color'],n.inputs['Color']);tree.links.new(n.outputs[0],p.inputs['Normal'])
        if mn=='Tigre_Lombra':
            msk=image_tex('EmissiveMask',(-880,-540))
            col=tree.nodes.new('ShaderNodeValToRGB');col.name='Brasa_HDR';col.label='Laranja • âmbar • núcleo';col.location=(-460,-530)
            ramp=col.color_ramp;ramp.interpolation='LINEAR'
            ramp.elements[0].color=lin(STOPS[0][1]);ramp.elements[1].color=lin(STOPS[-1][1])
            for pos,clr in STOPS[1:-1]:ramp.elements.new(pos).color=lin(clr)
            tree.links.new(msk.outputs['Color'],col.inputs['Fac'])
            tree.links.new(col.outputs[0],p.inputs['Emission Color'])
            dr=p.inputs['Emission Strength'].driver_add('default_value').driver
            var=dr.variables.new();var.name='hot';var.type='SINGLE_PROP'
            var.targets[0].id=rig;var.targets[0].data_path='["Lombra_Hot"]'
            dr.expression=f'{HOT:.5f} if hot >= 0.5 else 0.0'
            mat['hot_strength']=HOT;mat['Lombra_threshold']=.50
            mat['temperature_srgb']=json.dumps(STOPS)
        tree.nodes.active=alb
def set_heat(s,r,a):
    r['Lombra_Hot']=float(a);r.update_tag()
    s.frame_set(s.frame_current);bpy.context.view_layer.update()
    tree=bpy.data.materials['Tigre_Lombra'].node_tree.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value
def snapshot(s,r):
    glare=s.compositing_node_group.nodes['Lombra • Fog Glow']
    info=dict(version=bpy.app.version,engine=s.render.engine,color=[s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure],
        params={k:glare.inputs[k].default_value for k in ['Type','Quality','Threshold','Smoothness','Size','Strength','Saturation']},
        textures={},materials={},levels={str(x):set_heat(s,r,x) for x in [0.,.49,.5,1.,.01]})
    for mat in bpy.data.materials:
        if mat.name not in MAT_KEYS:continue
        tr=mat.node_tree;p=tr.nodes['Principled BSDF']
        info['materials'][mat.name]={i.name:[x.from_node.name for x in i.links] for i in p.inputs if i.is_linked}
        for n in tr.nodes:
            if n.type=='TEX_IMAGE':
                im=n.image
                info['textures'][im.name]=dict(size=list(im.size),space=im.colorspace_settings.name,
                    packed=hashlib.sha256(im.packed_file.data).hexdigest())
            if n.type=='VALTORGB':info['ramp']=[[x.position,list(x.color)] for x in n.color_ramp.elements]
    set_heat(s,r,0.)
    return info
def setup_model(it,src,art):
    out=evidence(it);p=evidence(src)/'Versions'/'A_escultura_uv.blend'
    s,r=restore(p)
    style(s);glaze(s,r,evidence(art));rim(s,r)
    hero(s);play(s,r,'Idle_Combat',1);data=snapshot(s,r)
    data.update(source=sha(p),art=art,geometry=src)
    print('Rede',data['levels'],data['params'],flush=True)
    dst=out/'Versions'/'B_lookdev.blend'
    if dst.exists():raise FileExistsError(dst)
    bpy.data.libraries.write(str(dst),{s},fake_user=True,compress=True)
    s,r=restore(dst)
    data=snapshot(s,r)
    data.update(source=sha(p),art=art,geometry=src)
    data['scene']=sha(dst)
    print('Reabertura',data['levels'])
    write(out/'B_shader.json',data)
if __name__=='__main__':setup_model(*sys.argv[-3:])

