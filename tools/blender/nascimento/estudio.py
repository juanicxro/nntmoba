"""Cenas isoladas. Execute apenas numa instância de Blender em segundo plano."""

from pathlib import Path
import sys, json

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.dont_write_bytecode = True
import bmesh, bpy
from corpo import base
from math import cos, pi, radians, sin
from mathutils import Vector as V
from perfil import Model, geometry

ASSET = BASE.parents[2] / "assets/characters/nascimento"
PROOF = BASE / "evidence"


def construct(wolf):
    m = Model(wolf)
    base(m)
    from bracos import arms
    from cabeca import portrait
    from equipamento import kit

    arms(m)
    portrait(m)
    kit(m)
    return m


def fresh():
    assert bpy.app.background
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1
    sc.render.fps = 24
    return sc


def light(sc, samples=12):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.05
    sc.world = bpy.data.worlds.new("Céu")
    sc.world.use_nodes = True
    env = sc.world.node_tree.nodes["Background"]
    env.inputs[0].default_value = (0.64, 0.72, 0.87, 1)
    env.inputs[1].default_value = 0.56
    devices()
    for name, loc, power, color, size in [
        ("Principal", (-3.5, -4, 5), 510, (1, 0.81, 0.67), 2.8),
        ("Fria", (3, -2.5, 3.5), 305, (0.72, 0.8, 1), 3.5),
        ("Contorno", (1.3, 2.8, 4), 620, (1, 0.72, 0.52), 2.5),
        ("Refletor", (-2.5, 1.5, 3.5), 230, (0.7, 0.77, 1), 2.1),
    ]:
        d = bpy.data.lights.new(name, "AREA")
        d.energy = power
        d.color = color
        d.shape = "DISK"
        d.size = size
        ob = bpy.data.objects.new(name, d)
        sc.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (V((0, 0, 1.12)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    # Horizon-free cove, independent of the turntable azimuth.
    profile = (
        [(6.8, -0.0003)]
        + [(6.8 + 4.7 * sin(i * pi / 32), 4.6997 - 4.7 * cos(i * pi / 32)) for i in range(1, 17)]
        + [(11.5, 16)]
    )
    vs = [(r * cos(i * pi / 48), r * sin(i * pi / 48), z) for r, z in profile for i in range(96)]
    faces = [tuple(range(96))]
    for j in range(len(profile) - 1):
        for i in range(96):
            a = j * 96 + i
            b = j * 96 + (i + 1) % 96
            faces.append((b, a, a + 96, b + 96))
    mesh = bpy.data.meshes.new("Ciclorama")
    mesh.from_pydata(vs, [], faces)
    for f in mesh.polygons:
        f.use_smooth = True
    floor = bpy.data.objects.new("Estúdio", mesh)
    sc.collection.objects.link(floor)
    mat = bpy.data.materials.new("Ardósia")
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.099, 0.118, 0.15, 1)
    p.inputs["Roughness"].default_value = 0.88
    floor.data.materials.append(mat)
    return floor


def devices():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        if any(d.use for d in prefs.devices):
            bpy.context.scene.cycles.device = "GPU"
    except TypeError:
        pass


def camera(sc, at, yaw, pitch, span, dim=(864, 1080), name="Cam_Hero", persp=False):
    cam = sc.objects.get(name)
    if not cam:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        sc.collection.objects.link(cam)
    a = radians(yaw)
    b = radians(pitch)
    d = span * 78 / 24 if persp else 6
    cam.location = V(at) + V((sin(a) * cos(b), -cos(a) * cos(b), sin(b))) * d
    cam.rotation_euler = (V(at) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_start = max(0.01, d - 3.5)
    cam.data.type = "PERSP" if persp else "ORTHO"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.lens = 78
    cam.data.sensor_height = 24
    cam.data.ortho_scale = span
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = dim
    bpy.context.view_layer.update()
    return cam


def image(sc, file):
    sc.render.filepath = str(file)
    bpy.ops.render.render(write_still=True)


def inspect(sc, obs):
    stats = dict(boundary=0, zero=0, loose=0, nonmanifold=0, bad_weights=0, quads=0)
    for o in obs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        stats["boundary"] += sum(e.is_boundary for e in bm.edges)
        stats["nonmanifold"] += sum(not e.is_manifold for e in bm.edges)
        stats["loose"] += sum(not v.link_faces for v in bm.verts)
        stats["zero"] += sum(f.calc_area() < 1e-12 for f in bm.faces)
        stats["quads"] += sum(len(f.verts) == 4 for f in bm.faces)
        stats["bad_weights"] += sum(
            abs(sum(g.weight for g in v.groups) - 1) > 1e-4 for v in o.data.vertices
        )
        bm.free()
    return stats


def preview(out, wolf, views):
    sc = fresh()
    m = construct(wolf)
    coll = bpy.data.collections.new(m.key)
    sc.collection.children.link(coll)
    obs, stats = geometry(m, coll)
    stats.update(inspect(sc, obs))
    print("MEDIDAS", m.key, stats, flush=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / (m.key + ".json")).write_text(json.dumps(stats, indent=2))
    light(sc, 7)
    h = 2.375 if wolf else 1.9
    for view in views:
        if view == "face":
            camera(
                sc,
                (0, -0.34 if wolf else -0.035, h * 0.888),
                -10,
                5,
                h * (0.34 if wolf else 0.27),
                (840, 840),
            )
        elif view == "perfil":
            camera(
                sc,
                (0, -0.28 if wolf else -0.02, h * 0.866),
                -82,
                0,
                h * (0.41 if wolf else 0.34),
                (850, 850),
            )
        elif view == "moba":
            camera(sc, (0, -0.1, h * 0.52), 16, 56, 2.23, (760, 760), persp=True)
        else:
            yaw, pitch = {
                "front": (0, 0),
                "back": (180, 0),
                "side": (-90, 0),
                "hero": (-33, 8),
                "left": (33, 6),
            }[view]
            camera(sc, (0, -0.07 if wolf else 0, h * 0.494), yaw, pitch, h * 1.1, (800, 1040))
        image(sc, out / (m.key + "_" + view + ".png"))


if __name__ == "__main__":
    folder, who, *views = sys.argv[sys.argv.index("--") + 1 :]
    for form in (False, True):
        if who == "both" or (who == "wolf") == form:
            preview(PROOF / folder, form, views)
