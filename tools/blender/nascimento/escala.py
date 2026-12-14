"""Teste do GLB com o enquadramento da arena de Windows, em estúdio, sem Unity."""

import sys
from math import tan
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json
from estudio import PROOF, camera, image
from math import radians
from mathutils import Vector as V
from vitrine import pair, place, projection


def frame(sc):
    # ArenaFraming, ArenaCamera.Place e referência de altura do TigreAvatar.
    # Uma unidade da arena tem 1,90 / 4 metros no espaço de autoria.
    d = 74 * (1.90 / 4)
    lens = 12 / tan(radians(27 * 0.5))
    cam = camera(sc, (0, 0, 0.95), -8, 56, d * 24 / 78, (1920, 1080), "Arena_16x9", True)
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    bpy.context.view_layer.update()
    return cam


def floor(sc):
    # Flat, neutral background. Remove only this test scene's studio cove.
    assert bpy.app.background
    sc.objects["Estúdio"].hide_render = True
    for ob in sc.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
    studio = bpy.data.meshes.new("Chão de prova")
    studio.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Piso", studio)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new("Terra")
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.27, 0.253, 0.195, 1)
    shader.inputs["Roughness"].default_value = 0.94
    ob.data.materials.append(mat)
    sun = bpy.data.lights.new("Sol", "SUN")
    sun.energy = 3.75
    sun.color = (1, 0.91, 0.8)
    sun.angle = radians(6)
    sky = bpy.data.objects.new("Sol", sun)
    sc.collection.objects.link(sky)
    sky.rotation_euler = (radians(21), 0, radians(48))
    return ob


def run(out):
    sc, actors = pair(14)
    floor(sc)
    cam = frame(sc)
    report = dict(
        blender=bpy.app.version_string,
        units_per_meter=4 / 1.9,
        fov_y=27,
        pitch=56,
        yaw=8,
        zoom=74,
        dimensions=[1920, 1080],
        clips={},
    )
    pos = V((1.52, -1.52 * tan(radians(8)), 0))
    for label, keys, frames, angles in [
        ("Frente", ("Idle", "Idle_Combat"), (6, 7), (12, -16)),
        ("Corrida", ("Run", "Run_Predator"), (4, 11), (110, 110)),
        ("Costas", ("Idle", "Idle_Combat"), (6, 7), (185, 185)),
        ("Ataque", ("Q_Fire", "AA_Slash_L"), (6, 7), (-37, 39)),
    ]:
        place(sc, actors, angles, keys, frames, (-pos, pos))
        samples = []
        for a, key, f in zip(actors, keys, frames):
            rect = projection(sc, cam, a["meshes"])
            samples.append(
                dict(
                    clip=key,
                    sample=f,
                    rect=rect,
                    height_px=(rect[3] - rect[1]) * 1080,
                    width_px=(rect[2] - rect[0]) * 1920,
                )
            )
        report["clips"][label] = samples
        print("Altura em pixels", label, [round(r["height_px"], 1) for r in samples], flush=True)
        image(sc, out / f"Arena_{label}.png")
    (out / "projecao.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    dest = PROOF / sys.argv[-1]
    dest.mkdir(parents=True, exist_ok=True)
    run(dest)
