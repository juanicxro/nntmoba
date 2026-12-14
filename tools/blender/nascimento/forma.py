"""Provas ortográficas e malha do modelo gerado no Bridge."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json, numpy as np
from estudio import PROOF, camera, fresh, image, inspect, light
from superficie import source


def wire(sc, obs):
    mat = bpy.data.materials.new("Inspeção")
    mat.use_nodes = True
    tree = mat.node_tree
    wire = tree.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = True
    wire.inputs["Size"].default_value = 0.7
    color = tree.nodes.new("ShaderNodeMixRGB")
    color.inputs[1].default_value = (0.51, 0.6, 0.62, 1)
    color.inputs[2].default_value = (0.006, 0.011, 0.02, 1)
    tree.links.new(wire.outputs[0], color.inputs[0])
    tree.links.new(color.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(mat)


def render(folder):
    for key in ["Humano", "Worgen"]:
        sc = fresh()
        obs, stats = source(sc, folder, key)
        out = PROOF / folder
        light(sc, 10)
        h = 2.375 if key == "Worgen" else 1.90
        for name, yaw in [("Frente", 0), ("Perfil", -90), ("Costas", 180), ("Wire", -21)]:
            if name == "Wire":
                wire(sc, obs)
            camera(sc, (0, -0.1 if key == "Worgen" else 0, h * 0.5), yaw, 0, h * 1.1, (860, 1152))
            image(sc, out / f"{key}_{name}.png")
        stats.update(inspect(sc, obs))
        vs = np.array([v.co for ob in obs for v in ob.data.vertices])
        stats.update(min=vs.min(0).tolist(), max=vs.max(0).tolist(), size=np.ptp(vs, axis=0).tolist())
        (out / f"{key}.json").write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    render(sys.argv[-1])
