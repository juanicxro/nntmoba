"""Distribuição de pesos no lado flexor, sem alterar a armature ou os clipes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_fit import *
from itertools import product
def sample(s,r,d,suf):
    o=d.parts['Deltoide_Biceps_Ulna'+suf];m=o.data
    m.calc_loop_triangles()
    faces=[list(t.vertices) for t in m.loop_triangles]
    fs=[set(f) for f in faces]
    p=np.array([v.co for v in m.vertices])
    initial=[]
    for n,f in [('Idle_Combat',1),('Run',9),('Run',1),('Run',5),('AA1_JabCross',3),('AA1_JabCross',6),('AA1_JabCross',13),('AA1_JabCross',10)]:
        play(s,r,n,f)
        elbow='Elbow'+suf
        M=np.array(r.pose.bones[elbow].matrix@r.data.bones[elbow].matrix_local.inverted())
        endpoint=p@M[:3,:3].T+M[:3,3]
        initial.append((points([o]),endpoint,n+str(f)))
    j,i=np.mgrid[0:16,0:14]
    def evaluate(mix):
        result=[]
        ds=0.
        delta=0.
        for pts,end,label in initial:
            P=pts+(end-pts)*mix
            b=BVHTree.FromPolygons(P.tolist(),faces,all_triangles=True)
            bad=[(a//2,c//2) for a,c in b.overlap(b) if a<c and not fs[a]&fs[c]]
            ds=max(ds,np.linalg.norm(P-pts,axis=1).max())
            delta+=np.linalg.norm(P-pts,axis=1).mean()
            result.append(len(bad))
        return result,float(ds),float(delta/len(initial))
    def choose(a,b,c,e,off):
        q=np.clip(1-np.maximum(0.,abs(j-8.0)-a)/(b-a),0.,1.)
        g=np.clip(1.-(np.abs(i-7.-off*(j-8.)/4)/c)**2,0.,1.)
        return (q*g*e).reshape(-1,1)
    results=[]
    for pars in [(0.,1.,1.,0.,0.)]+list(product([.5,1.5,2.5],[4.,5.,6.,7.],[2.,2.75,3.5,4.5],[.34,.5,.65,.8,1.],[-1.4,-.7,0,.7,1.4])):
        mix=choose(*pars)
        bad,peak,mean=evaluate(mix)
        score=sum(bad)+2*bad[0]+peak*67.+mean*400
        results.append(dict(params=pars,contacts=bad,peak=peak,mean=mean,score=score))
    print(suf,results[0])
    print('best',sorted(results,key=lambda v:v['score'])[:2])
    return sorted(results,key=lambda v:v['score'])[:25]
if __name__=='__main__':
    s,r=restore(BASE/'tigre_na_brasa_v0_backup.blend')
    d=Atelier(s);d.sculpt()
    write(evidence(sys.argv[-1])/'A_elbow.json',{suf:sample(s,r,d,suf) for suf in ['.L','.R']})

