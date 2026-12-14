"""Dados de superfície do atlas. Oclusão por vértice, com raios de hemisfério em repouso."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json, numpy as np
from estudio import PROOF, fresh
from math import cos, sin, sqrt
from perfil import SWATCH
from mathutils.bvhtree import BVHTree


def source(sc, folder, key):
    src = PROOF / folder / "Versions" / (key + ".blend")
    with bpy.data.libraries.load(str(src), link=False) as (a, b):
        b.collections = [n for n in a.collections if n.startswith("Nascimento_")]
    coll = b.collections[0]
    sc.collection.children.link(coll)
    return list(coll.objects), json.loads(coll["metrics"])


def bvh(obs):
    verts = []
    faces = []
    for ob in obs:
        mesh = ob.data
        off = len(verts)
        verts.extend([v.co.copy() for v in mesh.vertices])
        faces.extend([[off + i for i in f.vertices] for f in mesh.polygons])
    return BVHTree.FromPolygons(verts, faces)


def shadow(ob, tree, k):
    rays = []
    for j in range(40):
        theta = j * 2.3999632297
        r = sqrt((j + 0.5) / 40)
        rays.append((r * cos(theta), r * sin(theta), sqrt(1 - r * r)))
    occ = []
    for v in ob.data.vertices:
        n = v.normal.copy()
        x = n.orthogonal().normalized()
        y = n.cross(x)
        o = v.co + n * (k * 0.075)
        a = 0.0
        for u, w, h in rays:
            dist = tree.ray_cast(o, x * u + y * w + n * h, k * 12)[-1]
            if dist is not None:
                a += 1 / (1 + (dist / (k * 5.5)) ** 2)
        occ.append(a / len(rays))
    return occ


def data(obs, key, scale, file):
    tree = bvh(obs)
    uv = []
    attr = []
    ids = []
    names = []
    shades = []
    for ob in obs:
        mesh = ob.data
        mesh.calc_loop_triangles()
        ao = shadow(ob, tree, scale)
        names.append(ob["part"])
        for tri in mesh.loop_triangles:
            pigment = ob.material_slots[tri.material_index].material["pigment"]
            if pigment not in shades:
                shades.append(pigment)
            ids.append((shades.index(pigment), len(names) - 1))
            uvs = []
            vals = []
            for l in tri.loops:
                i = mesh.loops[l].vertex_index
                v = mesh.vertices[i]
                n = mesh.corner_normals[l].vector
                vals.append([*(v.co / scale), *n, ao[i], 1 - n.dot(v.normal)])
                uvs.append(mesh.uv_layers.active.data[l].uv[:])
            uv.append(uvs)
            attr.append(vals)
    np.savez(
        file,
        uv=np.array(uv),
        attributes=np.array(attr, np.float32),
        ids=ids,
        names=names,
        shades=shades,
        palette=np.array(
            [
                (*bytes.fromhex(SWATCH[k][0]), *SWATCH[k][1:3], SWATCH[k][3] if len(SWATCH[k]) > 3 else 0)
                for k in shades
            ],
            np.float32,
        ),
    )
    print("BAKE", key, len(uv), flush=True)


if __name__ == "__main__":
    folder, scratch = sys.argv[sys.argv.index("--") + 1 :]
    Path(scratch).mkdir(parents=True, exist_ok=True)
    for key in ("Humano", "Worgen"):
        sc = fresh()
        obs, stats = source(sc, folder, key)
        data(obs, key, stats["scale"], Path(scratch) / (key + ".npz"))
