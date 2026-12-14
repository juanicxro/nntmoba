"""Validação local, sem carregar o Blender. Rode com python -B verificar.py."""

import sys
import json
import argparse
from io import BytesIO
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
from empacotar import BASE, ASSET, binario, channels, hashfile

EVIDENCE = BASE / "evidence"
FINAL = EVIDENCE / "entrega"
FORMS = {
    "Humano": (
        1.90,
        {"Socket_Belt_Canister": "Canister", "Socket_Muzzle": "Hand.R", "Socket_Weapon_R": "Hand.R"},
        "Idle Run AA_Shoot Q_Charge_Loop Q_Fire W_Throw E_GroundDash R_RoarTransform Death",
    ),
    "Worgen": (
        2.375,
        {"Socket_Claw_R": "Middle.R", "Socket_Claw_L": "Middle.L", "Socket_Chest": "Chest"},
        "Idle_Combat Run_Predator AA_Slash_L AA_Slash_R AA_FlashZigZag Q_Jugular W_Spin360 R_DragLoop R_Slam E_RollRevert Death",
    ),
}


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def maps(data, buf, k):
    expected = channels(k)
    assert len(data["images"]) == 4 and len(data["materials"]) == 1
    for entry in data["images"]:
        raw = binario.image_bytes(data, buf, entry)
        name = entry["name"].removeprefix(f"T_{k}_")
        # PNG compression varies by platform. Compare decoded texels as well as file hashes.
        with Image.open(BytesIO(raw)) as actual, Image.open(BytesIO(expected.pop(name))) as ref:
            assert actual.size == (2048, 2048) and actual.mode == ref.mode
            assert np.array_equal(np.asarray(actual), np.asarray(ref)), entry["name"]
    assert not expected
    assert read(EVIDENCE / "iter_05" / "atlas.json")[k]["uv_degenerate"] == 0
    src = sorted(ASSET.glob(f"T_{k}_*.png"))
    assert len(src) == 5
    for p in src:
        with Image.open(p) as im:
            assert im.size == (2048, 2048) and im.getextrema()
            im.load()


def geometry(data, buf, k):
    assert len(data["skins"]) == 1
    assert len(data["meshes"]) == (3 if k == "Humano" else 2)
    for mesh in data["meshes"]:
        for p in mesh["primitives"]:

            def attr(name):
                v = binario.accessor(data, buf, p["attributes"][name])
                assert np.isfinite(v).all(), name
                return v

            ids = binario.accessor(data, buf, p["indices"]).reshape(-1, 3)
            xyz = attr("POSITION")
            assert ids.max() < len(xyz)
            pos = xyz[ids]
            area = np.linalg.norm(np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0]), axis=1)
            assert area.min() > 1e-12
            assert np.allclose(np.linalg.norm(attr("NORMAL"), axis=1), 1, atol=0.001)
            assert np.allclose(np.linalg.norm(attr("TANGENT")[:, :3], axis=1), 1, atol=0.001)
            uv = attr("TEXCOORD_0")
            assert uv.min() >= 0 and uv.max() <= 1
            assert np.abs(np.linalg.det(np.diff(uv[ids], axis=1))).min() > 1e-13
            assert np.allclose(attr("WEIGHTS_0").sum(1), 1, atol=0.0001)
            assert attr("JOINTS_0").max() < len(data["skins"][0]["joints"])
            assert p["material"] == 0


def inspect(k):
    height, sockets, contract = FORMS[k]
    glb = ASSET / f"nascimento_{k.lower()}.glb"
    rec = read(FINAL / f"{k}_glb.json")
    src = read(FINAL / f"{k}_source.json")
    origin = read(EVIDENCE / "iter_05" / f"{k}.json")
    validator = read(FINAL / f"{k.lower()}_khronos.json")
    rig = read(EVIDENCE / "pose_final" / f"{k}_rig.json")
    ret = read(FINAL / f"{k}_retorno.json")
    bridge = read(FINAL / "bridge_final.json")["forms"][k]
    assert hashfile(glb) == rec["sha256"] == validator["sha256"]
    assert hashfile(BASE / f"nascimento_{k.lower()}.blend") == rec["blend"] == bridge["sha256"]
    assert rec["triangles"] == origin["triangles"] == src["triangles"] == bridge["triangles"]
    assert abs(origin["size"][2] - height) < 1e-5
    assert abs(origin["min"][2]) < 1e-5 and origin["unchanged"]
    assert not any(origin[stat] for stat in ("boundary", "zero", "nonmanifold", "bad_weights", "loose"))
    assert not read(EVIDENCE / "pose_final" / "contatos.json")[k]["isolated"]
    assert bridge["parts"] == src["parts"] == origin["parts"]
    stats = binario.inspect(glb)
    assert {n: rec[n] for n in stats} == stats
    assert stats["sockets"] == src["sockets"] == bridge["sockets"] == sockets
    assert set(src["bones"]) == set(stats["joints"]) and len(stats["joints"]) == 35
    assert stats["max_influences"] <= 4
    assert "tail" not in " ".join(stats["joints"]).lower()
    assert (
        set(contract.split())
        == set(bridge["clips"])
        == set(src["actions"])
        == set(stats["animations"])
        == set(ret)
        == set(rig)
    )
    assert src["fps"] == 24
    data, buf = binario.load(glb)
    geometry(data, buf, k)
    maps(data, buf, k)
    issues = validator["issues"]
    assert not issues["truncated"] and issues["numErrors"] == issues["numWarnings"] == 0
    assert all(m["code"] == "NODE_EMPTY" for m in issues["messages"])
    assert {data["nodes"][int(m["pointer"].split("/")[-1])]["name"] for m in issues["messages"]} == set(
        sockets
    )
    samples = read(EVIDENCE / "clipes" / "poses.json")[k]
    assert {s["clip"] for s in samples} == set(src["actions"])
    for sample in samples:
        assert 0 <= sample["frame"] < src["actions"][sample["clip"]]
        assert (EVIDENCE / "clipes" / sample["file"]).is_file()
    for clip, n in src["actions"].items():
        act = stats["animations"][clip]
        assert (
            act["frames_24"] == list(range(n))
            and act["samples"] == n == len(ret[clip]["frames"]) == rig[clip]["frames"]
        )
        assert act["max_root_translation"] < 1e-6 and not rig[clip]["hits"]
        if clip in ("Idle", "Idle_Combat", "Run", "Run_Predator", "Q_Charge_Loop", "R_DragLoop"):
            assert rig[clip]["loop_error_m"] < 0.0001
            assert rig[clip]["min_hands_z"] > 0.5
        if clip in ("Idle", "Idle_Combat"):
            assert np.max(np.abs(rig[clip]["soles"])) < 0.001
        for frame in ret[clip]["frames"]:
            assert frame["root"] < 1e-6 and frame["min_z"] > -0.0001
            assert frame["delta_m"] < 0.0001 and frame["socket_matrix"] < 0.0001
    worst = max(f["delta_m"] for c in ret.values() for f in c["frames"])
    count = sum(src["actions"].values())
    print(
        f"{k} • {stats['triangles']} triângulos • {len(rig)} clipes • {count} amostras • desvio máximo de {worst * 1000:.5f} mm"
    )
    return count


