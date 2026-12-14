"""Mesa de revisão nativa. As malhas, imagens e ações apontam para os dois .blend."""

import sys
from math import radians
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, json
from mathutils import Vector as V
from estudio import BASE, PROOF, camera, fresh, light

# Rótulo, ação humana, ação Worgen, repetições, intervalo de leitura.
SECTIONS = [
    ("Guarda", "Idle", "Idle_Combat", 1, 0),
    ("Corrida", "Run", "Run_Predator", 4, 0),
    ("Ataque I", "AA_Shoot", "AA_Slash_L", 1, 5),
    ("Ataque II", "AA_Shoot", "AA_Slash_R", 1, 5),
    ("Concentração e giro", "Q_Charge_Loop", "W_Spin360", 1, 4),
    ("Disparo e rasgo", "Q_Fire", "Q_Jugular", 1, 5),
    ("Lançamento e lampejo", "W_Throw", "AA_FlashZigZag", 1, 6),
    ("Troca de postura", "E_GroundDash", "E_RollRevert", 1, 6),
    ("Arranque", "R_RoarTransform", "R_DragLoop", 1, 2),
    ("Impacto", "Idle", "R_Slam", 1, 0),
    ("Queda", "Death", "Death", 1, 15),
]


def add_rig(sc, key, x, zrot):
    # Link the immutable resources. Only the objects and NLA assembly are local.
    path = BASE / f"nascimento_{key.lower()}.blend"
    with bpy.data.libraries.load(str(path), link=True) as (src, dst):
        dst.objects = list(src.objects)
    source = next(o for o in dst.objects if o.type == "ARMATURE")
    actions = {t.name: t.strips[0].action for t in source.animation_data.nla_tracks}
    col = bpy.data.collections.new(key)
    sc.collection.children.link(col)
    actor = source.copy()
    actor.animation_data_clear()
    actor.animation_data_create()
    actor.name = key + " • estudo"
    col.objects.link(actor)
    actor.location.x = x
    actor.rotation_euler.z = radians(zrot)
    for ob in dst.objects:
        if not (ob.get("part") or ob.name.startswith("Socket_")):
            continue
        assert ob.parent == source
        part = ob.copy()
        part.parent = actor
        for mod in part.modifiers:
            if mod.type == "ARMATURE":
                mod.object = actor
        col.objects.link(part)
    track = actor.animation_data.nla_tracks.new()
    track.name = "Revisão • " + key
    return track, actions


def viewport(screen):
    for area in screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        space.overlay.show_overlays = False
        space.shading.type = "SOLID"
        space.shading.color_type = "TEXTURE"
        space.shading.light = "STUDIO"
        space.shading.studio_light = "paint.sl"
        space.shading.show_cavity = False
        space.shading.cavity_type = "WORLD"
        space.shading.show_specular_highlight = True
        space.region_3d.view_perspective = "ORTHO"
        space.region_3d.view_rotation = V((0, 1, -0.14)).to_track_quat("-Z", "Y")
        space.region_3d.view_location = (0, -0.10, 1.12)
        space.region_3d.view_distance = 3.90


