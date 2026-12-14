"""Reutiliza os leitores GLB e a normalização da hierarquia do Tigre."""

from pathlib import Path
import sys, json, hashlib
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "tigre_na_brasa"))
sys.dont_write_bytecode = True
import binario
from look_pack import isolate_skin, png

ASSET = BASE.parents[2] / "assets/characters/nascimento"


def hashfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def channels(k):
    def im(name):
        return ASSET / ("T_" + k + "_" + name + ".png")

    mask, rough, metal = [
        np.asarray(Image.open(im(tag))) for tag in ["EmissiveMask", "Roughness", "Metallic"]
    ]
    arm = np.stack([mask, rough, metal], axis=-1)
    emission = (
        (srgb(mask[:, :, None].astype(np.float32) / 255 * [1, 0.014, 0.003]) * 255)
        .round()
        .astype(np.uint8)
    )
    return dict(
        Albedo=im("Albedo").read_bytes(),
        Normal=im("Normal").read_bytes(),
        MaskRoughnessMetallic=png(arm),
        Emissive=png(emission),
    )


def package(scratch, out, k):
    raw = scratch / (k + ".glb")
    d, buf = binario.load(raw)
    isolate_skin(d)
    assert not d.get("images")
    d["images"] = []
    for tag, data in channels(k).items():
        buf += bytes(-len(buf) % 4)
        d["bufferViews"].append(dict(buffer=0, byteOffset=len(buf), byteLength=len(data)))
        d["images"].append(
            dict(name="T_" + k + "_" + tag, mimeType="image/png", bufferView=len(d["bufferViews"]) - 1)
        )
        buf += data
    d["buffers"][0]["byteLength"] = len(buf)
    d["samplers"] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    d["textures"] = [dict(name=im["name"], sampler=0, source=i) for i, im in enumerate(d["images"])]
    d["materials"] = [
        dict(
            name="Nascimento_" + k,
            normalTexture={"index": 1},
            emissiveTexture={"index": 3},
            emissiveFactor=[1, 1, 1],
            extensions={"KHR_materials_emissive_strength": {"emissiveStrength": 2.2}},
            pbrMetallicRoughness=dict(
                baseColorTexture={"index": 0}, metallicRoughnessTexture={"index": 2}
            ),
        )
    ]
    d["extensionsUsed"] = list(
        dict.fromkeys(d.get("extensionsUsed", []) + ["KHR_materials_emissive_strength"])
    )
    for mesh in d["meshes"]:
        for p in mesh["primitives"]:
            assert "TEXCOORD_0" in p["attributes"]
            p["material"] = 0
    path = ASSET / f"nascimento_{k.lower()}.glb"
    # Write into a new temporary file. Publish only after structural checks.
    import tempfile

    with tempfile.TemporaryDirectory(dir=ASSET) as tmp:
        test = Path(tmp) / path.name
        binario.save(test, d, buf)
        stats = binario.inspect(test)
        src = json.loads((out / f"{k}_source.json").read_text(encoding="utf8"))
        assert stats["sockets"] == src["sockets"], stats["sockets"]
        assert stats["triangles"] == src["triangles"]
        assert stats["skin_count"] == 1 and stats["max_influences"] <= 4
        for name, frames in src["actions"].items():
            assert stats["animations"][name]["samples"] == frames
        test.replace(path)
    stats["sha256"] = hashfile(path)
    stats["blend"] = hashfile(BASE / f"nascimento_{k.lower()}.blend")
    print(k, stats["triangles"], stats["sockets"], list(stats["animations"]))
    (out / f"{k}_glb.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    for k in ("Humano", "Worgen"):
        package(Path(sys.argv[1]), BASE / "evidence" / sys.argv[2], k)
