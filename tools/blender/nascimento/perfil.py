"""Perfis fechados. X positivo é a esquerda anatômica. A frente olha para -Y."""

from math import cos, sin, pi, copysign, radians
from collections import defaultdict
from mathutils import Vector as V, Matrix
import bpy, bmesh, numpy as np

# croma sRGB, acabamento, metal e intensidade da máscara
SWATCH = {
    "pele": ("B76844", 0.59, 0),
    "nariz": ("B76042", 0.51, 0),
    "labio": ("85402E", 0.58, 0),
    "sulco": ("632F28", 0.67, 0),
    "ruga": ("8E4229", 0.67, 0),
    "marca": ("DE8D66", 0.64, 0),
    "corte": ("F0B093", 0.61, 0),
    "cicatriz": ("A84432", 0.62, 0),
    "camuflagem": ("484044", 0.84, 0),
    "dobra": ("574C4A", 0.79, 0),
    "tatico": ("2C2830", 0.72, 0),
    "nylon": ("413940", 0.76, 0),
    "linha": ("856A52", 0.73, 0),
    "pesponto": ("B5986D", 0.69, 0),
    "couro": ("36282B", 0.57, 0),
    "marrom": ("573B33", 0.59, 0),
    "sola": ("1F1921", 0.87, 0),
    "borracha": ("26212C", 0.65, 0),
    "carmim": ("8B1E25", 0.61, 0),
    "rubro": ("B42F2B", 0.54, 0),
    "laca": ("A52B28", 0.33, 0.46),
    "vinho": ("5C151F", 0.74, 0),
    "bronze": ("C38850", 0.37, 0.67),
    "latão": ("E6B878", 0.28, 0.62),
    "placa": ("524951", 0.46, 0.48),
    "aco": ("373643", 0.39, 0.55),
    "aro": ("91817B", 0.31, 0.64),
    "prata": ("CBC7C2", 0.32, 0.6),
    "osso": ("F4DBAF", 0.44, 0),
    "marfim": ("FFE9C9", 0.36, 0),
    "boca": ("200E18", 0.79, 0),
    "sombra": ("1B1520", 0.66, 0),
    "olho": ("F3DDC5", 0.34, 0),
    "iris": ("8E441E", 0.29, 0),
    "pupila": ("100C14", 0.29, 0),
    "luz": ("FFF5E8", 0.2, 0),
    "brasa": ("FF301D", 0.32, 0, 1),
    "runa": ("EB231B", 0.34, 0.1, 0.56),
    "grafite": ("39303A", 0.74, 0),
    "pelo": ("605058", 0.8, 0),
    "manto": ("493C46", 0.8, 0),
    "fumaca": ("796970", 0.78, 0),
    "cinza": ("94838A", 0.75, 0),
    "gelo": ("B7ADB2", 0.7, 0),
    "neve": ("DDD3D0", 0.73, 0),
    "claro": ("F6E4D8", 0.77, 0),
    "focinho": ("2B222B", 0.52, 0),
}


