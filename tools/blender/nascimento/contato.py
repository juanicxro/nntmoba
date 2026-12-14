"""Contato entre peças de autoria, em repouso e antes da deformação."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import json
from estudio import PROOF
from mathutils.bvhtree import BVHTree
from provas import prepare


def proximity(actor):
    geos = {o["part"]: o for o in actor.obs}
    trees = {
        k: BVHTree.FromPolygons(
            [v.co.copy() for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons]
        )
        for k, ob in geos.items()
    }
    # An overlapping face is stronger evidence than a nearby sampled vertex.
    contacts = {k: [] for k in geos}
    for i, k in enumerate(geos):
        for other in list(geos)[i + 1 :]:
            if trees[k].overlap(trees[other]):
                contacts[k].append(other)
                contacts[other].append(k)
    gaps = {}
    for label, ob in geos.items():
        if contacts[label]:
            continue
        near = min(
            (min(trees[o].find_nearest(v.co)[3] for v in ob.data.vertices), o) for o in geos if o != label
        )
        gaps[label] = dict(neighbor=near[1], gap_mm=1000 * near[0])
    return dict(contacts=contacts, isolated=gaps)


if __name__ == "__main__":
    source_dir, output = sys.argv[sys.argv.index("--") + 1 :]
    report = {}
    for wolf in [False, True]:
        sc, a = prepare(wolf, source_dir)
        report[a.m.key] = proximity(a)
        print(a.m.key, report[a.m.key]["isolated"])
    (PROOF / output / "contatos.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )
