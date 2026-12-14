"""Conferência pelo Blender Bridge. Acrescenta a cena de revisão em memória."""

from pathlib import Path
import bpy, hashlib, json
from mathutils import Vector

BASE = Path(__file__).resolve().parent


def review():
    previous = bpy.context.scene
    before = set(previous.objects)
    name = "Nascimento • Dupla"
    path = BASE / "nascimento_dupla.blend"
    # Do not edit or replace pre-existing scenes.
    scene = next((s for s in bpy.data.scenes if s.get("nascimento_prova") == str(path)), None)
    if not scene:
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            assert name in src.scenes
            dst.scenes = [name]
        scene = dst.scenes[0]
        scene["nascimento_prova"] = str(path)
    report = dict(
        blender=bpy.app.version_string,
        frame_end=scene.frame_end,
        markers=len(scene.timeline_markers),
        forms={},
    )
    for key in ("Humano", "Worgen"):
        src = BASE / f"nascimento_{key.lower()}.blend"
        record = json.loads((BASE / "evidence/entrega" / f"{key}_glb.json").read_text(encoding="utf8"))
        assert hashlib.sha256(src.read_bytes()).hexdigest() == record["blend"]
        arm = next(o for o in scene.objects if o.type == "ARMATURE" and o.name.startswith(key))
        parts = [o for o in scene.objects if o.parent == arm and o.type == "MESH"]
        triangles = sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons)
        sockets = {
            o.name.split(".")[0]: o.parent_bone
            for o in scene.objects
            if o.parent == arm and o.type == "EMPTY"
        }
        assert triangles == record["triangles"] and sockets == record["sockets"]
        assert set(arm.data.bones.keys()) == set(record["joints"])
        mats = {m for ob in parts for m in ob.data.materials}
        images = {node.image for m in mats for node in m.node_tree.nodes if node.type == "TEX_IMAGE"}
        assert len(images) == 5 and len(mats) == 1
        for im in images:
            assert im.packed_file and list(im.size) == [2048, 2048]
            published = (
                BASE.parents[2]
                / "assets/characters/nascimento"
                / Path(bpy.path.abspath(im.filepath, library=im.library)).name
            )
            assert (
                hashlib.sha256(im.packed_file.data).digest()
                == hashlib.sha256(published.read_bytes()).digest()
            )
        clips = sorted({s.name.split(".")[0] for s in arm.animation_data.nla_tracks[0].strips})
        assert clips == sorted(record["animations"])
        report["forms"][key] = dict(
            parts=len(parts),
            triangles=triangles,
            sockets=sockets,
            bones=len(arm.data.bones),
            clips=clips,
            packed_images=len(images),
            sha256=record["blend"],
        )
    window = bpy.context.window
    if not window and bpy.context.window_manager.windows:
        window = bpy.context.window_manager.windows[0]
    if window and (
        previous == scene
        or (
            not bpy.data.filepath
            and previous.name == "Scene"
            and {o.name for o in before} == {"Camera", "Cube", "Light"}
        )
    ):
        window.scene = scene
        scene.frame_set(7)
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            space.shading.color_type = "TEXTURE"
            space.shading.light = "STUDIO"
            space.shading.show_cavity = True
            space.shading.cavity_type = "WORLD"
            space.region_3d.view_perspective = "ORTHO"
            space.region_3d.view_rotation = Vector((0, 1, -0.14)).to_track_quat("-Z", "Y")
            space.region_3d.view_location = (0, -0.10, 1.12)
            space.region_3d.view_distance = 4.16
            area.tag_redraw()
    report["focus"] = bool(window and window.scene == scene)
    report["previous_untouched"] = set(previous.objects) == before
    assert report["previous_untouched"]
    print("NAS_AUDIT " + json.dumps(report, ensure_ascii=True))
