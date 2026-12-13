"""Pranchas do portão B. Todos os pares saem da cena reaberta em outra instância."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_shader import *
def read_array(path,scale=None):
    im=bpy.data.images.load(str(path),check_existing=False)
    im.colorspace_settings.name='sRGB'
    if scale:im.scale(*scale)
    a=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(a)
    a=a.reshape(im.size[1],im.size[0],4).copy()
    bpy.data.images.remove(im)
    if Path(path).suffix.lower()=='.png':
        # O Blender lê o buffer de oito bits em sRGB. Decodificar uma única vez.
        a[:,:,:3]=np.where(a[:,:,:3]<=.04045,a[:,:,:3]/12.92,((a[:,:,:3]+.055)/1.055)**2.4)
    return a
def tonemap(s,array):
    # O antes já está em sRGB. Converter o novo quadro com a transformação do seu próprio render.
    h,w=array.shape[:2]
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/'display.tif'
        img=bpy.data.images.new('Display',width=w,height=h,alpha=True,float_buffer=True)
        img.pixels.foreach_set(np.ascontiguousarray(array).ravel())
        fmt=s.render.image_settings;fmt.file_format='TIFF';fmt.color_depth='16'
        img.save_render(str(p),scene=s)
        bpy.data.images.remove(img)
        fmt.file_format='PNG';fmt.color_depth='8'
        return read_array(p)
def standard(s):
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0.;s.view_settings.gamma=1.
def colormetrics(a):
    return dict(peak=float(np.max(a[:,:,:3])),over_1=int((a[:,:,:3].max(axis=-1)>1).sum()),
       over_4=int((a[:,:,:3].max(axis=-1)>4).sum()),percentile_99_99=float(np.quantile(a[:,:,:3],.9999)))
def preview(it,task):
    out=evidence(it)
    src=out/'Versions'/'B_lookdev.blend'
    s,r=restore(src)
    gpu(s,48);play(s,r,'Idle_Combat',1)
    meta=snapshot(s,r)
    assert meta['levels']['0.49']==0. and meta['levels']['0.5']>=5.,meta['levels']
    meta.update(source=sha(src),clip='Idle_Combat',frame=s.frame_current)
    if task in ('B1','B2'):
        if task=='B1':
            hero(s);path=out/'B1_hero_34_cold_vs_hot.png'
        else:
            stage(s,True);game(s,(960,1180));scale_fog(s,6.2);s.cycles.samples=32
            path=out/'B2_moba56_cold_vs_hot.png'
        meta['camera']=projection(s,model(s))
        meta['captures']=[]
        frames=[]
        for v in (.49,.5):
            strength=set_heat(s,r,v)
            q=capture(s)
            frames.append(q)
            meta['captures'].append(dict(factor=v,strength=strength,linear=colormetrics(q)))
        panel(s,path,[frames])
        if task=='B1':
            # Teste controlado, com a mesma semente e o mesmo quadro.
            g=s.compositing_node_group.nodes['Lombra • Fog Glow']
            link=next(iter(g.outputs['Glare'].links));input_node=link.to_socket
            con=[z.to_socket for z in g.outputs['Glare'].links]
            for z in list(g.outputs['Glare'].links):s.compositing_node_group.links.remove(z)
            for z in con:z.default_value=(0.,0.,0.,1.)
            direct=capture(s)
            delta=frames[1][:,:,:3]-direct[:,:,:3]
            for z in con:s.compositing_node_group.links.new(g.outputs['Glare'],z)
            ctrl=s.render.use_compositing
            s.render.use_compositing=False
            raw=capture(s)
            s.render.use_compositing=ctrl
            meta['render_before_display_curve']=colormetrics(raw)
            meta['control_no_glow']=colormetrics(direct)
            meta['fog_glow']=dict(active_px=int((np.max(delta,axis=2)>.015).sum()),peak_added=float(np.max(delta)),
                  outside_hdr_px=int(((np.max(direct[:,:,:3],axis=2)<1)&(np.max(delta,axis=2)>.015)).sum()))
            with open(out/'B1_linear.npz','xb') as f:np.savez_compressed(f,cold=frames[0].astype('f2'),hot=frames[1].astype('f2'),hot_direct=direct.astype('f2'),raw=raw.astype('f2'))
        else:
            with open(out/'B2_linear.npz','xb') as f:np.savez_compressed(f,cold=frames[0].astype('f2'),hot=frames[1].astype('f2'))
    elif task=='B3':
        before=evidence('iter_04')/'11c_idle_lombra.png'
        image=read_array(before)
        meta['before']=dict(file=str(before),sha256=sha(before))
        camera(s,'Retrato',HERO,yaw=14,pitch=12,ortho=2.0,dim=(760,1040))
        meta['camera']=projection(s,model(s))
        set_heat(s,r,1.)
        scale_fog(s,30.)
        after=capture(s)
        path=out/'B3_before_vs_after.png'
        standard(s);s.render.dither_intensity=0.
        panel(s,path,[[image[:,760:,:],after]])
    else:raise ValueError(task)
    meta['image_sha256']=sha(path)
    write(out/(task+'_prova.json'),meta)
    print(task,meta.get('fog_glow'),meta['camera'],meta.get('captures'))
def sheet(it,src):
    out=evidence(it);origin=evidence(src)
    s=fresh()
    gpu(s,4);standard(s)
    s.cycles.use_denoising=False;s.render.filter_size=1.
    s.world=bpy.data.worlds.new('Estúdio técnico');s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.014,.01,.016,1.)
    data={}
    for tag,(x,z) in zip(['Albedo','Normal','Roughness','EmissiveMask'],[(-.505,.505),(.505,.505),(-.505,-.505),(.505,-.505)]):
        p=degree_path(origin,tag)
        im=bpy.data.images.load(str(p),check_existing=False)
        im.colorspace_settings.name='sRGB'
        data[tag]=dict(sha256=sha(p),size=list(im.size))
        mat=bpy.data.materials.new(tag);mat.use_nodes=True
        nt=mat.node_tree;nt.nodes.clear()
        tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im;tex.extension='EXTEND'
        e=nt.nodes.new('ShaderNodeEmission');output=nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(tex.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],output.inputs[0])
        bpy.ops.mesh.primitive_plane_add(size=1,location=(x,0,z),rotation=(math.pi/2,0,0))
        bpy.context.object.data.materials.append(mat)
    camera(s,'Prancha',(0,0,0),yaw=0,pitch=0,ortho=2.028,dim=(1680,1680))
    png=out/'B4_maps_sheet.png'
    render(s,png)
    write(out/'B4_prova.json',dict(files=data,render=s.render.engine,png=sha(png)))
if __name__=='__main__':
    it,task=sys.argv[-2:]
    if task=='B4':sheet(it,loadmeta(evidence(it)/'B_shader.json')['art'])
    else:preview(it,task)

