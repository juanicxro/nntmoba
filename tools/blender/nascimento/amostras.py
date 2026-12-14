"""Um quadro escolhido de cada ação, diretamente do arquivo GLB publicado."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json, numpy as np
from estudio import PROOF, camera, fresh, image, light
from movimento import HUMAN, WOLF
from retorno import activate, points, read_glb
from vitrine import projection


def sample_poses(out):
    out.mkdir(exist_ok=True, parents=True)
    report = {}
    for key, clips, peaks in [
        ("Humano", HUMAN, [0.17, 0.64, 0.30, 0.48, 0.36, 0.58, 0.38, 0.84, 1.0]),
        ("Worgen", WOLF, [0.17, 0.69, 0.48, 0.48, 0.53, 0.46, 0.47, 0.35, 0.58, 0.49, 1.0]),
    ]:
        sc = fresh()
        light(sc, 7)
        sc.render.use_persistent_data = True
        a = read_glb(sc, key)
        assert len(clips) == len(peaks)
        report[key] = []
        for i, (name, t) in enumerate(zip(clips, peaks)):
            lo, hi = activate(a, name)
            f = round(lo + (hi - lo) * t)
            sc.frame_set(f)
            bpy.context.view_layer.update()
            xyz = points(a["meshes"])
            w = key == "Worgen"
            yaw = 27 if w else -33
            if name.endswith("_R") or name == "Q_Jugular":
                yaw = -29
            if name in ("W_Throw", "E_RollRevert", "Run_Predator"):
                yaw = 54
            pitch = 28 if name in ("Death", "E_RollRevert", "W_Spin360") else 12
            center = (xyz.min(0) + xyz.max(0)) * 0.5
            size = max(1.98, np.ptp(xyz, axis=0).max()) * 1.12
            for _ in range(8):
                cam = camera(sc, center, yaw, pitch, size, (640, 640), persp=True)
                box = projection(sc, cam, a["meshes"])
                if min(box[0], box[1], 1 - box[2], 1 - box[3]) > 0.054:
                    break
                size *= 1.055
            assert min(box[0], box[1], 1 - box[2], 1 - box[3]) > 0.04, box
            filename = f"{key}_{i:02d}_{name}.png"
            image(sc, out / filename)
            report[key].append(dict(clip=name, frame=f, rect=box, file=filename))
    (out / "poses.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    sample_poses(PROOF / sys.argv[-1])
