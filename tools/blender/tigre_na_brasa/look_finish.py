"""Composição da pintura com oclusão ambiente, curvatura e normais da escultura."""
from look_paint import *
def stretch(x):
    return [float(a) for a in np.quantile(x,[0,.01,.1,.5,.9,.99,1])]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tinted(ao,kind):
    stain=np.zeros((*kind.shape,3),np.float32)
    # Coeficiente maior no verde preserva a temperatura das meias-tintas.
    stain[:]=[.308,.409,.263]
    stain[kind==1]=[.236,.335,.373]
    stain[kind==2]=[.187,.245,.287]
    stain[kind==3]=[.284,.361,.368]
    stain[kind==4]=[.265,.347,.299]
    stain[kind==5]=[.145,.175,.185]
    stain[kind==6]=[.145,.175,.185]
    return 1-(1-ao[:,:,None])*stain
def compose(it,source):
    out=BASE/'evidence'/it
    raw=BASE/'evidence'/source
    meta=raw/'B_bake.json'
    if not meta.is_file():raise FileNotFoundError(meta)
    paint=np.load(raw/'B_pigment.npz')
    oc=np.load(raw/'B_bake_Occlusion.npy').astype('f4')
    norm=np.load(raw/'B_bake_Normal.npy').astype('f4')
    valid=(oc[:,:,3]>.5)&(norm[:,:,3]>.5)
    ids=paint['ids'];names=paint['names'].tolist()
    k=paint['kind']
    ao,point,curve=oc[:,:,:3].transpose(2,0,1)
    assert (np.std(ao[valid])>.025 and np.std(curve[valid])>.01)
    ao[~valid]=1.;point[~valid]=.5;curve[~valid]=.5
    ao=blur(ao,.94)
    # Dilatação do bake já ocupa quatro texels. O desfoque curto reduz a granulação do AO.
    signed=blur(np.clip((curve-.50)*2.1,-1.,1.),1.03)
    convex=np.clip(blur((point-.5)*7.,1.),-1,1)
    polish=.68*signed+.32*convex
    # Realce de quina, com limitação explícita para evitar borda desenhada nas ilhas.
    glow=np.clip(polish,-1,1)*.146
    band=(k==0)&(paint['albedo'][:,:,0]>165)
    glow[band]*=.77
    before=paint['albedo'].astype('f4')
    gain=tinted(ao,k)
    # Off-white nos nós e faixas. A oclusão no tecido claro é quente e mais curta.
    gain[band]=1.-(1-ao[band][:,None])*np.array([.139,.182,.226])
    bright=np.isin(ids,[i for i,nm in enumerate(names) if nm.startswith(('Olho','Iris','Boca'))])
    gain[bright]=1.-(1.-gain[bright])*.49
    alb=before*gain*(1.+glow[:,:,None])
    alb+=np.maximum(glow,0.)[:,:,None]*[28,18,8]
    alb[(ids==0)]=rgb('362036')
    a=(k==2)&(paint['metal']>.55)
    alb[a]*=[1.,1.024,.963]
    deep=(k==1)&(before[:,:,0]>92)
    alb[deep]*=[1.01,1.016,.988]
    alb[k==3]*=1.043
    if it in ('lookdev_iter_04','lookdev_iter_05'):
        from look_acabamento import glaze
        layout=it if it=='lookdev_iter_05' else get(source,'B_shader.json')['geometry']
        alb=glaze(BASE/'evidence'/layout,raw,alb,ids,names,k)
    normal=norm[:,:,:3]*2-1
    normal[~valid]=[0,0,1]
    micro=paint['micro']
    dv,du=np.gradient(micro)
    normal[:,:,0]-=.50*du;normal[:,:,1]+=.50*dv
    normal/=np.maximum(1e-8,np.linalg.norm(normal,axis=2,keepdims=True))
    normal[~valid]=[0,0,1]
    rough=paint['rough'].copy()
    metal=saturate(paint['metal'])
    rough+=.008*(1-ao)-.017*polish
    for idx,lo,hi in [(0,.824,.916),(1,.624,.716),(2,.284,.376),(3,.652,.795)]:
        use=(k==idx)
        if idx==3:use=use&(metal<.1)
        rough[use]=np.clip(rough[use],lo,hi)
    mask=to_u8(255.*saturate(paint['mask']))
    maps=dict(Albedo=to_u8(alb),Normal=to_u8((normal+1)*127.5),Roughness=to_u8(255*rough),Metallic=to_u8(255*metal),EmissiveMask=mask)
    report=dict(bake=digest(meta),source=source,channels=dict(ao=stretch(ao[valid]),signed=stretch(signed[valid]),pointiness=stretch(point[valid]),highlight=stretch(glow[valid])),
        mean_absolute_albedo_change=float(np.abs(before[valid]-alb[valid]).mean()),coverage=int(valid.sum()),textures={})
    for tag,pixels in maps.items():
        path=out/f'T_Tigre_{tag}.png'
        with open(path,'xb') as f:Image.fromarray(pixels).save(f,format='PNG',compress_level=6)
        recovered=np.asarray(Image.open(path))
        assert np.array_equal(recovered,pixels)
        report['textures'][tag]=dict(file=path.name,size=list(recovered.shape),sha256=digest(path),span=[int(recovered.min()),int(recovered.max())])
    mask=np.array(Image.open(out/'T_Tigre_EmissiveMask.png'))
    rough=np.array(Image.open(out/'T_Tigre_Roughness.png'))/255
    metal=np.array(Image.open(out/'T_Tigre_Metallic.png'))/255
    n=np.array(Image.open(out/'T_Tigre_Normal.png'))/127.5-1.
    report['normal_norms']=stretch(np.linalg.norm(n[valid],axis=1))
    report['mask_levels']=np.unique(mask).tolist()
    report['active']={names[i]:dict(active=int(((ids==i)&(mask>0)).sum()),white=int(((ids==i)&(mask==255)).sum())) for i in np.unique(ids[mask>0])}
    report['by_class']={}
    for i,label in enumerate(['tecido','pele','metais','tenis','cabelo','olhos','cigarro']):
        use=(k==i)&valid
        if i==3:use=use&(metal<.1)
        report['by_class'][label]=dict(roughness=stretch(rough[use]),metallic=stretch(metal[use]),AO_factor=float(gain[use].mean()))
    report['limits']=dict(white_core=int((mask==255).sum()),partial=int(((mask>0)&(mask<255)).sum()),others=int((mask[ids==0]!=0).sum()))
    with open(out/'B_mapas.json','x',encoding='utf8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print(report['channels'],report['limits'])
if __name__=='__main__':compose(*sys.argv[-2:])

