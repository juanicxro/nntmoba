"""Convert the source GLB into a Unity FBX. Run in Blender from the repo root."""
from pathlib import Path
import json
import struct
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/characters/tigre_na_brasa/tigre_na_brasa.glb"
OUT = ROOT / "game/Assets/NntMoba/Client/Tigre"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/blender/tigre_na_brasa"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tigre_motion import CLIPS, FPS, MotionRig


def textures():
    # Copy the original embedded PNGs without changing transfer curves or packing.
    data = SOURCE.read_bytes()
    length, = struct.unpack_from("<I", data, 12)
    doc = json.loads(data[20:20 + length])
    start = 28 + length
    for img in doc["images"]:
        view = doc["bufferViews"][img["bufferView"]]
        pos = start + view.get("byteOffset", 0)
        assert img["mimeType"] == "image/png"
        (OUT / (img["name"] + ".png")).write_bytes(data[pos:pos + view["byteLength"]])


def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=str(SOURCE), disable_bone_shape=True, merge_vertices=False,
                              import_pack_images=True, import_shading="NORMALS")
    obj = bpy.data.objects["Tigre_Rig"]
    assert len(obj.data.bones) == 59
    tracks = obj.animation_data.nla_tracks
    assert {t.name for t in tracks} == {"Idle_Combat", "Run", "AA1_JabCross"}
    obj.animation_data.action = None
    for track in list(tracks):
        tracks.remove(track)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)
    for bone in obj.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    motion = MotionRig(obj, bpy.data.objects["Tigre_Body"])
    for name in CLIPS:
        motion.bake(name)
    return obj


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    obj = prepare()
    tracks = obj.animation_data.nla_tracks
    # All four source materials sample the same atlases. One slot per mesh in game.
    shared = bpy.data.materials.new("Tigre")
    for mesh in (o for o in bpy.context.scene.objects if o.type == "MESH"):
        mesh.data.materials.clear()
        mesh.data.materials.append(shared)
    for bone in obj.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    for track in tracks:
        track.mute = False
    bpy.context.scene.frame_set(-1)
    bpy.ops.export_scene.fbx(filepath=str(OUT / "Tigre.fbx"), object_types={"ARMATURE", "EMPTY", "MESH"},
                             use_mesh_modifiers=False, add_leaf_bones=False, use_tspace=True,
                             axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_UNITS",
                             bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True,
                             bake_anim_step=1, bake_anim_simplify_factor=0, path_mode="STRIP")
    textures()


if __name__ == "__main__":
    export()
