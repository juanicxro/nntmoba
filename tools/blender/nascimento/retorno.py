"""Compara quadros, pontos e encaixes nas duas direções depois da reimportação."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json, numpy as np
from estudio import ASSET, BASE, PROOF, fresh
from rig import play
from mathutils.kdtree import KDTree


def points(meshes):
    dep = bpy.context.evaluated_depsgraph_get()
    arrays = []
    for ob in meshes:
        o = ob.evaluated_get(dep)
        xyz = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", xyz)
        mat = np.array(o.matrix_world, np.float32)
        arrays.append(xyz.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3])
    return np.concatenate(arrays)


def transforms(socks):
    return {o.name: np.array(o.matrix_world) for o in socks}


def read_glb(sc, key):
    names = set(bpy.data.objects)
    actions = set(bpy.data.actions)
    res = bpy.ops.import_scene.gltf(
        filepath=str(ASSET / f"nascimento_{key.lower()}.glb"),
        import_pack_images=True,
        merge_vertices=False,
        guess_original_bind_pose=True,
    )
    assert "FINISHED" in res
    objects = list(set(sc.objects) - names)
    acts = {a.name.split(".")[0]: a for a in bpy.data.actions if a not in actions}
    rig = next(o for o in objects if o.type == "ARMATURE")
    socks = [o for o in objects if o.name.startswith("Socket_")]
    meshes = [o for o in objects if o.type == "MESH" and o.name.startswith(key + "_")]
    assert len(meshes) == (3 if key == "Humano" else 2), [(o.name, o.type) for o in objects]
    ad = rig.animation_data
    for tr in ad.nla_tracks:
        tr.mute = True
    for m in meshes:
        mat = m.material_slots[0].material
        albedo = next(
            n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and "Albedo" in n.image.name
        )
        mat.node_tree.nodes.active = albedo
    return dict(rig=rig, objects=objects, sockets=socks, meshes=meshes, actions=acts)


def activate(actor, key):
    ad = actor["rig"].animation_data
    action = actor["actions"][key]
    ad.action = action
    ad.action_slot = action.slots[0]
    return tuple(map(round, action.frame_range))


def sample_source(key):
    path = BASE / f"nascimento_{key.lower()}.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    sc = bpy.context.scene
    rig = next(o for o in sc.objects if o.type == "ARMATURE")
    obs = [o for o in sc.objects if o.get("part")]
    sockets = [o for o in sc.objects if o.name.startswith("Socket_")]
    assert len(sockets) == 3
    assert sum(o.type == "CAMERA" for o in sc.objects) == 2
    data = {}
    for t in rig.animation_data.nla_tracks:
        data[t.name] = []
        for f in range(1, int(t.strips[0].frame_end) + 1):
            play(sc, rig, t.name, f)
            data[t.name].append((points(obs), transforms(sockets)))
    return data


def nearest(a, b):
    # Export splits vertices at UV and hard edges. Compare sets, not vertex order.
    tree = KDTree(len(a))
    for i, v in enumerate(a.tolist()):
        tree.insert(v, i)
    tree.balance()
    return max(tree.find(v)[2] for v in b.tolist())


def check(key, out):
    data = sample_source(key)
    sc = fresh()
    sc.render.fps = 24
    actor = read_glb(sc, key)
    assert set(data) == set(actor["actions"]), (data.keys(), actor["actions"].keys())
    rig = actor["rig"]
    report = {}
    for name, samples in data.items():
        start, end = activate(actor, name)
        assert end - start + 1 == len(samples), (name, start, end, len(samples))
        records = []
        for i, (ref, anchors) in enumerate(samples):
            sc.frame_set(i + start)
            bpy.context.view_layer.update()
            sockets = transforms(actor["sockets"])
            assert set(anchors) == set(sockets)
            root = (rig.matrix_world @ rig.pose.bones["Root"].head).length
            p = points(actor["meshes"])
            assert np.isfinite(p).all()
            dr = max(float(np.abs(anchors[n] - sockets[n]).max()) for n in sockets)
            distance = max(nearest(p, ref), nearest(ref, p))
            records.append(
                dict(
                    frame=i + start,
                    min_z=float(p[:, 2].min()),
                    max_z=float(p[:, 2].max()),
                    root=root,
                    delta_m=distance,
                    socket_matrix=dr,
                )
            )
        err = max(r["delta_m"] for r in records)
        anc = max(r["socket_matrix"] for r in records)
        report[name] = dict(count=len(records), max_delta_m=err, socket_matrix=anc, frames=records)
        print("CHECK", key, name, len(records), err, anc, flush=True)
    output = out / f"{key}_retorno.json"
    output.write_text(json.dumps(report, indent=2))
    assert max(r["max_delta_m"] for r in report.values()) < 0.0001
    assert max(r["socket_matrix"] for r in report.values()) < 0.0001


if __name__ == "__main__":
    for k in ["Humano", "Worgen"]:
        check(k, PROOF / sys.argv[-1])