def build():
    sc = fresh()
    sc.name = "Nascimento • Dupla"
    sc["nota"] = "Cena de revisão • os dois modelos continuam editáveis nos .blend ao lado."
    sc["tempo"] = "24 fps • marcadores na linha do tempo. Intervalos próprios para inspeção."
    sc.render.fps = 24
    actors = [add_rig(sc, "Humano", -1.14, 20), add_rig(sc, "Worgen", 1.06, -15)]
    markers = []
    frame = 1
    for i, (label, h, w, repeats, pause) in enumerate(SECTIONS, 1):
        name = f"{i:02} • {label}"
        sc.timeline_markers.new(name, frame=frame)
        end = frame
        for (track, actions), clip in zip(actors, (h, w)):
            strip = track.strips.new(clip, frame, actions[clip])
            strip.name = clip
            strip.repeat = repeats
            strip.extrapolation = "HOLD_FORWARD"
            strip.blend_type = "REPLACE"
            end = max(end, round(strip.frame_end))
        markers.append(dict(section=name, frame=frame, end=end, clips=[h, w]))
        frame = end + pause + 1
    sc.frame_start = 1
    sc.frame_end = frame - 1
    sc.frame_set(7)
    light(sc, 20)
    camera(sc, (0, -0.08, 1.03), 0, 56, 3.09, (1760, 990), "Leitura_56", True)
    camera(sc, (0, -0.08, 1.10), 0, 8, 3.05, (1760, 990), "Comparar", True)
    for ob in sc.objects:
        if ob.name == "Estúdio" or ob.type in {"CAMERA", "LIGHT"}:
            ob.hide_set(True)
    viewport(bpy.context.screen)
    sc.render.filepath = "//evidence/previa/"
    bpy.context.preferences.filepaths.save_version = 0
    dst = BASE / "nascimento_dupla.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=True)
    # All linked paths must resolve relative to the assembly after moving the folder.
    for lib in bpy.data.libraries:
        lib.filepath = bpy.path.relpath(lib.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dst), load_ui=False)
    sc = bpy.context.scene
    libs = [lib.filepath for lib in bpy.data.libraries]
    assert sorted(libs) == ["//nascimento_humano.blend", "//nascimento_worgen.blend"], libs
    meshes = [o for o in sc.objects if o.get("part")]
    actors = [o for o in sc.objects if o.type == "ARMATURE"]
    assert len(meshes) == 108 and len(actors) == 2
    assert all(len(o.animation_data.nla_tracks[0].strips) == len(SECTIONS) for o in actors)
    for o in meshes:
        assert o.parent in actors and o.data.library and not o.data.is_missing
        assert o.modifiers[0].object == o.parent
    for m in markers:
        for f in [m["frame"], (m["frame"] + m["end"]) // 2, m["end"]]:
            sc.frame_set(f)
            bpy.context.view_layer.update()
            for actor in actors:
                assert (actor.pose.bones["Root"].head).length < 1e-5
    print("CONFERIDO", libs, len(meshes), len(actors), sc.frame_end)
    (PROOF / "entrega" / "dupla.json").write_text(
        json.dumps(
            dict(
                libraries=libs, parts=len(meshes), fps=sc.render.fps, total=sc.frame_end, markers=markers
            ),
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf8",
    )


def portability():
    """Copy only the three scenes and check all animation strips away from the project."""
    import shutil
    import tempfile

    assert bpy.app.background
    with tempfile.TemporaryDirectory(prefix="Nascimento-") as folder:
        folder = Path(folder)
        for k in ("dupla", "humano", "worgen"):
            src = BASE / f"nascimento_{k}.blend"
            shutil.copyfile(src, folder / src.name)
        bpy.ops.wm.open_mainfile(filepath=str(folder / "nascimento_dupla.blend"), load_ui=True)
        sc = bpy.context.scene
        for lib in bpy.data.libraries:
            assert Path(bpy.path.abspath(lib.filepath)).parent.resolve() == folder.resolve()
            assert not lib.is_missing
        assert len(bpy.data.libraries) == 2
        mats = {o.material_slots[0].material for o in sc.objects if o.get("part")}
        images = {n.image for m in mats for n in m.node_tree.nodes if n.type == "TEX_IMAGE"}
        assert len(images) == 10 and all(i.packed_file and list(i.size) == [2048, 2048] for i in images)
        actors = [o for o in sc.objects if o.type == "ARMATURE"]
        assert len(actors) == 2
        records = {}
        for actor in actors:
            records[actor.name] = []
            for strip in actor.animation_data.nla_tracks[0].strips:
                start, end = round(strip.frame_start), round(strip.frame_end)
                assert strip.action and strip.action_slot and not strip.action.is_missing
                span = 0.0
                for f in range(start, end + 1):
                    sc.frame_set(f)
                    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
                    sample = [bone.head.copy() for bone in evaluated.pose.bones]
                    if f == start:
                        initial = sample
                    span = max(span, max((x - y).length for x, y in zip(sample, initial)))
                assert span > 0.002, (actor.name, strip.name, span)
                records[actor.name].append(dict(clip=strip.name, max_motion_m=span))
        result = dict(libraries=len(bpy.data.libraries), images=len(images), actors=records)
        print("PORTABLE", len(images), len(actors), [len(r) for r in records.values()])
        (PROOF / "entrega" / "portabilidade.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf8"
        )
        bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    if "--" not in sys.argv or sys.argv[-1] != "portabilidade":
        build()
    portability()
