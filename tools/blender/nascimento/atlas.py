"""Pintura em coordenadas da forma e geração de cinco mapas por personagem."""

from pathlib import Path
import sys, json
import numpy as np
from PIL import Image
from numpy import sin, cos, clip, abs

BASE = Path(__file__).resolve().parent
DEST = BASE.parents[2] / "assets/characters/nascimento"
N = 2048


def raster(uv, attrs, ids):
    """Evaluate at pixel centers. Assign shared edges only once."""
    px = uv * N - 0.5
    dst = np.full((N, N), -1, dtype=np.int32)
    vals = np.zeros((N, N, 8), np.float32)
    invalid = 0
    areas = []
    for offset in range(0, len(uv), 350):
        ps = px[offset : offset + 350]
        lo = np.ceil(ps.min(axis=1)).astype(int)
        size = np.floor(ps.max(axis=1)).astype(int) + 1 - lo
        count = np.prod(size, axis=1)
        t = np.repeat(np.arange(len(ps)), count)
        flat = np.arange(len(t)) - np.repeat(count.cumsum() - count, count)
        x = lo[t, 0] + flat % size[t, 0]
        y = lo[t, 1] + flat // size[t, 0]
        (x0, y0), (x1, y1), (x2, y2) = ps.transpose(1, 2, 0)
        dx = x1 - x0
        dy = y1 - y0
        ex = x2 - x0
        ey = y2 - y0
        det = dx * ey - dy * ex
        areas.extend(abs(det) * 0.5)
        invalid += int((abs(det) < 1e-9).sum())
        den = np.where(abs(det) < 1e-9, 1.0, det)
        dxp = x - x0[t]
        dyp = y - y0[t]
        u = (dxp * ey[t] - dyp * ex[t]) / den[t]
        v = (dx[t] * dyp - dy[t] * dxp) / den[t]
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001) & (abs(det[t]) >= 1e-9)
        u = u[inside]
        v = v[inside]
        x = x[inside]
        y = y[inside]
        ix = t[inside] + offset
        dst[y, x] = ix
        vals[y, x] = (
            attrs[ix, 0] * (1 - u - v)[:, None] + attrs[ix, 1] * u[:, None] + attrs[ix, 2] * v[:, None]
        )
    print("Degenerate UV", invalid, "triangles < 0.5px²", int((np.array(areas) < 0.5).sum()), flush=True)
    mask = dst >= 0
    return vals[mask], ids[dst[mask]], mask, invalid


def soft(v):
    v = clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def pattern(x, y, z):
    return (
        0.57 * sin(x + 0.56 * sin(y * 2.07 + z * 1.63)) * cos(y - z * 0.7)
        + 0.38 * sin(z * 1.8 + x * 0.83) * cos(x * 1.4 + z + y * 0.57)
        + 0.23 * cos(y * 2.24 + z * 0.56 + x * 0.8)
    )


