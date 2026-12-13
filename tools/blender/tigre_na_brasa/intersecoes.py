"""Diagnóstico de interseções entre os painéis e a malha das coxas em todos os quadros."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from rig import *
from mathutils.bvhtree import BVHTree
from collections import Counter

def intersections(scene):
    dep=bpy.context.evaluated_depsgraph_get()
    obs={o.get('part'):o for o in model(scene)}
    trees={}
    def tree(part):
        if part not in trees:trees[part]=BVHTree.FromObject(obs[part],dep)
        return trees[part]
    hits={}
    for s in ('.L','.R'):
        counts=Counter()
        for a,b in tree('Perna'+s).overlap(tree('Calçao'+s)):
            counts[(a//14,b//20)]+=1
        hits[s]={str(k):v for k,v in sorted(counts.items())}
    return hits
def verify(scene,rig):
    results={}
    for n,(length,fn) in clips.items():
        for f in range(1,length+1):
            play(scene,rig,n,f)
            results[n+'_'+str(f)]=intersections(scene)
    return results
if __name__=='__main__':
    folder=BASE/'evidence'/sys.argv[-1]
    scene=fresh(folder/'Versions'/'animacao.blend')
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    write(folder/'intersecoes.json',verify(scene,rig))

