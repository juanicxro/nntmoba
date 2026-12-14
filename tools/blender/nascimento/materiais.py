"""Um material PBR por forma. Mapas empacotados para distribuição."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from estudio import ASSET, PROOF, camera, fresh, image, light
from superficie import source


def shader(obs, key, folder=ASSET):
    mat = bpy.data.materials.new("Nascimento_" + key)
    mat.use_nodes = True
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    p.location = (200, 320)
    tree.nodes["Material Output"].location = (550, 320)

    def tex(k, px, py):
        f = folder / f"T_{key}_{k}.png"
        im = bpy.data.images.load(str(f), check_existing=False)
        if k != "Albedo":
            im.colorspace_settings.name = "Non-Color"
        im.pack()
        n = tree.nodes.new("ShaderNodeTexImage")
        n.location = (px, py)
        n.image = im
        n.label = k
        return n

    albedo = tex("Albedo", -230, 670)
    tree.links.new(albedo.outputs[0], p.inputs["Base Color"])
    for k, y in [("Metallic", 370), ("Roughness", 72)]:
        tree.links.new(tex(k, -230, y).outputs[0], p.inputs[k])
    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.location = (-60, -235)
    tree.links.new(tex("Normal", -431, -243).outputs[0], normal.inputs["Color"])
    tree.links.new(normal.outputs[0], p.inputs["Normal"])
    emit = tex("EmissiveMask", -431, -567)
    col = tree.nodes.new("ShaderNodeMixRGB")
    col.blend_type = "MULTIPLY"
    col.inputs[0].default_value = 1.0
    col.inputs[2].default_value = (1, 0.014, 0.003, 1)
    col.location = (-73, -580)
    tree.links.new(emit.outputs[0], col.inputs[1])
    tree.links.new(col.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 2.2
    tree.nodes.active = albedo
    for ob in obs:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    return mat


def inspect_model(sc, out, key):
    w = key == "Worgen"
    h = 2.375 if w else 1.90
    for view in ["Rosto", "Retrato", "Costas", "Moba"]:
        if view == "Rosto":
            camera(
                sc, (0, -0.39 if w else -0.05, h * 0.876), -18, 7, h * (0.363 if w else 0.306), (940, 940)
            )
        elif view == "Retrato":
            camera(
                sc, (0, -0.098 if w else -0.035, h * 0.498), -24, 7, h * 1.145, (980, 1260), persp=True
            )
        elif view == "Costas":
            camera(sc, (0, -0.04, h * 0.50), 162, 6, h * 1.12, (828, 1080))
        else:
            camera(
                sc,
                (0, -0.1 if w else 0, h * 0.52),
                8,
                56,
                2.34,
                (900, 900),
                name="Cam_MOBA_56",
                persp=True,
            )
        image(sc, out / (key + "_" + view + ".png"))


if __name__ == "__main__":
    source_dir, target, *folder = sys.argv[sys.argv.index("--") + 1 :]
    out = PROOF / target
    out.mkdir(parents=True, exist_ok=True)
    for key in ("Humano", "Worgen"):
        sc = fresh()
        obs, stats = source(sc, source_dir, key)
        light(sc, 14)
        shader(obs, key, Path(folder[0]) if folder else ASSET)
        inspect_model(sc, out, key)
