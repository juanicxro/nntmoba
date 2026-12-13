"""Amplitude angular entre amostras, contatos com shorts, picos de mão e posições do pé de apoio."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from provas import *
def inspect_motion(scene,rig):
    d={}
    for name,(length,_) in clips.items():
        prev={};res={}
        for f in range(1,length+1):
            play(scene,rig,name,f)
            cur={b.name:b.matrix.to_quaternion() for b in rig.pose.bones}
            delta={k:math.degrees(2*math.acos(clamp(abs(cur[k].dot(q))))) for k,q in prev.items()}
            res[f]=dict(angles=delta)
            prev=cur
        d[name]=res
    return d
if __name__=='__main__':
    folder=BASE/'evidence'/sys.argv[-1]
    scene=fresh(folder/'Versions'/'animacao.blend')
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    d=inspect_motion(scene,rig)
    write(folder/'velocidade.json',d)
    for n,a in d.items():
        print(n,sorted([(round(v),k,i) for i,o in a.items() for k,v in o['angles'].items() if not k.startswith(('Thumb','Finger','Tip'))],reverse=True)[:12])

