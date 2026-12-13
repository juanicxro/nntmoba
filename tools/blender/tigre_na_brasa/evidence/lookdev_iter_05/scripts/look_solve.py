"""Receitas dos dois lotes numéricos que originaram o corte escolhido.
Usar em cópia de trabalho, após look_short_scan.py. O estudo original é imutável.
1. look_solve.py <it> balanced
2. Blender -b -P look_drape.py -- <it> evidence/<it>/UV_estudo/balanced.npz
3. look_drawing.py <it> balanced
4. look_solve.py <it> cuts
5. Blender -b -P look_drape.py -- <it> evidence/<it>/UV_estudo/cuts.npz
"""
import sys
from look_study import study as batch
from look_balance import study as refine

def initial(it):
    prior=dict(baseL=[141.,877.],baseR=[127.,879.],goalL=[94.,789.],goalR=[170.,766.],pose_cost=1.42,max_delta=24.,lock=True,scaleL=.91,scaleR=.936,angleL=12.,angleR=12.,seam=True,tolerance=2.65,
         ends=1.15,spread=.24,emblem=[136.,131.],template_tilt=5.,cost_target=[1.6,1.4,1.8,2.2],orientation=25.,steps=48,
         precision=5.,balance=2.0,pin=True)
    cases=[dict(prior,id='seda1'),dict(prior,id='seda2',balance=4.5,relative=.7,orientation=39.,angleR=8.),
      dict(prior,id='seda3',balance=8.0,precision=3.0,relative=.75,wp=1.3,orientation=40.,baseR=[123.,872.],pose_cost=1.8),
      dict(prior,id='seda4',balance=4.2,precision=2.3,baseL=[136.,879.],baseR=[127.,879.],max_delta=20.,pose_cost=2.,orientation=43.)]
    batch(it,'balanced',cases)

def final(it):
    cases=[dict(id='corte1',L=0,R=1),dict(id='corte2',L=1,R=0,offsetL=[5.,-2.],offsetR=[-3.,3.],rotateR=-3.,stretchL=[1.025,1.04],stretchR=[.975,.98],regular=.7,limit=10.,penalty=3.),
    dict(id='corte3',L=2,R=2,offsetL=[5.,1.],offsetR=[.0,4.],rotateR=-3.,stretchL=[1.04,1.05],stretchR=[.98,.975],regular=.74,penalty=3.),
    dict(id='corte4',L=0,R=3,offsetL=[4.,-1.],offsetR=[-2.,3.],rotateR=-1.,stretchL=[1.037,1.042],stretchR=[.98,.97],regular=.8,limit=9.,penalty=3.3),
    dict(id='corte5',L=1,R=1,offsetL=[4.,0.],offsetR=[-2.,3.],rotateR=-4.,stretchL=[1.038,1.046],stretchR=[.98,.97],regular=.56,limit=9.,penalty=5.5)]
    refine(it,'cuts','balanced',cases)

if __name__=='__main__':
    it,phase=sys.argv[-2:]
    {'balanced':initial,'cuts':final}[phase](it)

