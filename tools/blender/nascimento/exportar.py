"""Preserva o .blend por peça e consolida somente a cópia para glTF."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh, bpy, json
from estudio import BASE, PROOF, camera
from mathutils import Vector as V
from movimento import HUMAN, WOLF, pose
from provas import prepare


def select(obs, active):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = active


def display(sc, a):
    w = a.w
    h = 2.375 if w else 1.9
    camera(sc, (0, -0.1, h * 0.49), 8, 56, 10.5, (1920, 1080), "Cam_MOBA_56", True)
    camera(sc, (0, -0.11, h * 0.48), -25, 9, h * 1.13, (1280, 1600), "Cam_Hero", True)
    sc.render.filepath = "//evidence/previa/"
    sc.cycles.samples = 24
    for ob in sc.objects:
        if ob.name == "Estúdio" or ob.type in ("LIGHT", "CAMERA"):
            ob.hide_set(True)
    for area in bpy.context.screen.areas:
        if area.type != "VIEW_3D":
            continue
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.shading.type = "SOLID"
        sp.shading.color_type = "TEXTURE"
        sp.shading.show_cavity = True
        sp.shading.cavity_type = "WORLD"
        sp.region_3d.view_distance = h * 1.62
        sp.region_3d.view_location = (0, -0.12, h * 0.47)
        sp.region_3d.view_rotation = V((0.44, 1, -0.2)).to_track_quat("-Z", "Y")
    select([a.rig], a.rig)


def export(folder, scratch, proof, w):
    sc, a = prepare(w, folder)
    key = a.m.key
    clips = WOLF if w else HUMAN
    a.animate(clips, pose)
    display(sc, a)
    sc.render.fps = 24
    sc["model_reference"] = "Nascimento • A forma Worgen não tem cauda."
    sc["preview"] = "NLA • mantenha uma faixa por vez. Cada ação é in-place, a 24 fps."
    summary = {
        "rig": a.rig.name,
        "bones": list(a.rig.data.bones.keys()),
        "parts": len(a.obs),
        "actions": {t.name: int(t.strips[0].frame_end) for t in a.rig.animation_data.nla_tracks},
        "sockets": {o.name: o.parent_bone for o in a.sockets},
        "fps": 24,
        "scale": a.k,
        "triangles": sum(len(p.vertices) - 2 for o in a.obs for p in o.data.polygons),
    }
    print("SOURCE", key, summary, flush=True)
    assert summary["actions"] == {k: n + 1 for k, n in clips.items()}
    bpy.context.preferences.filepaths.save_version = 0
    scene_path = BASE / f"nascimento_{key.lower()}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path), compress=True, relative_remap=True)
    a.rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    # Preserve props as submeshes for hiding or swapping during animation.
    props = [ob for ob in a.obs if ob["part"].startswith(("Relíquia", "Cilindro"))]
    body = [ob for ob in a.obs if ob not in props]
    select(body, body[0])
    bpy.ops.object.join()
    main = bpy.context.object
    main.name = main.data.name = key + "_Body"
    for ob in props:
        tag = "Canister" if ob["part"].startswith("Cilindro") else "HandCannon"
        ob.name = ob.data.name = key + "_" + tag
    for ob in [main, *props]:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="SHORT_EDGE", ngon_method="BEAUTY")
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
    select([main, *props, a.rig, *a.sockets], a.rig)
    for tr in a.rig.animation_data.nla_tracks:
        tr.mute = False
    a.rig.data.pose_position = "POSE"
    options = dict(
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_def_bones=True,
        export_skins=True,
        export_influence_nb=4,
        export_all_influences=False,
        export_leaf_bone=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_anim_slide_to_zero=True,
        export_frame_range=False,
        export_force_sampling=True,
        export_frame_step=1,
        export_optimize_animation_size=False,
        export_rest_position_armature=True,
        export_apply=False,
        export_materials="PLACEHOLDER",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_cameras=False,
        export_lights=False,
    )
    raw = scratch / (key + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(raw), **options)
    (proof / f"{key}_source.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf8"
    )


if __name__ == "__main__":
    folder, temp, trial = sys.argv[sys.argv.index("--") + 1 :]
    proof = PROOF / trial
    proof.mkdir(parents=True, exist_ok=True)
    for w in (False, True):
        export(folder, Path(temp), proof, w)
