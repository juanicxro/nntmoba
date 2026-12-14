"""Export both published GLBs from Blender with their existing NLA clips and sockets."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/characters/nascimento"
OUT = ROOT / "game/Assets/NntMoba/Client/Nascimento"
sys.path.insert(0, str(ROOT / "tools/blender/tigre_na_brasa"))
from binario import image_bytes, load


def export(key):
    path = SOURCE / f"nascimento_{key.lower()}.glb"
    doc, buf = load(path)
    for image in doc["images"]:
        (OUT / (image["name"] + ".png")).write_bytes(image_bytes(doc, buf, image))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    bpy.ops.import_scene.gltf(filepath=str(path), disable_bone_shape=True, merge_vertices=False,
                              import_pack_images=True, import_shading="NORMALS")
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    assert len(rig.data.bones) == 35
    assert sum(o.name.startswith("Socket_") for o in scene.objects) == 3
    tracks = rig.animation_data.nla_tracks
    rig.animation_data.action = None
    assert {t.name for t in tracks} == {a["name"] for a in doc["animations"]}
    material = bpy.data.materials.new(key)
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.data.materials.clear()
            obj.data.materials.append(material)
    for track in tracks:
        track.mute = False
        track.strips[0].extrapolation = "NOTHING"
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_set(-1)
    flags = dict(use_mesh_modifiers=False, add_leaf_bones=False, use_tspace=True,
                 axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_UNITS", path_mode="STRIP")
    bpy.ops.export_scene.fbx(filepath=str(OUT / (key + ".fbx")), object_types={"ARMATURE", "EMPTY", "MESH"},
                             bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True,
                             bake_anim_step=1, bake_anim_simplify_factor=0, **flags)

    if key == "Humano":
        # The zone uses the exact same UVs and material as the prop on the belt.
        prop = bpy.data.objects["Humano_Canister"]
        mesh = prop.data.copy()
        # The attachment bone is transverse. Align the long axis of the actual
        # mesh with +Z, then set its origin at the center of the base.
        coords = np.array([v.co for v in mesh.vertices])
        axis = Vector(np.linalg.eigh(np.cov(coords.T))[1][:, -1])
        if axis.z < 0:
            axis.negate()
        rotate = axis.rotation_difference(Vector((0, 0, 1)))
        pts = np.array([rotate @ v.co for v in mesh.vertices])
        lo, hi = pts.min(0), pts.max(0)
        assert (hi-lo)[2] > 1.8 * max((hi-lo)[:2])
        anchor = (lo+hi) * 0.5
        anchor[2] = lo[2]
        for v, p in zip(mesh.vertices, pts):
            v.co = p - anchor
        mesh.update()
        unit = bpy.data.objects.new("Brecha", mesh)
        scene.collection.objects.link(unit)
        bpy.ops.object.select_all(action="DESELECT")
        unit.select_set(True)
        bpy.context.view_layer.objects.active = unit
        bpy.ops.export_scene.fbx(filepath=str(OUT / "Brecha.fbx"), use_selection=True,
                                 object_types={"MESH"}, bake_anim=False, **flags)


if __name__ == "__main__":
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for form in ("Humano", "Worgen"):
        export(form)
