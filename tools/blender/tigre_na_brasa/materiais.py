from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from estudio import *
from forma import build
HOT=5.2
GOLD=(1.,.315,.016,1.)
MAT_KEYS={'Tigre_Lombra':(.84,0.),'Tigre_Tecido':(.86,0.),'Tigre_Ouro':(.40,.46),'Tigre_Pele':(.82,0.)}

def shader(key,alb,mask):
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    tree=mat.node_tree
    p=tree.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=MAT_KEYS[key][0]
    p.inputs['Metallic'].default_value=MAT_KEYS[key][1]
    tex=tree.nodes.new('ShaderNodeTexImage');tex.image=alb
    tex.location=(-680,310)
    tree.links.new(tex.outputs[0],p.inputs['Base Color'])
    if key=='Tigre_Lombra':
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=mask;tex.location=(-950,-45)
        mix=tree.nodes.new('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=GOLD
        mix.location=(-440,-160);mix.label='Âmbar • máscara'
        tree.links.new(tex.outputs['Color'],mix.inputs[1])
        tree.links.new(mix.outputs[0],p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value=0
        mat['Lombra_threshold']=.5
        mat['hot_strength']=HOT
        mat['hot_RGB']=list(GOLD[:3])
    return mat

def heat(value):
    mat=bpy.data.materials['Tigre_Lombra']
    p=mat.node_tree.nodes['Principled BSDF']
    p.inputs['Emission Strength'].default_value=HOT if value>=.5 else 0
    return p.inputs['Emission Strength'].default_value

def apply_uv(scene,folder):
    info=json.loads((folder/'ilhas.json').read_text(encoding='utf8'))
    alb,mask=[bpy.data.images.load(str(folder/f'T_Tigre_{n}.png')) for n in ('Albedo','EmissiveMask')]
    mask.colorspace_settings.name='Non-Color'
    mats={k:shader(k,alb,mask) for k in MAT_KEYS}
    specs=build()
    N=info['size']
    white=np.empty(N*N*4,dtype=np.float32)
    mask.pixels.foreach_get(white)
    pixels=white.reshape(N,N,4)[::-1,:,:3]
    cover=np.zeros((N,N),np.uint16)
    wh={}
    areas=[]
    for obj in model(scene):
        mesh=obj.data
        o=specs[obj['part_index']]
        assert o['name']==obj['part']
        d=info['maps'][o['name']]
        layer=mesh.uv_layers.new(name='UV_Tigre')
        mesh.materials.clear()
        slots=[]
        m,h=o['dims']
        for poly in mesh.polygons:
            i=poly.index
            vs=o['faces'][i]
            assert sorted(vs)==sorted(poly.vertices)
            tag=o['mats'][i]
            if obj['region'].startswith(('Perna','Braco','Cigarro')):key='Tigre_Lombra'
            elif tag in ('ouro','prata','ziper'):key='Tigre_Ouro'
            elif tag in ('derme','luz','sombra','labio','dente','pupila','iris'):key='Tigre_Pele'
            else:key='Tigre_Tecido'
            if key not in slots:slots.append(key);mesh.materials.append(mats[key])
            poly.material_index=slots.index(key)
            if i<m*h:
                x,y,w,l=d['0']
                coords=[((x+d['u'][a])/N,1-(y+d['v'][b])/N) for a,b in o['uv'][i]]
            else:
                x,y,w,l=d[str(i-m*h+1)]
                coords=[((x+w*(.5+.485*math.sin(math.tau*j/len(vs))))/N,1-(y+l*(.5+.485*math.cos(math.tau*j/len(vs))))/N) for j in range(len(vs))]
            for j in poly.loop_indices:
                layer.data[j].uv=coords[vs.index(mesh.loops[j].vertex_index)]
        mesh.update();mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            a,b,c=[layer.data[j].uv for j in tri.loops]
            areas.append(abs((b-a).cross(c-a))*.5)
        for k in ('0','1','2'):
            if k not in d:continue
            x,y,w,l=d[k];pad=info['padding']
            rect=np.s_[y-pad:y+l+pad,x-pad:x+w+pad]
            cover[rect]+=1
            bw=(pixels[rect][...,0]>.5)
            if bw.any():
                wh[obj['part']+'_'+k]=int(bw.sum())
    audit=dict(size=list(mask.size),white_per_island_including_padding=wh,mask_values=np.unique(pixels).tolist(),
        rgb_unequal=int(np.sum(np.ptp(pixels,axis=-1)>0)),outside_islands=int(np.sum(pixels[cover==0]>.5)),
        overlap_padded_rectangles=int(np.sum(cover>1)),min_triangle_uv_area=min(areas),uv_triangle_count=len(areas),
        uv_fraction=sum(areas),albedo=sha(alb.filepath),mask=sha(mask.filepath),
        roughness={k:m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value for k,m in mats.items()})
    return audit,alb,mask

def moba(scene,objects,fit=.137,dim=(2304,1296),target=(0,0,.865)):
    name='Cam_MOBA_56'
    cam=camera(scene,name,at=target,yaw=8,pitch=56,dist=36,ortho=None,dim=dim)
    for i in range(2):
        k=projection(scene,objects)['coverage']/fit
        cam.location=Vector(target)+(cam.location-Vector(target))*k
        bpy.context.view_layer.update()
    return cam

def sheet(scene,images,out):
    for obj in scene.objects:obj.hide_render=True
    for i,im in enumerate(images):
        bpy.ops.mesh.primitive_plane_add(size=2,location=(2*i-1,0,0))
        ob=bpy.context.object
        mat=bpy.data.materials.new('Amostra')
        mat.use_nodes=True
        tr=mat.node_tree;em=tr.nodes.new('ShaderNodeEmission');tex=tr.nodes.new('ShaderNodeTexImage')
        tex.image=im
        tr.links.new(tex.outputs[0],em.inputs[0]);tr.links.new(em.outputs[0],tr.nodes['Material Output'].inputs[0])
        ob.data.materials.append(mat)
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None';scene.view_settings.exposure=0
    scene.cycles.samples=2;scene.cycles.use_denoising=False
    cam=camera(scene,'Sheet',(0,0,0),pitch=90,ortho=2,dim=(2048,1024))
    cam.rotation_euler=(0,0,0)
    render(scene,out/'07_textures_sheet.png')

def gate2(it,source):
    out=BASE/'evidence'/it
    scene=fresh(BASE/'evidence'/source/'Versions'/f'geometria_{source}.blend')
    audit,alb,mask=apply_uv(scene,out)
    objects=model(scene)
    studio(scene)
    moba(scene,objects)
    audit['projection']=projection(scene,objects)
    for n,val in [('05_moba56_cold',.49),('06_moba56_hot',.5)]:
        audit[n]=heat(val)
        render(scene,out/(n+'.png'))
    camera(scene,'Detalhe',yaw=19,pitch=7,dist=6.8,ortho=None,dim=(850,1080))
    render(scene,out/'06b_hot_detalhe.png')
    heat(0)
    render(scene,out/'05b_cold_detalhe.png')
    sheet(scene,[alb,mask],out)
    write(out/'uv.json',audit)
if __name__=='__main__':gate2(*sys.argv[-2:])

