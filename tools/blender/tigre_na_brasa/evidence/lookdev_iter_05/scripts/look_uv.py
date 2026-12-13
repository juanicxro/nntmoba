"""Novo atlas 2048. Duas ilhas frontais calibradas em repouso e em guarda."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_common import *
def items(s):
    custom=json.loads(s['look_custom']);original={o['name']:o for o in build()}
    info={}
    for o in model(s):
        name=o['part'];r=original.get(name)
        if name in custom:
            a=custom[name]
        else:
            a=dict(n=r['n'],rows=r['dims'][1],cols=r['dims'][0],closed=r['closed'],caps=r['caps'],colors=r['mats'])
        a['region']=o['region']
        a['points']=(np.array([v.co for v in o.data.vertices])/s['reference_scale']).reshape(-1,a['n'],3)
        a['points'][:,:,2]=866.-a['points'][:,:,2]
        info[name]=a
    return info
def dimensions(o,name,scale):
    p=o['points'];m=o['cols'];h=o['rows']
    if len(p)==h:p=np.vstack([p,p[:1]])
    ring=np.concatenate([p,p[:,:1]],axis=1) if o['closed'] else p
    u=np.linalg.norm(np.diff(ring,axis=1),axis=2).mean(0)
    v=np.linalg.norm(np.diff(p,axis=0),axis=2).mean(1)
    if o['closed']:u[:]=u.mean()
    boost=1.
    for prefix,mul in [('Rosto',1.55),('Olho',1.9),('Iris',1.65),('Dedo',1.38),('Cavanhaque',1.34),('Nariz',1.52),
      ('Orelha',1.11),('Sobrancelha',1.58),('Sorriso',1.72),('Cigarro',2.95),('Trilho',1.68),('Caixa',1.58),
      ('Tranca',1.03),('Dread',1.01),('Deltoide',1.15),('Laco',.93),('Bandagens',.82),('Calçao',.87),('Meia',.8),
      ('Vies',.88),('Solado',.92),('Polegar',1.24),('Couro',.85),('Fita',1.0),('Argola',1.34)]:
        if name.startswith(prefix):boost=mul;break
    x,y=(np.r_[0,np.cumsum(np.maximum(3,np.round(a*scale*boost)).astype(int))] for a in [u,v])
    return x,y
def tiles(info,scale,pad=5):
    q=[];cells={}
    for name,item in info.items():
        x,y=dimensions(item,name,scale)
        cells[name]=dict(u=x.tolist(),v=y.tolist())
        q.append((int(x[-1]),int(y[-1]),name,'0'))
        if item['caps']:
            for j,part in [(0,'1'),(-1,'2')]:
                a=item['points'][j]
                size=int(np.clip(np.linalg.norm(a-a.mean(0),axis=1).mean()*scale*1.45,9,77))
                q.append((size,size,name,part))
    for name,rect in [('Calçao.R',(208,462,160,210)),('Calçao.L',(321,462,220,178))]:
        x,y,w,h=rect
        cells[name]['projection']=list(rect)
        q.append((2*w,2*h,name,'front'))
    skyline=np.zeros(N,dtype=int)
    for w,h,name,ix in sorted(q,key=lambda a:(-a[1],-a[0],a[2])):
        width=w+pad*2;height=h+pad*2
        if width>N:return
        a=np.lib.stride_tricks.sliding_window_view(skyline,width).max(1)
        x=int(np.argmin(a));y=int(a[x])
        if y+height>N:return
        skyline[x:x+width]=y+height
        cells[name][ix]=[x+pad,y+pad,w,h]
    return cells
def art_face(o,name,f):
    j,i=divmod(f,o['cols'])
    return name.startswith('Calçao') and j<6 and (i in (18,19,0,1,2) or i==3 and name.endswith('.L'))
def uv_layer(scene,ob,o,cell):
    name=ob['part'];mesh=ob.data
    layer=mesh.uv_layers.active
    if layer is None:layer=mesh.uv_layers.new(name='UV_Tigre')
    m=o['cols'];h=o['rows'];n=o['n'];nr=len(o['points'])
    xy=coords(scene,ob) if name.startswith('Calçao') else None
    if 'uv_dual' in ob:
        dual=json.loads(ob['uv_dual'])
        xy=np.array(dual['chart'])
        cell['emblem']=dual['emblem']
    proj={}
    for poly in mesh.polygons:
        f=poly.index;j,i=divmod(f,m)
        if f<m*h:
            vs=[n*j+i,n*j+(i+1)%n,n*((j+1)%nr)+(i+1)%n,n*((j+1)%nr)+i]
            if art_face(o,name,f):
                x,y,w,l=cell['front']
                a,b,W,H=cell['projection']
                st=(xy[vs]-[a,b])*[w/W,l/H]+[x,y]
                assert min(st[:,0])>=x and min(st[:,1])>=y and max(st[:,0])<=x+w and max(st[:,1])<=y+l
                proj[f]=xy[vs].tolist()
            else:
                x,y,w,l=cell['0']
                st=[[x+cell['u'][k],y+cell['v'][z]] for k,z in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]
        else:
            r=f-m*h
            vs=list(range((nr-1)*r*n,((nr-1)*r+1)*n))
            x,y,w,l=cell[str(r+1)]
            st=[(x+w*(.5+.48*math.sin(math.tau*j/n)),y+l*(.5+.48*math.cos(math.tau*j/n))) for j in range(n)]
        if sorted(vs)!=sorted(poly.vertices):raise ValueError((name,f,vs,list(poly.vertices)))
        for loop in poly.loop_indices:
            u,v=st[vs.index(mesh.loops[loop].vertex_index)]
            layer.data[loop].uv=(u/N,1-v/N)
    mesh.update();mesh.calc_loop_triangles()
    areas=[];ratios=[];dets=[]
    for t in mesh.loop_triangles:
        ab=np.array([layer.data[i].uv for i in t.loops])*[N,-N]
        uv=ab[1:]-ab[0]
        areas.append(float(abs(np.linalg.det(uv))*.5))
        if t.polygon_index in proj:
            vs=xy[list(t.vertices)]
            J=np.linalg.solve(vs[1:]-vs[0],uv)
            ratios+=np.linalg.svd(J,compute_uv=False).tolist()
            dets.append(float(np.linalg.det(uv)))
    assert min(areas)>1e-6,(name,min(areas))
    if proj:
        assert min(dets)*max(dets)>0
        cell['uv_faces']=proj
        cell['density_range']=[min(ratios),max(ratios)]
        cell['distortion_max_pct']=(max(ratios)/min(ratios)-1)*100
    return areas
def prepare(it):
    src=source(it);out=evidence(it)
    s,r=restore(src)
    for ob in model(s):
        if ob['part'].startswith('Solado'):
            for v in ob.data.vertices:
                if abs(v.co.z)<1e-6:v.co.z=0.
            ob.data.update()
    hero(s)
    info=items(s)
    if it=='lookdev_iter_05':
        old=loadmeta(evidence('lookdev_iter_02')/'A_atlas.json')
        cells=old['maps'];scale=old['scale']*100
    else:
        for scale in np.arange(145,80,-1):
            cells=tiles(info,float(scale*.01))
            if cells:break
    areas=[]
    for ob in model(s):
        name=ob['part'];spec=info[name]
        areas+=uv_layer(s,ob,spec,cells[name])
        spec['points']=spec['points'].tolist()
    props={k:{j:v for j,v in a.items() if j in ['distortion_max_pct','density_range']} for k,a in cells.items() if 'front' in a}
    a=dict(blender=bpy.app.version,source=sha(src),mesh_delta=json.loads(s['look_moved']),weights=check_weights(model(s)),uv=dict(min_triangle_area_px2=min(areas),
        triangles=len(areas),face_coverage=sum(areas)/N/N,layout=props),hero_projection=projection(s,model(s)))
    r.data.pose_position='REST';bpy.context.view_layer.update()
    a['geometry']=census(model(s));a['soles']=footpos(model(s))
    a['units']=[s.unit_settings.system,s.unit_settings.scale_length]
    a['sockets']={o.name:o.parent_bone for o in s.objects if o.name.startswith('Socket_')}
    a['bones']=len(r.data.bones)
    a['clips']={t.name:[t.strips[0].frame_start,t.strips[0].frame_end] for t in r.animation_data.nla_tracks}
    print(a['geometry']['totals'],a['geometry']['bbox'],a['uv'])
    r.data.pose_position='POSE';play(s,r,'Idle_Combat',1)
    write(out/'A_atlas.json',dict(resolution=N,scale=float(scale*.01),maps=cells,parts=info))
    version=out/'Versions'/'A_escultura_uv.blend'
    if version.exists():raise FileExistsError(version)
    bpy.data.libraries.write(str(version),{s},fake_user=True,compress=True)
    a['uv_blend_sha256']=sha(version)
    write(out/'A_medidas.json',a)
if __name__=='__main__':prepare(sys.argv[-1])

