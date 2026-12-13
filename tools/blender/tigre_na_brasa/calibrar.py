"""Estima folga geométrica antes da amostragem NLA, sem alterar a malha em repouso."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from provas import *
def sample(scene,rig):
    poses={'kick':dict(idle(),kick=1,shift=(57,5,-30),twist=-8,yaw=0,lean=-6)}
    poses.update({name+'_'+str(f):fn(f) for name,(length,fn) in clips.items() for f in range(1,length+1)})
    table={}
    for name,c in poses.items():
        rig.pose(c)
        hits=intersections(scene)
        table[name]=dict(intersections=hits,floor=footpos(model(scene)))
    return table
if __name__=='__main__':
    scene,rig=setup('iter_02','iter_02')
    data=sample(scene,rig)
    write(BASE/'evidence'/sys.argv[-1]/'calibracao.json',data)

