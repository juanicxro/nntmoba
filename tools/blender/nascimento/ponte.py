"""O Bridge gera duas bibliotecas independentes sem tocar na cena ativa."""

import sys, runpy, json
from pathlib import Path
import bpy


def create(dest, wolf):
    saved = bpy.context.scene
    before = list(sys.path)
    modules = ("perfil", "corpo", "bracos", "equipamento", "cabeca")
    prior = {k: sys.modules.pop(k) for k in modules if k in sys.modules}
    try:
        study = runpy.run_path(str(Path(__file__).with_name("estudio.py")))
        model = study["construct"](wolf)
        coll = bpy.data.collections.new("Nascimento_" + model.key)
        obs, report = study["geometry"](model, coll)
        report.update(study["inspect"](saved, obs))
        report.update(scale=model.scale(), form=model.key, unchanged=bpy.context.scene == saved)
        for o in obs:
            for slot in o.material_slots:
                mat = slot.material
                mat["pigment"] = mat.name[4:].split(".")[0]
        coll["metrics"] = json.dumps(report)
        assert not any(report[k] for k in ("zero", "boundary", "nonmanifold", "bad_weights", "loose")), (
            report
        )
        bpy.data.libraries.write(str(dest), {coll}, fake_user=True, compress=True)
        print(json.dumps(report))
    finally:
        sys.path[:] = before
        for k in modules:
            sys.modules.pop(k, None)
        sys.modules.update(prior)


if __name__ == "__main__":
    assert bpy.app.background
    target = Path(sys.argv[-1])
    target.mkdir(exist_ok=True, parents=True)
    for wolf in (False, True):
        create(target / ("Worgen.blend" if wolf else "Humano.blend"), wolf)
