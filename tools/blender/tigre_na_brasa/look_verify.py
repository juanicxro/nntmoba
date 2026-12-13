"""Confere os arquivos reais e seus vínculos. As avaliações visuais estão nas atas dos portões."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
from look_pack import BASE,ASSET,TAGS,read,audit,digest,np,Image,binario
from look_compare import compare
from look_binary_motion import run as sample
ROOT=BASE.parents[2]
EV=BASE/'evidence'
A=HIGH=C=EV/'lookdev_iter_05'
INDEX=BASE/'SHA256_LOOKDEV'
def sha_table(p):
    return {ROOT/name:sha for sha,name in (l.split('  ',1) for l in p.read_text(encoding='utf8').splitlines() if l.strip())}
def v0():
    assert digest(BASE/'SHA256SUMS')==digest(BASE/'backup_v0/SHA256SUMS')
    legacy=sha_table(BASE/'backup_v0/SHA256SUMS')
    for path,hashed in legacy.items():
        f=path
        if f==BASE/'tigre_na_brasa.blend':f=BASE/'tigre_na_brasa_v0_backup.blend'
        elif f.parent==ASSET:f=BASE/'backup_v0'/f.name
        assert digest(f)==hashed,(path,f)
    return len(legacy)
def check_art():
    a=read(A/'A_medidas.json');geo=a['geometry']
    assert geo['totals']['triangles']==15466 and a['bones']==59
    assert 1.89999<=geo['bbox']['height']<=1.90001 and abs(geo['bbox']['min_z'])<1e-6
    assert a['weights']['max_bone_influences']<=4
    assert a['uv']['min_triangle_area_px2']>0
    measure=read(C/'C9_emblemas_glb.json')
    assert digest(C/measure['file'])==measure['sha256']
    for key,folder in [('before',EV/'lookdev_iter_04'),('after',C)]:
        t=measure[key]
        assert not any(t['empty'].values())
        assert t['glb']==digest(folder/'Versions/tigre_na_brasa.glb')
        assert t['packed_mrm']==read(folder/'C_glb.json')['images']['T_Tigre_MaskRoughnessMetallic']
        e=read(folder/'C8_emblemas.json')
        assert e['file']==digest(folder/'Versions/tigre_na_brasa.blend') and e['metallic']==digest(folder/'T_Tigre_Metallic.png')
        for leg,x in t['legs'].items():
            assert x['gold_samples']>6000 and x['unmapped']==x['multiple']==0
            assert x['gold_samples']==e['legs'][leg]['gold_samples']
            for view in measure['rows']:
                scale=x[view]['width_by_height']
                assert abs(scale-e['legs'][leg][view]['view']['width_by_height'])<1.e-5
                if key=='after':
                    assert .90<scale<.96 and x[view]['rms_residual_m']<.0035
                    assert t['views'][view]['aspect_difference']<.01
    assert measure['before']['views']['C8_rest_front']['aspect_difference']>.70
    grade=read(A/'A_projecoes.json')
    assert grade['file']==a['uv_blend_sha256'] and grade['checker']==digest(A/'A_malha_quadriculada.npz')
    assert all(z['unmapped']==z['multiple']==0 for z in grade['legs'].values())
    assert all(z['off_panel']==0 for z in read(A/'A_emblemas.json').values())
    contacts=read(A/'A_contato.json')
    assert not contacts['rest']['self_hit'] and not any(contacts['rest']['legs'].values())
    hit=contacts['frames']
    assert len(hit)==62 and all(not k['self_hit'] and not any(k['legs'].values()) for k in hit.values())
    for phase in ('clay','uv'):
        report=read(A/('A_render_'+phase+'.json'))
        assert report['blend']==digest(A/'Versions/A_escultura_uv.blend')
        for path,h in report['captures'].items():assert digest(A/path)==h
    bake=read(HIGH/'B_bake.json')
    assert bake['source']==a['uv_blend_sha256'] and bake['high_sha256']==digest(HIGH/'Versions/B_highpoly.blend')
    for mode in ('Normal','Occlusion'):
        file=HIGH/('B_bake_'+mode+'.npy')
        assert digest(file)==bake[mode]['sha256']
        v=np.load(file,mmap_mode='r')
        assert v.shape==(2048,2048,4) and np.isfinite(v).all()
    art=read(C/'B_mapas.json');shader=read(C/'B_shader.json')
    assert art['bake']==digest(HIGH/'B_bake.json') and shader['scene']==digest(C/'Versions/B_lookdev.blend')
    assert shader['levels']['0.49']==0 and 5<=shader['levels']['0.5']<=8
    assert len(art['mask_levels'])>2 and art['limits']['others']==0
    assert set(art['active'])=={'Deltoide_Biceps_Ulna.L','Deltoide_Biceps_Ulna.R','Perna.L','Perna.R','Cigarro'}
    for tag in TAGS:
        name='T_Tigre_'+tag+'.png';file=ASSET/name
        assert digest(file)==digest(C/name)==art['textures'][tag]['sha256']==shader['textures'][name]['packed']
        with Image.open(file) as im:assert im.size==(2048,2048)
        if tag=='EmissiveMask':
            mask=np.array(Image.open(file))
            assert mask.ndim==2 and np.unique(mask).tolist()==art['mask_levels']
            assert (mask==255).sum()==art['limits']['white_core']
            assert ((mask>0)&(mask<255)).sum()==art['limits']['partial']
    for i in range(1,5):
        data=read(C/f'B{i}_prova.json');img=next(C.glob(f'B{i}*.png'))
        assert digest(img)==data['image_sha256' if i!=4 else 'png']
    before=np.array(Image.open(EV/'iter_04/11c_idle_lombra.png'))[:,760:,:3]
    b3=np.array(Image.open(C/'B3_before_vs_after.png'))[:,:760,:3]
    assert np.array_equal(before,b3)
    assert read(C/'B_pixels.json')['B1']['glow']['peak_increase']>0
    assert compare(C)==read(C/'C_comparacao.json')
def check_glb():
    blend=BASE/'tigre_na_brasa.blend';glb=ASSET/'tigre_na_brasa.glb'
    m=read(C/'reimport_manifest_lookdev.json');src=read(C/'C_export.json')
    khronos=read(C/'C_khronos.json')
    assert khronos['sha256']==digest(glb)==digest(C/'Versions'/glb.name)==m['sha256']
    assert khronos['issues']['numErrors']==khronos['issues']['numWarnings']==0
    assert digest(blend)==digest(C/'Versions'/blend.name)==src['blend_sha256']==m['blend']['sha256']
    assert all(not v for v in m['empty_scene_before_import'].values())
    assert all(x['location']==[0]*3 and x['rotation']==[0]*3 and x['scale']==[1]*3
        for group in (src['transforms'],m['transforms']) for x in group.values())
    assert src['transform_delta_m']<1e-6
    assert all(x['inconsistent_manifold_edges']==0 and x['nonmanifold_over_two']==0 and x['min_triangle_area_m2']>1e-11 and
        .999<x['min_normal_length']<=x['max_normal_length']<1.001 for group in (src['normals'],m['normals']) for x in group.values())
    data=audit(glb,ASSET,C)
    doc=read(C/'C_glb.json')
    for k,v in data.items():assert doc[k]==v,k
    assert 10000<=data['triangles']==m['triangles']==src['scene']['totals']['triangles']<=16000
    assert data['bbox_y_up_rest']['min'][1]==0 and abs(m['bbox']['min_z'])<1e-5 and abs(m['bbox']['height']-1.9)<1e-5
    assert m['normal_tangent_glb']['degenerate_triangles']==0
    assert len(data['joints'])==m['bones']==59 and sorted(data['joints'])==m['bone_names']==sorted(src['bones'])
    assert m['weights']['max_bone_influences']==data['max_influences']<=4 and m['weights']['max_weight_sum_error']<1e-6
    assert m['materials']==sorted(x['name'] for x in data['materials'])
    for name,graph in m['material_graph'].items():
        assert graph['Normal']['upstream'][0]['image']=='T_Tigre_Normal' and graph['Normal']['space']=='TANGENT'
        assert graph['Base Color']['image']=='T_Tigre_Albedo'
        for k,label in [('Metallic','Blue'),('Roughness','Green')]:
            assert graph[k]['output']==label and graph[k]['upstream'][0]['image']=='T_Tigre_MaskRoughnessMetallic'
        if name=='Tigre_Lombra':assert graph['Emission Color']['image']=='T_Tigre_Emissive'
    assert {k:i['sha256'] for k,i in m['images'].items()}==data['images']
    assert all(i['size']==[2048,2048] and i['embedded'] for i in m['images'].values())
    assert len(m['sockets'])==6 and data['sockets']==src['sockets']
    for name,x in m['sockets'].items():
        assert x['parent_type']=='BONE' and x['parent_bone']==data['sockets'][name] and x['object_type']=='EMPTY'
        assert x['start_to_cross_m']>0 and x['start_to_jab_m']>0
    assert m['fps']==24 and set(m['actions'])==set(data['animations'])=={'Idle_Combat','AA1_JabCross','Run'}
    # Mesma tolerância de 10 micrômetros para o rig e as malhas com o filtro nativo do glTF.
    # Também comparar sem filtragem e limitar o erro visível no PNG à fração de um pixel.
    precision=read(C/'C10_run_weights.json')
    assert precision['blend']==digest(blend) and precision['glb']==digest(glb)
    assert digest(C/precision['image'])==precision['sha256'] and not any(precision['empty'].values())
    assert precision['raw_weights']['max_control_delta']<1.e-7
    assert precision['using_exporter_cutoff_max_m']<1.e-5
    assert precision['close_upper_px']<.05 and precision['hero_upper_px']<.01
    assert precision['raw_weights']['cutoff']==.0001
    outside=[(n,k,d) for n,v in precision['frames'].items() for k,d in v.items() if d['raw_max_m']>=1e-5]
    assert all(n=='Run' and d['part']=='Calçao.R' and d['vertex'] in {x['vertex'] for x in precision['raw_weights']['affected']} for n,k,d in outside)
    for name,x in m['actions'].items():
        anim=data['animations'][name]
        assert anim['frames_24']==list(range(x['interval'][0],x['interval'][1]+1))
        assert x['nonfinite']==x['max_root_m']==anim['max_root_translation']==0
        assert max(x['max_socket_error_m'],x['max_joint_head_error_m'],x['first_last_vertex_delta_m'])<1e-5
        control=precision['frames'][name]
        assert len(control)==x['frames'] and max(f['control_max_m'] for f in control.values())<1e-5
        assert abs(max(f['raw_max_m'] for f in control.values())-x['max_bidirectional_nearest_vertex_error_m'])<1.e-8
        assert x['max_bidirectional_nearest_vertex_error_m']*1248/2.013<.01
    assert m['actions']['AA1_JabCross']['jab_hold_m']==m['actions']['AA1_JabCross']['cross_hold_m']==0
    b=read(C/'C_binary_motion.json')
    recheck=sample(C)
    for name,x in recheck['actions'].items():
        assert len(x['samples'])==m['actions'][name]['frames']
        for k,v in x['extrema'].items():assert abs(v-b['actions'][name]['extrema'][k])<1e-7
        r=x['extrema'];assert r['root_m']==r['zero_triangles']==0
        assert max(r['max_joint_socket_world_vs_v0_m'],r['max_socket_vs_import_m'],r['height_limits_error_m'])<1e-5
    proof=m['proof']
    assert digest(C/proof['file'])==proof['sha256']
    for view in proof['views'].values():assert view['cold']['strength']==0 and 5<=view['hot']['strength']<=8
    cam=proof['views']['moba']['camera']
    assert .1<cam['coverage']<.15 and abs(cam['pitch']-56)<.001 and cam['lens_mm']==78
    cloth=read(C/'C_contato_glb.json')
    assert cloth['sha256']==digest(glb) and cloth['source']==digest(blend)
    assert not any(cloth['empty'].values()) and len(cloth['samples'])==240 and cloth['step']==.25
    assert sum(x['triangles'] for x in cloth['parts'].values())==1632
    assert not cloth['hits'] and cloth['max_gap_m']<1e-6
    assert all(not any(x['contact'].values()) and not any(x['self_cross'].values()) for x in cloth['samples'])
    bridge=json.loads(next(s[10:] for s in (C/'bridge_final.txt').read_text(encoding='utf8').splitlines() if s.startswith('AUDITORIA ')))
    assert bridge['sha256']==digest(blend) and bridge['triangles']==m['triangles'] and bridge['sockets']==data['sockets']
    assert all(digest(ASSET/name)==q[2] for name,q in bridge['images'].items())
    assert 'MOLDE_REABERTO '+digest(C/'UV_estudo/cuts.npz') in (C/'bridge_final.txt').read_text(encoding='utf-8-sig')


def check_video(decode=False):
    motion=read(C/'C_motion.json');m=read(C/'reimport_manifest_lookdev.json')
    assert motion['sha256']==m['sha256'] and not any(motion['empty'].values())
    for name,clip in motion['clips'].items():
        assert len(clip['frames'])==m['actions'][name]['frames']
        assert all(x['strength'][0]==0. and 5.<=x['strength'][1]<=8. for x in clip['frames'])
        assert digest(C/clip['sheet'])==clip['sheet_sha256']
    for section in ['peaks','video']:
        assert digest(C/motion[section]['file'])==motion[section]['sha256']
    v=read(C/'C6_decode.json')
    assert v['sha256']==motion['video']['sha256'] and v['frames']==192 and v['fps']==24
    assert v['width']==1920 and v['height']==1080 and v['duration']==8 and v['max_pts_error']==0
    assert v['max_thumbnail_mae']<4 and max(k['still_average_error'] for k in v['keyframes'].values())<2
    if decode:
        from look_movie_check import check
        live=check(C)
        assert live['frames']==v['frames'] and live['max_thumbnail_mae']<4
    close=read(C/'C7_joint_detail.json')
    assert digest(C/close['png'])==close['sha256'] and close['glb']==motion['sha256']
    rays=[measurement for q in close['frames'][1:] for t in q['details'].values() for measurement in t['rays']]
    assert sum(len(z['depth_to_visible_skin_or_garment_m']) for z in rays)==64
    assert all(z['first_hits_of_four']==0 and min(z['depth_to_visible_skin_or_garment_m'])>0 for z in rays)

def check_files():
    import re
    from look_report import page
    html=(BASE/'LOOKDEV.html').read_text(encoding='utf-8')
    assert page()==html
    for href in re.findall(r'(?:href|src)="([^"]+)"',html):
        if href.startswith('#'):assert 'id="'+href[1:]+'"' in html
        elif href!=INDEX.name:assert (BASE/href).is_file(),href
    rest=read(C/'C8_blend_turnaround.json')
    assert rest['blend']==digest(BASE/'tigre_na_brasa.blend') and not rest['libraries']
    assert rest['default_heat']==0 and rest['active_tracks']==['Idle_Combat'] and rest['pose']=='REST'
    assert digest(C/rest['image'])==rest['sha256'] and abs(rest['bbox']['height']-1.90)<1e-5
    assert all(abs(sole)<1e-6 for sole in rest['feet'].values())
    for p in [*ASSET.glob('*.png'),*EV.glob('lookdev_iter_*/*.png')]:
        with Image.open(p) as im:im.verify()
    for name,doc in read(C/'C_publicacao.json').items():
        assert digest(ROOT/name)==doc['final']
        if doc['backup']:assert digest(ROOT/doc['backup'])==doc['previous']
    for p in [A/'portao_A.md',C/'portao_B.md',C/'portao_C.md',BASE/'LOOKDEV.md']:
        import re
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            if not target.startswith(('https://','#')):assert (p.parent/target).exists(),(p,target)
def paths():
    files=[*BASE.glob('look_*.py'),*BASE.glob('look_*.cjs'),BASE/'LOOKDEV.md',BASE/'LOOKDEV.html',BASE/'tigre_na_brasa.blend',
            BASE/'tigre_na_brasa_v0_backup.blend',*BASE.glob('backup_v0/*'),*EV.glob('lookdev_iter_*/**/*')]
    files.extend(ROOT/n for n in read(C/'C_publicacao.json'))
    return sorted({p for p in files if p.is_file() and '__pycache__' not in p.parts},key=lambda p:p.as_posix())
def main():
    if not __debug__:raise RuntimeError('Este verificador exige o Python sem -O.')
    old=v0()
    check_art();check_glb();check_video('--decode' in sys.argv);check_files()
    if '--seal' in sys.argv:
        with INDEX.open('x',encoding='utf8',newline='\n') as out:
            for p in paths():out.write(digest(p)+'  '+p.relative_to(ROOT).as_posix()+'\n')
    lookup=sha_table(INDEX)
    assert (BASE/'LOOKDEV.html') in lookup
    assert set(lookup)==set(paths()),'O conjunto dos arquivos mudou desde o fechamento.'
    for p,s in lookup.items():assert digest(p)==s,p
    print('Inventário do passe',len(lookup),'arquivos. Histórico da v0',old,'arquivos.')
    print('SHA-256 do GLB',digest(ASSET/'tigre_na_brasa.glb'))
    print('SHA-256 do índice',digest(INDEX))
if __name__=='__main__':main()