def video_proof():
    import av

    record = read(FINAL / "quadros.json")
    assert len(record) == 288 and min(s["gap"] for s in record) > 0.05
    for i, sample in enumerate(record):
        assert sample["frame"] == i
        for x0, y0, x1, y1 in sample["boxes"]:
            assert min(x0, y0, 1 - x1, 1 - y1) > 0.05
    with av.open(str(FINAL / "Nascimento.mp4")) as clip:
        stream = clip.streams.video[0]
        assert stream.average_rate == 24
        assert (stream.width, stream.height) == (1440, 900)
        last = None
        count = 0
        for i, frame in enumerate(clip.decode(video=0)):
            assert abs(frame.time - i / 24) < 0.001
            probe = frame.reformat(width=240, height=150, format="gray").to_ndarray()
            assert probe.std() > 18
            if last is not None:
                assert np.abs(probe.astype(float) - last).mean() > 0.003
            last = probe
            count += 1
        assert count == 288
        print(f"Vídeo • {count} quadros em 12 s • 24 fps • 1440 × 900")


def verify_sources():
    assert sum(inspect(k) for k in FORMS) == 471
    duo = read(FINAL / "dupla.json")
    assert duo["total"] == read(FINAL / "bridge_final.json")["frame_end"]
    assert len(duo["markers"]) == 11 and duo["parts"] == 108 and duo["fps"] == 24
    assert all((BASE / lib[2:]).is_file() for lib in duo["libraries"])
    for i, config in enumerate(FORMS.values()):
        assert set(config[2].split()) == {m["clips"][i] for m in duo["markers"]}
    portable = read(FINAL / "portabilidade.json")
    assert (portable["libraries"], portable["images"]) == (2, 10)
    assert len(portable["actors"]) == 2
    for name, records in portable["actors"].items():
        assert len(records) == len(duo["markers"])
        assert min(r["max_motion_m"] for r in records) > 0.002
        key = name.split(" ")[0]
        assert {r["clip"].split(".")[0] for r in records} == set(FORMS[key][2].split())
    record = read(FINAL / "projecao.json")
    assert (record["pitch"], record["fov_y"], record["yaw"], record["zoom"]) == (56, 27, 8, 74)
    for section in record["clips"]:
        with Image.open(FINAL / f"Arena_{section}.png") as proof:
            assert proof.size == (1920, 1080)
            proof.verify()
    print("Blender • duas formas • 11 marcadores • seis encaixes • mapas 2048 × 2048")


def check_manifest():
    root = BASE.parents[2]
    manifest = FINAL / "SHA256SUMS"
    saved = {}
    for line in manifest.read_text(encoding="utf8").splitlines():
        sha, filename = line.split("  ", 1)
        saved[filename] = sha
    files = [
        *BASE.glob("*.blend"),
        *ASSET.glob("*.glb"),
        *ASSET.glob("*.png"),
        *FINAL.glob("*.mp4"),
        *FINAL.glob("*.png"),
        *(EVIDENCE / "clipes").glob("*.png"),
        *(EVIDENCE / "iter_05").glob("*.png"),
    ]
    check = {f.relative_to(root).as_posix(): hashfile(f) for f in files}
    assert saved == check, [n for n, h in check.items() if saved.get(n) != h]
    print(f"Integridade verificada em {len(check)} arquivos binários.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use python -B, sem -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--modelos", action="store_true", help="Conferir modelos e evidências antes de montar o vídeo."
    )
    args = parser.parse_args()
    verify_sources()
    if not args.modelos:
        video_proof()
        check_manifest()
