"""Prova independente. Todos os materiais e objetos do atleta são criados pelo importador glTF."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_shader import *
from look_export import normals,rigid_report
from look_B import colormetrics
from reimportar import activate,compare
import binario

def reference():
    path=BASE/'tigre_na_brasa.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=bpy.context.scene
    r=next(o for o in s.objects if o.type=='ARMATURE')
    obs=model(s);socks=[o for o in s.objects if o.name.startswith('Socket_')]
    data=dict(sha256=sha(path),shader=snapshot(s,r),layers=sorted({uv.name for o in obs for uv in o.data.uv_layers}),
        bones=sorted(r.data.bones.keys()),textures={},fps=s.render.fps,nla={},poses={},sockets={},locations={},
        units=s.unit_settings.system,unit_scale=s.unit_settings.scale_length)
    for im in bpy.data.images:
        if im.name in data['shader']['textures']:
            p=Path(bpy.path.abspath(im.filepath)).resolve()
            data['textures'][im.name]=dict(embedded=hashlib.sha256(im.packed_file.data).hexdigest(),
                    file=sha(p),path=p.relative_to(BASE.parents[2]).as_posix())
    for tr in r.animation_data.nla_tracks:
        n=tr.name
        lo=int(tr.strips[0].frame_start);hi=int(tr.strips[0].frame_end)
        data['nla'][n]=[lo,hi]
        for f in range(lo,hi+1):
            play(s,r,n,f)
            data['poses'][n,f-lo]=points(obs)
            data['sockets'][n,f-lo]={o.name:list(o.matrix_world.translation) for o in socks}
            data['locations'][n,f-lo]={b.name:list(r.matrix_world@b.head) for b in r.pose.bones}
    r.data.pose_position='REST';bpy.context.view_layer.update()
    data['rest']=points(obs)
    data['bbox']=bbox(obs)
    return data

def clean(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.fps=24;s.render.fps_base=1.
    empty={a:len(getattr(bpy.data,a)) for a in ['objects','armatures','actions','materials','images','meshes','lights','cameras']}
    assert not any(empty.values())
    settings=dict(disable_bone_shape=True,import_pack_images=True,merge_vertices=False,import_shading='NORMALS')
    bpy.ops.import_scene.gltf(filepath=str(glb),**settings)
    r=next(o for o in s.objects if o.type=='ARMATURE')
    obs=sorted((o for o in s.objects if o.type=='MESH'),key=lambda o:o.name)
    socks=sorted((o for o in s.objects if o.name.startswith('Socket_')),key=lambda o:o.name)
    return s,r,obs,socks,empty,settings

def connections(m):
    def trace(socket):
        l=socket.links[0];n=l.from_node
        res=dict(type=n.type,output=l.from_socket.name)
        if n.type=='TEX_IMAGE':
            res.update(image=n.image.name,space=n.image.colorspace_settings.name)
        if n.type=='NORMAL_MAP':
            res.update(strength=n.inputs['Strength'].default_value,space=n.space)
        nested=[trace(i) for i in n.inputs if i.is_linked]
        if nested:res['upstream']=nested
        return res
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    graph={i.name:trace(i) for i in p.inputs if i.is_linked}
    graph['emission_strength_as_imported']=p.inputs['Emission Strength'].default_value
    return graph

def heat(s,level):
    m=bpy.data.materials['Tigre_Lombra']
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    # Sem recriar nós do atleta, ativar a textura embutida pelo escalar lido de extras.
    value=m['HotStrength'] if level>=m['LombraThreshold'] else m['ColdStrength']
    p.inputs['Emission Strength'].default_value=value
    rim(s,level=level)
    bpy.context.view_layer.update()
    return p.inputs['Emission Strength'].default_value

def audit_animation(s,r,obs,socks,source):
    results={};frames={}
    # A referência v0 permite detectar mudança no próprio rig antes da exportação.
    original=loadmeta(evidence('iter_04')/'rig.json')['frames']
    for ac in sorted(bpy.data.actions,key=lambda item:item.name):
        name=ac.name;lo,hi=map(round,ac.frame_range)
        frames[name]={}
        records=frames[name];snap={}
        for f in range(lo,hi+1):
            activate(s,r,name,f)
            pts=points(obs)
            k=(name,f-lo)
            exp=source['poses'][k]
            if f in [lo,hi,5,6,12,13,14]:snap[f]=pts
            coords={o.name:list(o.matrix_world.translation) for o in socks}
            p=r.matrix_world@r.pose.bones['Root'].head
            d=max((V(loc)-V(source['sockets'][k][key])).length for key,loc in coords.items())
            d0=max((V(loc)-V(original[name][str(f-lo+1)]['sockets'][key])).length for key,loc in coords.items())
            bone_err=max(((r.matrix_world@b.head)-V(source['locations'][k][b.name])).length for b in r.pose.bones)
            records[f]=dict(root=list(p),root_norm_m=p.length,sockets=coords,
               max_socket_error_m=d,max_socket_error_vs_v0_m=d0,max_joint_head_error_m=bone_err,
               import_to_source_vertex_m=compare(exp,pts),source_to_import_vertex_m=compare(pts,exp),
               min_z=float(pts[:,2].min()),max_z=float(pts[:,2].max()),nonfinite=int((~np.isfinite(pts)).sum()))
        def peak(field):return max(rec[field] for rec in records.values())
        delta=lambda f,g:float(np.linalg.norm(snap[f]-snap[g],axis=1).max())
        result=dict(interval=[lo,hi],frames=len(records),nla_source=source['nla'][name],max_root_m=peak('root_norm_m'),
                max_socket_error_m=peak('max_socket_error_m'),max_socket_error_vs_v0_m=peak('max_socket_error_vs_v0_m'),
                max_joint_head_error_m=peak('max_joint_head_error_m'),
                max_bidirectional_nearest_vertex_error_m=max(peak('import_to_source_vertex_m'),peak('source_to_import_vertex_m')),
                first_last_vertex_delta_m=delta(hi,lo),nonfinite=sum(rec['nonfinite'] for rec in records.values()))
        if name=='AA1_JabCross':
            result.update(jab_hold_m=delta(5,6),cross_hold_m=max(delta(12,g) for g in (13,14)))
        results[name]=result
    socks_dump={}
    for o in socks:
        triplet=[V(frames['AA1_JabCross'][i]['sockets'][o.name]) for i in [0,5,12]]
        a,j,c=triplet
        socks_dump[o.name]=dict(parent_bone=o.parent_bone,parent_type=o.parent_type,object_type=o.type,
            start_frame_0=list(a),jab_frame_5=list(j),cross_frame_12=list(c),
            start_to_jab_m=(j-a).length,start_to_cross_m=(c-a).length)
    return results,frames,socks_dump

def game_camera(s,size=(912,1180)):
    c=camera(s,'Cam_MOBA_56',at=(0,0,.865),yaw=8,pitch=56,dist=36.25,ortho=None,dim=size)
    return c
def lighting(s):
    studio(s);style(s)
    gpu(s,96);s.cycles.adaptive_threshold=.009
    rim(s)
def proof(s,r,obs,out):
    lighting(s);activate(s,r,'Idle_Combat',0)
    rows=[];views={}
    for view in ('hero','moba'):
        if view=='hero':
            hero(s);scale_fog(s,36.)
        else:
            stage(s,True);game_camera(s);scale_fog(s,6.2);s.cycles.samples=80
        views[view]=dict(camera=projection(s,obs),action=r.animation_data.action.name,frame=s.frame_current,
            resolution=[s.render.resolution_x,s.render.resolution_y],samples=s.cycles.samples)
        cells=[]
        for level,state in [(.49,'cold'),(.5,'hot')]:
            strength=heat(s,level)
            a=capture(s)
            cells.append(a)
            views[view][state]=dict(lombra=level,strength=strength,linear=colormetrics(a),
                nonfinite=int((~np.isfinite(a)).sum()),min_rgb=float(a[:,:,:3].min()))
        rows.append(cells)
    path=out/'C1_reimport_proof_34_and_56.png'
    panel(s,path,rows)
    return dict(file=path.name,sha256=sha(path),views=views,engine=s.render.engine,
         setup='Studio, cameras and Fog Glow recreated. Only Emission Strength changed on imported character materials. Cold at left, hot at right.')


def reimport(it):
    out=evidence(it)
    source=reference()
    glb=ASSET/'tigre_na_brasa.glb'
    raw=binario.inspect(glb)
    pack=loadmeta(out/'C_glb.json')
    assert all(v==pack[k] for k,v in raw.items()) and sha(glb)==pack['sha256']
    s,r,obs,socks,empty,settings=clean(glb)
    r.data.pose_position='REST';bpy.context.view_layer.update()
    ce=census(obs)
    mats=sorted({m.name for o in obs for m in o.data.materials})
    actual=points(obs)
    man=dict(blender=list(bpy.app.version),glb=glb.name,sha256=sha(glb),bytes=glb.stat().st_size,
        empty_scene_before_import=empty,import_settings=settings,reference_pose='REST',units='m',
        bbox=ce['bbox'],bbox_y_up_glb=pack['bbox_y_up_rest'],triangles=ce['totals']['triangles'],
        vertices=ce['totals']['vertices'],meshes=ce['meshes'],normals=normals(obs),
        transforms=rigid_report(obs+[r]),weights=check_weights(obs),bones=len(r.data.bones),
        bone_names=sorted(r.data.bones.keys()),rig=r.name,materials=mats,fps=s.render.fps,
        material_graph={n:connections(bpy.data.materials[n]) for n in mats},
        images={im.name:dict(size=list(im.size),space=im.colorspace_settings.name,
           sha256=hashlib.sha256(im.packed_file.data).hexdigest(),embedded=True) for im in bpy.data.images if im.packed_file},
        textures_on_disk=source['textures'],external_glb_uris=pack['external_uris'],
        embedded_channels=pack['channels'],thermal_pixel_errors=pack['thermal_pixel_errors'],
        emission=next(m for m in raw['materials'] if m['name']=='Tigre_Lombra'),
        blend=dict(sha256=source['sha256'],bbox=source['bbox'],fps=source['fps'],uv=source['layers'],
           nla=source['nla'],scale=source['unit_scale'],units=source['units'],driver=source['shader']['levels']),
        rest_vertex_error_m=max(compare(source['rest'],actual),compare(actual,source['rest'])),
        normal_tangent_glb=pack['normal_tangent'],khronos=loadmeta(out/'C_khronos.json')['issues'])
    assert {k:v['sha256'] for k,v in man['images'].items()}==raw['images']
    r.data.pose_position='POSE'
    man['actions'],frames,man['sockets']=audit_animation(s,r,obs,socks,source)
    activate(s,r,'Idle_Combat',0)
    man['idle_bbox']=bbox(obs)
    write(out/'C_frames.json',frames)
    print('MOTION',man['actions'],'bbox',man['bbox'],flush=True)
    man['proof']=proof(s,r,obs,out)
    write(out/'reimport_manifest_lookdev.json',man)

if __name__=='__main__':reimport(sys.argv[-1])

