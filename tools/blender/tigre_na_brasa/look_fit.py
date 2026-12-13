"""Ajuste numérico do molde em memória, antes do próximo registro do portão."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_contact import *
from look_shape import Atelier
def check(s,r):
    cloth={}
    for name,(n,fn) in clips.items():
        for f in range(1,n+1):
            play(s,r,name,f)
            v=intersections(s)
            t=contact(s,('Calçao','Deltoide','Dedo','Polegar','Bandagens'))
            if any(v.values()) or t:cloth[name+'_'+str(f)]=dict(legs=v,self=t)
    print('shorts',len(cloth),str(cloth)[:1200])
    play(s,r,'Idle_Combat',1)
    print('contact', {k:len(a) for k,a in contact(s).items()})
    r.data.pose_position='REST';bpy.context.view_layer.update()
    print('rest', {k:len(a) for k,a in contact(s).items()})
    print('tesselation',census(model(s))['totals'])
if __name__=='__main__':
    s,r=restore(BASE/'tigre_na_brasa_v0_backup.blend')
    design=Atelier(s);design.sculpt()
    check(s,r)

