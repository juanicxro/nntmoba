"""Vistas e vídeo partem sempre dos GLBs publicados, sem acesso à malha de autoria."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json, numpy as np
from corpo import sat
from estudio import camera, fresh, image, light
from math import radians
from mathutils import Vector as V
from movimento import HUMAN, WOLF, between
from retorno import activate, points, read_glb


def pair(samples=12):
    sc = fresh()
    light(sc, samples)
    sc.render.use_persistent_data = True
    actors = []
    for i, key in enumerate(("Humano", "Worgen")):
        a = read_glb(sc, key)
        stage = bpy.data.objects.new("Palco_" + key, None)
        sc.collection.objects.link(stage)
        for obj in a["objects"]:
            if not obj.parent:
                obj.parent = stage
        a["stage"] = stage
        actors.append(a)
    return sc, actors


def place(sc, actors, angles, names, times, positions):
    for a, yaw, name, t, pt in zip(actors, angles, names, times, positions):
        lo, hi = activate(a, name)
        a["stage"].rotation_euler.z = radians(yaw)
        a["stage"].location = pt
        # Both are sampled at 24 fps. Offset each active action by applying an NLA strip.
        ad = a["rig"].animation_data
        action = ad.action
        ad.action = None
        if "Apresentação" in ad.nla_tracks:
            track = ad.nla_tracks["Apresentação"]
            if track.strips[0].action != action:
                track.strips.remove(track.strips[0])
        else:
            track = ad.nla_tracks.new()
            track.name = "Apresentação"
        track.mute = False
        if not track.strips:
            track.strips.new("Prévia", 0, action)
        strip = track.strips[0]
        strip.frame_start_raw = 1 - t
        strip.frame_end_raw = 1 - t + hi - lo
        strip.extrapolation = "HOLD"
    sc.frame_set(1)
    bpy.context.view_layer.update()


def proof(out):
    sc, actors = pair(24)
    idle = ("Idle", "Idle_Combat")
    for name, angles, actions, times, coords, dim, h, y, z, pitch in [
        (
            "Dupla",
            (23, -16),
            idle,
            (6, 7),
            ((-1, 0, 0), (0.89, 0.09, 0)),
            (2000, 1350),
            2.87,
            -0.12,
            1.111,
            8,
        ),
        (
            "Combate",
            (-36, 34),
            ("Q_Fire", "AA_Slash_L"),
            (6, 7),
            ((-1.04, 0, 0), (0.94, 0.1, 0)),
            (2000, 1320),
            2.82,
            -0.18,
            1.09,
            11,
        ),
        (
            "MOBA_56",
            (-15, 15),
            idle,
            (6, 7),
            ((-0.97, 0, 0), (0.97, 0.07, 0)),
            (1860, 1080),
            2.57,
            -0.13,
            1.04,
            56,
        ),
        (
            "Costas",
            (171, -162),
            idle,
            (6, 7),
            ((-0.94, 0, 0), (0.88, -0.15, 0)),
            (1780, 1250),
            2.88,
            0,
            1.125,
            9,
        ),
    ]:
        place(sc, actors, angles, actions, times, coords)
        camera(sc, (0, y, z), 0, pitch, h, dim, persp=True)
        image(sc, out / (name + ".png"))
    for k, w in [("Humano", False), ("Worgen", True)]:
        sc = fresh()
        light(sc, 24)
        a = read_glb(sc, k)
        activate(a, idle[int(w)])
        sc.frame_set(3)
        bpy.context.view_layer.update()
        center = a["rig"].matrix_world @ a["rig"].pose.bones["Head"].head
        camera(
            sc,
            center + V((0, -0.145 if w else -0.051, 0.025 if w else 0.045)),
            -18,
            6,
            0.79 if w else 0.547,
            (1200, 1070),
            persp=True,
        )
        image(sc, out / (k + "_Rosto.png"))


def reel(scratch, first=0, last=288, inspect=False):
    sc, actors = pair(5)
    sc.cycles.max_bounces = 2
    cam = camera(sc, (0, -0.115, 1.09), 0, 9, 2.90, (1440, 900), persp=True)
    start = (-1.03, 0, 0), (0.94, 0.11, 0)
    stats = []
    for frame in range(first, last):
        if frame < 144:
            names = ("Idle", "Idle_Combat")
            f = frame % 48
            a = sat((frame - 8) / 128) * 360
            angles = (23 + a, -16 + a)
        elif frame < 208:
            names = ("Run", "Run_Predator")
            f = (frame - 144) % 16
            a = sat((frame - 144) / 63)
            angles = (23 + 40 * a, -16 - 45 * a)
        elif frame < 224:
            names = ("AA_Shoot", "AA_Slash_R")
            f = frame - 208
            angles = (56, -48)
        elif frame < 248:
            names = ("Q_Charge_Loop", "W_Spin360")
            f = frame - 224
            angles = (51, -45)
        elif frame < 267:
            names = ("Q_Fire", "R_Slam")
            f = frame - 248
            angles = (51, -45)
        else:
            names = ("Idle", "Idle_Combat")
            f = frame - 267
            a = sat(f / 20)
            angles = (51 - 28 * a, -45 + 29 * a)
        times = [min(f, (HUMAN, WOLF)[i][n]) for i, n in enumerate(names)]
        coords = start
        if frame >= 208:
            # Give the wide spin room and connect the raised arm across charge/release.
            end = sat((frame - 267) / 20)
            coords = between(((-1.53, 0, 0), (0.78, 0.11, 0)), start, end)
            cam = camera(sc, (0, -0.115, 1.09), 0, 9, between(3.21, 2.90, end), (1440, 900), persp=True)
            if 224 <= frame < 228:
                names = ("Q_Fire", names[1])
            elif 228 <= frame < 248:
                times[0] = round((frame - 228) * 24 / 20)
            elif 248 <= frame < 267:
                times[0] = min(f + 4, HUMAN["Q_Fire"])
            elif frame >= 267:
                times = [round(f * 48 / 20)] * 2
        place(sc, actors, angles, names, times, coords)
        if inspect:
            boxes = [projection(sc, cam, ob["meshes"]) for ob in actors]
            stats.append(
                dict(
                    frame=frame, actions=names, samples=times, boxes=boxes, gap=boxes[1][0] - boxes[0][2]
                )
            )
        else:
            image(sc, scratch / f"frame_{frame:04}.png")
    if inspect:
        (scratch / "quadros.json").write_text(json.dumps(stats, indent=2))
        print(
            "Limites",
            np.array([r["boxes"] for r in stats]).min(axis=(0, 1)),
            np.array([r["boxes"] for r in stats]).max(axis=(0, 1)),
        )
        print("Folga mínima", min(r["gap"] for r in stats))
        print("Sobreposições", [(r["frame"], round(r["gap"], 3)) for r in stats if r["gap"] < 0.03])


def projection(sc, cam, meshes):
    """Screen bounds from every evaluated vertex, in normalized image coordinates."""
    view = cam.matrix_world.inverted()
    dep = bpy.context.evaluated_depsgraph_get()
    p = cam.calc_matrix_camera(dep, x=sc.render.resolution_x, y=sc.render.resolution_y)
    m = np.array(p @ view)
    xyz = points(meshes)
    clip = xyz @ m[:, :3].T + m[:, 3]
    ndc = 0.5 + 0.5 * clip[:, :2] / clip[:, 3:4]
    return [*ndc.min(0).tolist(), *ndc.max(0).tolist()]


if __name__ == "__main__":
    mode, dest, *opts = sys.argv[sys.argv.index("--") + 1 :]
    dst = Path(dest).resolve()
    dst.mkdir(exist_ok=True, parents=True)
    if mode == "proof":
        proof(dst)
    elif mode in ("film", "inspect"):
        reel(dst, *list(map(int, opts)), inspect=mode == "inspect")
    else:
        raise ValueError(mode)
