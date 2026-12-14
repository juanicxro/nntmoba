"""Validação da armação e pranchas de movimento."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json, numpy as np
from collections import defaultdict
from estudio import PROOF, camera, construct, fresh, image, light
from materiais import shader
from mathutils.bvhtree import BVHTree
from movimento import HUMAN, WOLF, pose
from rig import Actor
from superficie import source


def prepare(w, folder):
    sc = fresh()
    m = construct(w)
    sc.name = "Nascimento • " + m.key
    obs, stats = source(sc, folder, m.key)
    assert abs(m.scale() - stats["scale"]) < 1e-8
    light(sc)
    shader(obs, m.key)
    rig = Actor(sc, m, obs)
    return sc, rig


def sample(sc, a, out, views=None):
    w = a.w
    if views is None:
        views = [
            ("Idle_Combat" if w else "Idle", 0, -26, 7),
            ("Idle_Combat" if w else "Idle", 0, 8, 56),
            ("Run_Predator" if w else "Run", 0.22, -50, 9),
            ("Run_Predator" if w else "Run", 0.67, 18, 6),
            ("AA_Slash_R" if w else "AA_Shoot", 0.5 if w else 0.32, -39, 8),
        ]
    h = 2.375 if w else 1.9
    sc.cycles.samples = 6
    for i, (key, t, yaw, pitch) in enumerate(views):
        a.pose(pose(w, key, t))
        camera(sc, (0, -0.19 if w else -0.066, h * 0.471), yaw, pitch, h * 1.21, (600, 680), persp=True)
        image(sc, out / (a.m.key + f"_{i:02d}.png"))


def audit(a, clips, out):
    """Test remote pieces, away from intentional garment and anatomical junctions."""
    obs = {ob["part"]: ob for ob in a.obs}
    fs = {name: [list(p.vertices) for p in o.data.polygons] for name, o in obs.items()}

    def overlap(x, y):
        if (vs[x].min(0) > vs[y].max(0)).any() or (vs[x].max(0) < vs[y].min(0)).any():
            return False
        for k in [x, y]:
            if k not in cache:
                cache[k] = BVHTree.FromPolygons(vs[k].tolist(), fs[k])
        return bool(cache[x].overlap(cache[y]))

    report = {}
    for name, n in clips.items():
        hits = defaultdict(list)
        floors = []
        hands = []
        paws = []
        loop = 0.0
        for i in range(n + 1):
            a.pose(pose(a.w, name, i / n))
            vs = a.cloud()
            if not i:
                origin = vs
            if i == n:
                loop = max(np.linalg.norm(vs[k] - origin[k], axis=1).max() for k in vs)
            cache = {}
            floors.append(min(x[:, 2].min() for x in vs.values()))
            hands.append(min(x[:, 2].min() for k, x in vs.items() if k.startswith("Luva")))
            paws.append([vs[("Pata" if a.w else "Coturno") + s][:, 2].min() for s in (".R", ".L")])
            for t in (".L", ".R"):
                check = [
                    "Cilindro • brecha",
                    "Bolsos • cinto",
                    "Cordão",
                    "Colete • couraça",
                    "Colar • frente",
                    "Bolsos • colete",
                    "Calça" + t,
                    "Painel lateral" + t,
                ]
                for part in [
                    "Luva" + t,
                    ("Antebraço • pelo" if a.w else "Antebraço") + t,
                    "Munhequeira" + t,
                ] + (["Relíquia • Canhão de Mão"] if not a.w and t == ".R" else []):
                    for target in check:
                        if overlap(part, target):
                            hits[part + " / " + target].append(i + 1)
            for x, y in [
                ("Cilindro • brecha", "Calça.L"),
                ("Luva.L", "Luva.R"),
                ("Joelheira.L", "Joelheira.R"),
                ("Colar • frente", "Bolsos • colete"),
                ("Colar • dorso", "Bolsos • colete"),
            ]:
                if overlap(x, y):
                    hits[x + " / " + y].append(i + 1)
        report[name] = dict(
            frames=n + 1,
            hits=hits,
            min_z=float(min(floors) * a.k),
            max_z_floor=float(max(floors) * a.k),
            min_hands_z=float(min(hands) * a.k),
            soles=(np.array(paws) * a.k).round(5).tolist(),
            loop_error_m=float(loop * a.k),
        )
        print(name, round(min(floors) * a.k, 4), {k: len(v) for k, v in hits.items()}, flush=True)
    (out / (a.m.key + "_rig.json")).write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )


if __name__ == "__main__":
    folder, target, stage = sys.argv[sys.argv.index("--") + 1 :]
    out = PROOF / target
    out.mkdir(parents=True, exist_ok=True)
    for w, clips in [(False, HUMAN), (True, WOLF)]:
        sc, a = prepare(w, folder)
        if stage in ("audit", "all"):
            audit(a, clips, out)
        if stage in ("visual", "all"):
            sample(sc, a, out)
        if stage == "peaks":
            samples = (
                [0.0, 0.69, 0.48, 0.48, 0.53, 0.46, 0.47, 0.35, 0.58, 0.49, 1.0]
                if w
                else [0.0, 0.64, 0.3, 0.48, 0.36, 0.58, 0.38, 0.84, 1.0]
            )
            sc.cycles.samples = 5
            for j, (name, t) in enumerate(zip(clips, samples)):
                a.pose(pose(w, name, t))
                vs = np.concatenate(list(a.cloud().values())) * a.k
                ctr = (vs.min(0) + vs.max(0)) * 0.5
                yaw = -33 if not w else 23
                if name.endswith("R"):
                    yaw = -27
                camera(
                    sc,
                    ctr,
                    yaw,
                    13,
                    max(2.36 if w else 2.11, np.ptp(vs, axis=0).max() * 1.2),
                    (490, 490),
                    persp=True,
                )
                image(sc, out / f"{a.m.key}_{j:02d}_{name}.png")
        if stage == "nla":
            a.animate(clips, pose)
            print("NLA", a.m.key, list(a.rig.animation_data.nla_tracks.keys()))
            bpy.ops.wm.save_as_mainfile(filepath=str(out / (a.m.key + ".blend")), compress=True)