def pigment(fields, indices, tags, names, palette, wolf):
    x, y, z, nx, ny, nz, occ, edge = fields.T
    pal = palette[indices[:, 0]]
    color = pal[:, :3].copy()
    rough = pal[:, 3].copy()
    metal = pal[:, 4].copy()
    emiss = pal[:, 5].copy()

    def select(ks):
        return np.isin(indices[:, 0], [i for i, k in enumerate(tags) if k in ks.split()])

    def region(*prefixes):
        return np.isin(indices[:, 1], [i for i, k in enumerate(names) if k.startswith(prefixes)])

    hair = select("grafite pelo manto fumaca cinza gelo neve claro")
    skin = select("pele nariz marca")
    cloth = select("camuflagem")
    canvas = select("tatico nylon dobra carmim rubro vinho")
    hide = select("couro marrom borracha")
    eye = select("iris pupila olho brasa luz")
    bone = select("osso marfim")
    metalwork = metal > 0.3
    noise = np.random.default_rng(7109).standard_normal(len(x), dtype=np.float32)
    broad = pattern(x * 0.24, y * 0.18, z * 0.29)
    speck = pattern(x * 1.7, y * 1.4, z * 1.49)
    scratches = sin(x * 3 + y * 3.1 - z * 1.84 + speck * 0.75 + broad)
    grit = noise * 0.018 + 0.041 * speck
    # Coordinated value structure: warmer upturned surfaces, cool shadows.
    tone = 0.84 + 0.17 * soft(z / 183) + 0.12 * nz + 0.045 * broad - 0.49 * occ
    tone += clip(edge * 1.63, 0, 0.22)
    tone[skin] = 0.92 + 0.069 * nz[skin] - 0.38 * occ[skin] + 0.034 * broad[skin]
    tone[eye] = 1.0
    color[:] *= tone[:, None]
    color[:, 0] *= 1 - 0.14 * occ
    color[:, 2] *= 1 + 0.06 * occ
    bump = (grit * 0.23).astype(np.float32)
    if skin.any():
        # Warmth in ears, temples, cheeks and knuckles.
        flush = np.exp(-(((z - 182) * 0.36) ** 2) - ((abs(x) - 6) * 0.29) ** 2) + np.exp(
            -(((z - 130) * 0.18) ** 2)
        )
        color[skin, 1:] *= 1 - 0.16 * flush[skin, None]
        color[skin, 0] += 4 * speck[skin]
        color[skin] *= 0.85
    # Broken-edged three tone camouflage. Smaller zones follow the drape at joints.
    field = (
        pattern(x * 0.32 + speck * 0.09, y * 0.34, z * 0.41)
        + 0.25 * pattern(x * 0.67, y * 0.7, z * 0.9)
        + 0.071 * speck
    )
    movement = sin(z * 0.9 + x * 0.34 + 1.46 * broad + 0.43 * y)
    crease = soft((movement - 0.45) * 2) * (
        0.13 + 0.17 * soft(1 - abs(z - 70) / 21) + 0.13 * soft(1 - abs(z - 35) / 16)
    )
    for channel, deep, warm in [(0, 18, 27), (1, 17, 20), (2, 16, 9)]:
        color[cloth, channel] += (
            -deep * soft((-field[cloth] - 0.11) * 9)
            + warm * soft((field[cloth] - 0.24) * 11)
            - 8 * soft((field[cloth] - 0.59) * 15)
        )
    color[cloth] *= (0.8 - crease[cloth] + grit[cloth])[:, None]
    bump[cloth] -= crease[cloth] * 0.5
    woven = canvas | cloth | hide
    twill = sin((x + y) * 7.1 + z * 6.1) * sin(z * 6.5 - (x + y) * 4.3)
    color[woven] += (grit[woven] * 67 + 2 * twill[woven] + broad[woven] * 4)[:, None]
    bump[woven] += twill[woven] * 0.021 + grit[woven] * 0.73
    color[canvas] *= 0.83
    color[hide] *= 0.86
    # Highlights along fur flow with strands gathering into broader clumps.
    horizontal = region("Crina • coroa", "Cabelo • ondas", "Cabelo • têmpora", "Crina • dorso")
    p = x + (0.24 * np.sign(x) * z) + 0.41 * y
    p[horizontal] = x[horizontal] * 0.98 - y[horizontal] * 0.29 + z[horizontal] * 0.11
    muzzle = region("Suíças", "Crina • face")
    p[muzzle] = z[muzzle] + 0.45 * y[muzzle] + 0.31 * abs(x[muzzle])
    fibril = sin(p * 3.02 + 1.3 * broad + sin(z * 0.67 + y * 0.31) * 0.45)
    clump = sin(p * 0.92 + 0.76 * broad + z * 0.135)
    locks = soft(fibril) * 0.083 + 0.123 * clump + 0.09 * broad + 0.043 * speck
    color[hair] *= (0.81 + 1.28 * locks[hair] + 0.085 * nz[hair])[:, None]
    color[hair, 2] *= 1.007
    bump[hair] = locks[hair] * 0.45 + grit[hair] * 0.14
    # Tinted, worn edges on pieces of hard surface.
    weather = soft((scratches - 0.92) * 17) * soft((speck + 0.13) * 3)
    wear = clip(
        0.48 * weather
        + 0.22 * soft(edge * 5)
        + 0.4 * soft((broad - 0.39) * 4) * soft((speck - 0.3) * 11),
        0,
        1,
    )
    accent = metalwork | hide
    color[accent] += wear[accent, None] * [67, 48, 28] + grit[accent, None] * 56
    rough[accent] -= wear[accent] * 0.16
    bump[accent] -= weather[accent] * 0.067
    color[bone] *= (0.97 + 0.052 * nz[bone] + 0.038 * speck[bone])[:, None]
    color[bone, 2] *= 0.88 + 0.11 * soft(0.5 - nz[bone])
    rough += 0.041 * speck + 0.025 * noise + 0.026 * broad
    # Scar tissue has a warm inner edge even without emission.
    scars = select("corte")
    color[scars, 1:] *= 0.89
    return np.column_stack((color, clip(rough, 0, 1) * 255, metal * 255, emiss * 255, bump)).astype(
        np.float32
    )


def padding(mask):
    # Four texels of guard band, including the pixel closest to each UV corner.
    idx = np.arange(N * N, dtype=np.int32).reshape((N, N))
    idx[~mask] = -1
    for _ in range(5):
        for ax in (0, 1):
            lo = np.roll(idx, 1, axis=ax)
            hi = np.roll(idx, -1, axis=ax)
            idx = np.where(idx != -1, idx, np.where(lo != -1, lo, hi))
    return idx


def encode(v):
    return clip(np.round(v), 0, 255).astype("uint8")


def bake(scratch, key, out):
    with np.load(scratch / (key + ".npz")) as d:
        fields, ix, mask, invalid = raster(d["uv"], d["attributes"], d["ids"])
        px = pigment(fields, ix, d["shades"], d["names"], d["palette"], key == "Worgen")
    idx = padding(mask)
    buf = np.zeros((N, N, 7), dtype=np.float32)
    buf[mask] = px
    tex = buf.reshape(-1, 7)[idx]
    tex[idx < 0, :3] = [29, 23, 29]
    tex[idx < 0, 3] = 184
    h = tex[:, :, 6]
    dy, dx = np.gradient(h)
    normals = np.stack((-dx * 1.35, -dy * 1.35, np.ones_like(dx)), axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    normals = encode((normals * 0.5 + 0.5) * 255)
    p = encode(tex[:, :, :6])
    maps = dict(
        Albedo=p[:, :, :3],
        Roughness=p[:, :, 3],
        Metallic=p[:, :, 4],
        EmissiveMask=p[:, :, 5],
        Normal=normals,
    )
    for name, array in maps.items():
        Image.fromarray(array[::-1]).save(out / ("T_" + key + "_" + name + ".png"))
    print(
        key, "coverage", round(mask.mean(), 4), "active emission", np.count_nonzero(px[:, 5]), flush=True
    )
    return dict(
        uv_degenerate=invalid,
        coverage=float(mask.mean()),
        emissive_texels=int((px[:, 5] > 0).sum()),
        resolution=N,
        ao_rays=40,
    )


if __name__ == "__main__":
    scratch = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else DEST
    out.mkdir(exist_ok=True, parents=True)
    report = {k: bake(scratch, k, out) for k in ["Humano", "Worgen"]}
    (scratch / "atlas.json").write_text(json.dumps(report, indent=2))
