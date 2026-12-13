"""Composição do passe de emissão, sem contaminar as bordas de ouro com bloom.
A rampa e a intensidade continuam em HDR no shader. A conversão para o monitor
trata a luz refletida e a fonte quente com exposições separadas.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
def film(scene):
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0.;scene.view_settings.gamma=1.
    scene.view_layers[0].use_pass_emit=True
    scene.view_layers[0].cycles.denoising_store_passes=True
    group=bpy.data.node_groups.new('Lombra • Estúdio HDR','CompositorNodeTree')
    group.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    scene.compositing_node_group=group;scene.render.use_compositing=True
    link=group.links.new
    def node(kind,label,x,y):
        n=group.nodes.new(kind);n.location=(x,y);n.label=label;n.name=label
        return n
    def bind(inp,src):
        if isinstance(src,(float,int)):inp.default_value=float(src)
        elif isinstance(src,(list,tuple)):inp.default_value=src
        else:link(src,inp)
    def func(op,x,y,a,b,name):
        n=node('ShaderNodeMath',name,x,y);n.operation=op
        bind(n.inputs[0],a);bind(n.inputs[1],b)
        return n.outputs[0]
    def mix(op,x,y,a,b,name,factor=1.):
        n=node('ShaderNodeMix',name,x,y);n.data_type='RGBA';n.blend_type=op
        n.clamp_result=False;n.clamp_factor=False
        n.inputs[0].default_value=factor
        bind(n.inputs[6],a);bind(n.inputs[7],b)
        return n.outputs[2]
    rl=node('CompositorNodeRLayers','Render linear',-1300,260);rl.scene=scene
    src=rl.outputs['Noisy Image'];heat=rl.outputs['Emission']
    # O piso de fotografia usa uma transição emissiva. Isolar apenas o passe do atleta
    # através do limiar radiométrico, mantendo o céu do estúdio sob a exposição de base.
    se=node('CompositorNodeSeparateColor','Energia da fonte',-1030,-155)
    link(heat,se.inputs[0])
    isolate=func('GREATER_THAN',-811,-201,se.outputs['Red'],.34,'Acima do fundo')
    heated=mix('MULTIPLY',-570,-121,heat,isolate,'Fonte térmica')
    reflected=mix('SUBTRACT',-303,518,src,heated,'Luz refletida')
    # As duas parcelas anteriores usam exatamente o mesmo filtro de amostragem.
    # O denoiser só entra após subtrair o passe emissivo.
    dn=node('CompositorNodeDenoise','Filtrar só a luz refletida',-78,827)
    link(reflected,dn.inputs['Image'])
    link(rl.outputs['Denoising Albedo'],dn.inputs['Albedo'])
    link(rl.outputs['Denoising Normal'],dn.inputs['Normal'])
    dn.inputs['HDR'].default_value=True
    dn.inputs['Prefilter'].default_value='Accurate'
    reflected=dn.outputs['Image']
    sep=node('CompositorNodeSeparateColor','Canais RGB',-82,459);link(reflected,sep.inputs[0])
    rg=func('MAXIMUM',142,480,sep.outputs['Red'],sep.outputs['Green'],'Pico RG')
    peak=func('MAXIMUM',339,488,rg,sep.outputs['Blue'],'Pico RGB')
    denom=func('ADD',552,489,peak,1.,'Ombro da curva')
    gain=func('DIVIDE',749,486,1.084,denom,'Exposição da pele')
    image=mix('MULTIPLY',962,661,reflected,gain,'Preservar matiz')
    # A fonte tem energia maior que 1. Exposição separada preserva a cor nas faixas de âmbar.
    emb=mix('MULTIPLY',518,43,heated,(.157,.151,.152,1.),'Exposição da brasa')
    g=node('CompositorNodeGlare','Lombra • Fog Glow',-251,-230)
    for k,v in {'Type':'Fog Glow','Quality':'High','Threshold':.70,'Smoothness':.10,'Size':.29,'Strength':.72,'Saturation':1.}.items():g.inputs[k].default_value=v
    link(heated,g.inputs['Image'])
    washed=node('CompositorNodeBlur','Dispersão local',50,-376)
    washed.inputs['Size'].default_value=(36.,36.)
    washed.inputs['Type'].default_value='Gaussian'
    link(g.outputs['Glare'],washed.inputs['Image'])
    light=node('CompositorNodeSeparateColor','Energia do halo',303,-380)
    link(washed.outputs[0],light.inputs['Image'])
    amber=mix('MULTIPLY',514,-290,light.outputs['Red'],(.161,.058,.0025,1.),'Âmbar difuso')
    line=mix('MULTIPLY',510,-555,g.outputs['Glare'],(.027,.017,.004,1.),'Núcleo difratado')
    fog=mix('ADD',780,-317,amber,line,'Halo')
    fire=mix('ADD',991,-75,emb,fog,'Brasa + halo')
    result=mix('ADD',1225,270,image,fire,'Composição de exibição')
    end=node('NodeGroupOutput','Saída para sRGB',1475,250)
    link(result,end.inputs[0])
    return g
def scale_fog(s,pixels):
    s.compositing_node_group.nodes['Dispersão local'].inputs['Size'].default_value=(float(pixels),float(pixels))
def rim(scene,rig=None,level=0.):
    # Luz lateral de estúdio. Ao reimportar, usar o mesmo estado do material embutido.
    for side,x,power in [('L',1.35,73.),('R',-1.42,90.)]:
        name='Recorte quente.'+side
        ob=scene.objects.get(name)
        if not ob:
            lamp=bpy.data.lights.new(name,'AREA');lamp.shape='DISK';lamp.size=1.07
            lamp.color=(1.,.372,.037)
            ob=bpy.data.objects.new(name,lamp);scene.collection.objects.link(ob)
            ob.location=(x,1.11,1.68);look(ob,(0,-.12,1.06))
        lamp=ob.data
        lamp.energy=power if level>=.5 else 0.
        if rig:
            dr=lamp.driver_add('energy').driver
            v=dr.variables.new();v.name='hot';v.type='SINGLE_PROP';v.targets[0].id=rig
            v.targets[0].data_path='["Lombra_Hot"]'
            dr.expression=f'{power} if hot >= 0.5 else 0.0'

