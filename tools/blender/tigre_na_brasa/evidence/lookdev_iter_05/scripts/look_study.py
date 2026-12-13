"""Modelos numéricos candidatos, sem render ou edição na cena. Mantém históricos de cada lote."""
from look_pattern import *
SCENARIOS=[
    dict(id='input'),dict(id='Ajuste livre'),
    dict(id='Centro baixo',baseL=[129.,872.],baseR=[125.,874.],goalL=[91.,789.],goalR=[172.,763.],pose_cost=.72,tolerance=2.4,max_delta=25),
    dict(id='Centro baixo controlado',baseL=[132.,871.],baseR=[125.,874.],goalL=[94.,788.],goalR=[172.,763.],pose_cost=1.65,tolerance=2.4,max_delta=24),
    dict(id='Folga',baseL=[127.,876.],baseR=[125.,874.],goalL=[87.,791.],goalR=[167.,760.],relative=.75,wp=1.25,pose_cost=1.,tolerance=2.4,max_delta=21,sx=.64)
]
def study(it,filename,cases=SCENARIOS):
    out=BASE/'evidence'/it
    folder=out/'UV_estudo';folder.mkdir(exist_ok=True)
    raw=np.load(out/'UV_input.npz')
    arr={};reports=[]
    for ix,cfg in enumerate(cases):
        rec=dict(index=ix,case=cfg)
        for side in 'LR':
            if cfg['id']=='input':
                sol=dict(P=raw['local'+side]*1000,W=raw['w'+side])
            else:sol,rec[side]=fit(raw,side,cfg)
            posed=skin(sol['P'],sol['W'],raw['transforms'+side])/1000.
            arr.setdefault(side,[]).append(posed)
            for k,v in sol.items():arr[str(ix)+k+side]=v
        reports.append(rec);print(ix,cfg['id'],flush=True)
    with (folder/(filename+'.npz')).open('xb') as h:np.savez_compressed(h,**arr,configs=json.dumps(reports))
if __name__=='__main__':study(*sys.argv[-2:])