def rgba(name):
    c = SWATCH[name][0]
    return tuple((int(c[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)


def side(s):
    return ".L" if s > 0 else ".R"


def sp(x, e):
    return copysign(abs(x) ** e, x)


X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def rot(ang):
    return Matrix.Rotation(radians(ang), 3, "Z")


def unit(a):
    return V(a).normalized()


def point(o, axes, p):
    return V(o) + sum((v * n for v, n in zip(axes, p)), V((0, 0, 0)))


I = (X, Y, Z)


class Model:
    def __init__(self, wolf):
        self.wolf = wolf
        self.key = "Worgen" if wolf else "Humano"
        self.parts = defaultdict(list)
        self.bones = {}
        self.sockets = {}

    def bone(self, key, parent, head, tail):
        self.bones[key] = (parent, V(head), V(tail))

    def part(self, name, bind):
        self.name = name
        self.bind = bind

    def loft(self, rings, c, b=None, hard=False):
        """Each band has a contiguous cylindrical chart and two separate cap charts."""
        n = len(rings[0])
        assert n >= 3 and len(rings) > 1 and all(len(r) == n for r in rings)
        pts = [V(p) for r in rings for p in r]
        self.parts[self.name].append((pts, n, c, b or self.bind, hard))

    def body(self, rows, c, n=12, e=1, op=None, b=None, hard=False):
        # (z,x,y,half-width,half-depth[,exponent])
        rings = []
        for j, (z, x, y, w, d, *args) in enumerate(rows):
            ring = []
            for i in range(n):
                a = 2 * pi * i / n
                shape = args[0] if args else e
                p = V((x + w * sp(-sin(a), shape), y + d * sp(cos(a), shape), z))
                ring.append(op(p, a, j) if op else p)
            rings.append(ring)
        self.loft(rings, c, b, hard)

    def pipe(self, path, r, c, n=8, guide=X, e=1, b=None, hard=False):
        """Parallel sections, transported along a path. Radius may be elliptical."""
        path = list(map(V, path))
        if isinstance(r, (int, float, tuple)):
            r = [r] * len(path)
        assert len(r) == len(path)
        u = V(guide)
        rings = []
        for i, (p, wh) in enumerate(zip(path, r)):
            t = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            u = u - t * u.dot(t)
            if u.length < 0.01:
                u = t.orthogonal()
            u.normalize()
            v = t.cross(u)
            w, h = wh if isinstance(wh, tuple) else (wh, wh)
            rings.append(
                [
                    p + u * (w * sp(-sin(2 * pi * k / n), e)) + v * (h * sp(cos(2 * pi * k / n), e))
                    for k in range(n)
                ]
            )
        self.loft(rings, c, b, hard)

    def ball(self, o, d, c, n=10, m=6, axes=I, b=None, e=1):
        w, l, h = d
        rings = []
        for j in range(m):
            a = -pi * 0.45 + 0.90 * pi * j / (m - 1)
            rings.append(
                [
                    point(
                        o,
                        axes,
                        (
                            w * cos(a) * sp(-sin(2 * pi * i / n), e),
                            l * cos(a) * sp(cos(2 * pi * i / n), e),
                            h * sin(a),
                        ),
                    )
                    for i in range(n)
                ]
            )
        self.loft(rings, c, b)

    def box(self, o, d, c, r=0.35, axes=I, b=None):
        w, h, z = [a * 0.5 for a in d]
        r = min(r, w * 0.78, h * 0.78, z * 0.78)
        rings = []
        for dz, k in [(-z, 0.78), (-z + r, 0), (z - r, 0), (z, 0.78)]:
            p = [
                (w - r, h - r * k),
                (-w + r, h - r * k),
                (-w + r * k, h - r),
                (-w + r * k, -h + r),
                (-w + r, -h + r * k),
                (w - r, -h + r * k),
                (w - r * k, -h + r),
                (w - r * k, h - r),
            ]
            rings.append([point(o, axes, (x, y, dz)) for x, y in p])
        self.loft(rings, c, b, True)

    def panel(self, outline, c, deep=1, bevel=0.14, normal=Y, b=None):
        # Convex front outline, three levels with central inset.
        a = [V(p) for p in outline]
        mid = sum(a, V((0, 0, 0))) / len(a)
        d = V(normal) * deep
        self.loft(
            [[p.lerp(mid, bevel) for p in a], [p + d * 0.28 for p in a], [p + d for p in a]], c, b, True
        )

    def scale(self):
        z = [p.z for parts in self.parts.values() for pts, *_ in parts for p in pts]
        assert min(z) > -0.001, min(z)
        return (2.375 if self.wolf else 1.90) / max(z)


def weight(bind, p):
    if isinstance(bind, str):
        return {bind: 1.0}
    if callable(bind):
        return bind(p)
    return bind


def charts(model):
    """Index faces and skinning separately so the Bridge and batch exports match."""
    scale = model.scale()
    pieces = {}
    islands = []
    for name, parts in model.parts.items():
        verts = []
        faces = []
        paints = []
        weights = []
        smooth = []
        seams = []

        def island(size):
            i = (size, [])
            islands.append(i)
            return i[1]

        for pts, n, paint, bind, hard in parts:
            k = len(verts)
            verts.extend([p * scale for p in pts])
            weights.extend([weight(bind, p) for p in pts])
            stripes = len(pts) // n
            a = np.array(pts).reshape(stripes, n, 3)
            spans = np.linalg.norm(np.roll(a, -1, axis=1) - a, axis=2).mean(axis=0)
            steps = np.linalg.norm(np.diff(a, axis=0), axis=2).mean(axis=1)
            u = np.r_[0, spans.cumsum()]
            v = np.r_[0, steps.cumsum()]
            # bias density toward the face and hand-held details
            den = 1.48 if name.startswith(("Rosto", "Face", "Olhos", "Dentes", "Nariz", "Barba")) else 1.0
            rect = island((u[-1] * den, v[-1] * den))
            u /= u[-1]
            v /= v[-1]
            for j in range(stripes - 1):
                for i in range(n):
                    p = k + j * n + i
                    q = k + j * n + (i + 1) % n
                    faces.append((p, q, q + n, p + n))
                    paints.append(paint if isinstance(paint, str) else paint[j])
                    smooth.append(not hard)
                    rect.append(
                        (
                            name,
                            len(faces) - 1,
                            [(u[i], v[j]), (u[i + 1], v[j]), (u[i + 1], v[j + 1]), (u[i], v[j + 1])],
                        )
                    )
                seams.append((k + j * n, k + (j + 1) * n))
            for j in (0, stripes - 1):
                ix = list(range(k + j * n, k + j * n + n))
                # planar end caps, tangent frame from the ring normal
                poly = a[j] - a[j].mean(0)
                normal = np.cross(poly, np.roll(poly, -1, axis=0)).sum(0)
                ax = unit(normal).orthogonal().normalized()
                uv = poly @ np.array([ax, unit(normal).cross(ax)]).T
                uv -= uv.min(0)
                sz = uv.max(0)
                assert min(sz) > 1e-6, (name, sz)
                cap = island(tuple(sz * den))
                uv = (uv / sz).tolist()
                seams.extend(zip(ix, ix[1:] + ix[:1]))
                if not j:
                    ix.reverse()
                    uv.reverse()
                faces.append(ix)
                paints.append(paint if isinstance(paint, str) else paint[-1 if j else 0])
                smooth.append(False)
                cap.append((name, len(faces) - 1, uv))
        pieces[name] = (verts, faces, paints, weights, smooth, seams)
    return pieces, islands


def pack(islands, res=2048):
    # Skyline with 3px bleed on each side. Narrow strip ends retain at least 3px.
    sizes = np.array([s for s, _ in islands])
    order = np.argsort(-np.maximum(sizes[:, 0], sizes[:, 1]), kind="stable")

    def place(density):
        dims = np.maximum(3, np.ceil(sizes * density)).astype(int)
        positions = {}
        x = y = row = 0
        for i in order:
            w, h = dims[i]
            if h < w:
                w, h = h, w
            w += 7
            h += 7
            if x + w > res:
                x = 0
                y += row
                row = 0
            if y + h > res or w > res:
                return None
            positions[i] = (x + 3.5, y + 3.5)
            x += w
            row = max(row, h)
        return dims, positions

    lo = 0
    hi = 50
    for _ in range(13):
        mid = (lo + hi) / 2
        if place(mid) is None:
            hi = mid
        else:
            lo = mid
    dims, pos = place(lo)
    uv = defaultdict(dict)
    for i, (_, fs) in enumerate(islands):
        w, h = dims[i]
        x, y = pos[i]
        for name, face, points in fs:
            if w > h:
                uv[name][face] = [((x + h * (1 - t)) / res, (y + w * s) / res) for s, t in points]
            else:
                uv[name][face] = [((x + w * s) / res, (y + h * t) / res) for s, t in points]
    return uv, dict(
        islands=len(islands), density=lo, occupancy=float(np.prod(dims, axis=1).sum() / res**2)
    )


def material(k):
    m = bpy.data.materials.new("Cor_" + k)
    m.diffuse_color = rgba(k)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgba(k)
    p.inputs["Roughness"].default_value = SWATCH[k][1]
    p.inputs["Metallic"].default_value = SWATCH[k][2]
    if len(SWATCH[k]) > 3:
        p.inputs["Emission Color"].default_value = rgba(k)
        p.inputs["Emission Strength"].default_value = SWATCH[k][3] * 2
    return m


def geometry(model, coll):
    pieces, islands = charts(model)
    atlas, stats = pack(islands)
    mats = {}
    objects = []
    for name, (vs, fs, colors, weights, smooth, seams) in pieces.items():
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vs, [], fs)
        ob = bpy.data.objects.new(name, mesh)
        coll.objects.link(ob)
        ob["part"] = name
        ob["form"] = model.key
        unique = list(dict.fromkeys(colors))
        for k in unique:
            if k not in mats:
                mats[k] = material(k)
            mesh.materials.append(mats[k])
        for f, c, s in zip(mesh.polygons, colors, smooth):
            f.material_index = unique.index(c)
            f.use_smooth = s
        layer = mesh.uv_layers.new(name="UV_Nascimento")
        for f in mesh.polygons:
            for j, uv in zip(f.loop_indices, atlas[name][f.index]):
                layer.data[j].uv = uv
        groups = {}
        for i, ws in enumerate(weights):
            for key, w in ws.items():
                if w < 0.00001:
                    continue
                if key not in groups:
                    groups[key] = ob.vertex_groups.new(name=key)
                groups[key].add([i], w, "REPLACE")
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        for x, y in seams:
            bm.edges.get((bm.verts[x], bm.verts[y])).seam = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for edge in bm.edges:
            if edge.calc_face_angle(0) > 1.12:
                edge.smooth = False
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        objects.append(ob)
    stats.update(
        parts=len(objects),
        vertices=sum(len(o.data.vertices) for o in objects),
        triangles=sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons),
    )
    return objects, stats
