"""Adereços de silhueta. Os dois itens de cena ficam em peças destacáveis."""

from corpo import trunk
from math import cos, pi, sin
from mathutils import Matrix, Vector as V
from perfil import I, Y, Z, rot, unit


def bag(m, o, size, angle=0, col="nylon", f=1):
    a = rot(angle)
    axes = [a @ v for v in I]

    def obj(p, d, c, r=0.45):
        m.box(V(o) + a @ V(p), d, c, r, axes)

    w, l, h = size
    obj((0, 0, 0), size, col, 1.1)
    obj((0, -f * l * 0.29, 0), (w * 0.91, l * 0.6, h * 0.85), "marrom" if col == "couro" else col, 0.78)
    obj(
        (0, -f * l * 0.53, h * 0.23),
        (w * 1.04, l * 0.45, h * 0.4),
        "carmim" if col == "vinho" else "couro",
        0.65,
    )
    obj(
        (0, -f * l * 0.71, 0.35), (w * 0.33, 1.3, h * 0.91), "rubro" if col == "vinho" else "marrom", 0.25
    )
    obj((0, -f * (l * 0.71 + 0.55), -0.65), (w * 0.46, 1.05, 3.8), "bronze", 0.4)
    obj((0, -f * (l * 0.71 + 1.1), -0.65), (w * 0.27, 0.52, 2.05), "couro", 0.23)


def necklace(m, f):
    wolf = m.wolf
    m.part("Colar • " + ("frente" if f < 0 else "dorso"), "Chest")

    # Same fang necklace on either side of the vest.
    def p(x, z, d):
        shift = max(0, z - 120) ** 1.46 * 0.044 if wolf else 0
        return V((x, d * f - shift, z))

    pts = [
        p(
            x,
            148 + abs(x / 18) ** 2 * 10 - (3 if wolf and f < 0 else 0),
            18.4 - 4 * abs(x / 18) ** 3 + (0.8 if wolf else 0),
        )
        for x in range(-18, 19, 3)
    ]
    m.pipe(pts, 1.03, "carmim", 7, Z)
    for j, pos in enumerate(pts[1:-1]):
        bead = 1.66 if j in (3, 4, 6, 7) else 1.25
        m.ball(pos, (bead, bead, bead), "laca" if j % 2 else "bronze", 7, 4)
    for i, x in enumerate((-10.3, -3.6, 3.6, 10.3)):
        root = p(
            x,
            148 + abs(x / 18) ** 2 * 10 - (3 if wolf and f < 0 else 0),
            18.5 - 4 * abs(x / 18) ** 3 + (0.8 if wolf else 0),
        )
        s = 1 if x > 0 else -1
        length = (10 if abs(x) > 8 else (11.8 if f > 0 else 13.5)) * (1.04 if wolf and f < 0 else 1.0)
        bend = 1 if abs(x) > 8 else -0.42
        vec = [
            root + V((0.4 * s, f * 0.45, -1)),
            root + V((0.6 * s, f * 1.45, -3.1)),
            root + V((0.45 * s, f * 1.85, -5.2)),
            root + V((bend * s * 1.2, f * 2, -length * 0.7)),
            root + V((bend * s * 3.3, f * 3.2, -length)),
        ]
        if abs(x) > 8:
            vec[3].x += s
            vec[4].x += s
        m.pipe(vec, [1.34, 2.1, 1.85, 1.24, 0.1], ["couro", "osso", "osso", "marfim"], 9)
        m.pipe(
            [root, vec[0], vec[1], vec[1] - Z * 0.4],
            [1.63, 2.23, 2.22, 2.08],
            ["bronze", "carmim", "latão"],
            9,
        )


def token(m):
    # One non-functional silhouette with raised crimson slashes and a tooth charm.
    m.part("Relíquia • Canhão de Mão", "Hand.R")
    palm = m.sockets["Socket_Weapon_R"][1]
    along = unit((-0.26, -0.82, -0.53))
    right = unit(Z.cross(along))
    up = right.cross(-along)
    axes = (right, -along, up)

    def at(x, y, z):
        return palm + right * x + along * y + up * z

    def shell(x, y, z, w, l, h, c, r=0.5):
        m.box(at(x, y, z), (w, l, h), c, r, axes)

    shell(0, 0, 0.3, 6.8, 7.5, 15.6, "couro", 1.3)
    for i in range(3):
        shell(0, -0.1, -4.1 + i * 1.45, 7, 8.3, 1.6, "carmim", 0.42)
    m.pipe(
        [at(0, -2, -6), at(0, -3, -8), at(0, -1, -10.6), at(0, 1, -12)],
        [0.72, 1.4, 1.22, 0.1],
        ["bronze", "osso", "marfim"],
        8,
    )
    shell(0, 11.5, 6.9, 9.4, 31, 10.7, "aco", 1.5)
    shell(0, 14.2, 1.65, 7.8, 21.5, 2.45, "couro")
    shell(0, 13.8, 12.2, 7.6, 23, 1.9, "placa")
    shell(0, 5.8, 14.4, 6.2, 6.1, 3.65, "couro", 0.7)
    shell(0, 6, 15.77, 6.6, 4.8, 1.66, "runa")
    shell(0, 23.9, 13.1, 1.85, 3.4, 1.3, "rubro")
    for s in (-1, 1):
        shell(s * 4.5, 4.1, 6.9, 2.7, 10, 9.8, "placa", 0.9)
        for z in (3.6, 9.8):
            shell(s * 5.78, 4.2, z, 0.59, 7.6, 1, "aro")
        shell(s * 4.7, 18.4, 6.9, 0.9, 16.6, 7.45, "borracha")
        for j in (-1, 0, 1):
            m.pipe(
                [
                    at(s * 5.26, 14.5 + j * 2.8, 10.84),
                    at(s * 5.36, 18.3 + j * 2.8, 6.6),
                    at(s * 5.26, 20.3 + j * 2.8, 3.3),
                ],
                [0.08, 0.72, 0.08],
                "laca",
                5,
                right,
            )
    m.pipe(
        [at(0, y, 7) for y in [25.6, 27.9, 28.45, 28.7]],
        [4.92, 4.8, 4.32, 3.6],
        ["aco", "aro", "sombra"],
        10,
        right,
    )
    m.sockets["Socket_Muzzle"] = ("Hand.R", at(0, 28.8, 7), along)
    m.sockets["Socket_Weapon_R"] = ("Hand.R", palm, along)


def kit(m):
    for f in (-1, 1):
        necklace(m, f)
    m.part("Bolsos • colete", trunk)
    for x in [-14, -7, 6, 13]:
        bag(
            m,
            (x, (-16 if abs(x) < 10 else -14.9) - (1.3 if m.wolf else 0), 129),
            (6.4, 6, 13),
            x * 0.58,
            "vinho" if x == 6 else "tatico",
        )
    bag(m, (-7, 14.1 - (1.3 if m.wolf else 0), 128.5), (9.5, 4.9, 11), 8, "vinho", -1)
    for s in (-1, 1):
        for z in (136, 142):
            depth = 15.51 - (max(0, z - 120) ** 1.46 * 0.044 if m.wolf else 0)
            for x in (4.7, 11.4):
                m.box((s * x, depth - 0.07 * x, z), (1.7, 3.26, 4.5), "marrom", 0.24)
    m.part("Comunicador", "Chest")
    loc = V((21, -14 if not m.wolf else -23, 154))
    angle = Matrix.Rotation(0.19, 3, "Y")
    axes = [angle @ v for v in I]

    def radio(p):
        return loc + angle @ V(p)

    m.box(loc, (7.3, 5.1, 10.8), "aco", 0.72, axes)
    m.box(radio((0, -2.59, 0.1)), (5.6, 1.2, 8.6), "aro", 0.41, axes)
    m.box(radio((0, -3.2, 1.4)), (4.7, 0.62, 4.5), "sombra", 0.21, axes)
    for j in range(3):
        m.box(radio((0, -3.6, 0.2 + j * 1.25)), (4.1, 0.66, 0.42), "placa", 0.16, axes)
    m.box(radio((0, -3.3, -2.5)), (4.4, 0.7, 1.5), "rubro")
    m.pipe(
        [radio((1.6, 0, z)) for z in [4, 6.3, 15, 16.6]],
        [1.1, 0.64, 0.57, 0.83],
        ["aco", "borracha", "bronze"],
        7,
    )
    m.pipe(
        [radio((1.2, 0, -5)), radio((2.8, 0, -14)), radio((-0.7, 1, -16)), radio((-4, 2, -6))],
        0.51,
        "couro",
        6,
    )
    m.part("Bolsos • cinto", "Hips")
    bag(m, (-18.5, -11.4, 112), (12.5, 6, 12), -29, "couro")
    bag(m, (22, -4, 109), (12, 7.5, 17), 68, "couro")
    bag(m, (-22, 4, 110), (10.7, 6.3, 13), -101, "tatico")
    bag(m, (-4, 15.4, 112), (18, 6, 12), 0.2, "couro", -1)
    m.part("Cordão", "Hips")
    for j in range(3):
        paths = [
            (
                13 + (5 + j * 0.97) * sin(i * pi / 8),
                14.4 + j * 1.14,
                102 + (9.5 + j * 1.28) * cos(i * pi / 8),
            )
            for i in range(17)
        ]
        paths[-1] = (14.2, paths[-1][1], paths[-1][2] - 0.25)
        m.pipe(paths, 0.75, "carmim", 6, Y)
    m.box((13, 15, 112), (4.1, 7, 5.5), "marrom")
    m.box((13, 18.3, 111), (5, 1.2, 3.4), "bronze", 0.33)
    m.box((13, 19, 111), (3.65, 0.64, 2.17), "couro", 0.2)
    m.pipe(
        [
            (-7, -16, 113),
            (-9, -18, 111),
            (-11, -19, 103),
            (-9, -19.5, 102),
            (-6, -19, 102),
            (-5, -18.5, 104),
            (-5.5, -17.5, 110),
            (-7, -16, 111),
        ],
        0.74,
        "bronze",
        7,
        Y,
    )
    # Belt keeper joins the hinge to the webbing while the canister swings.
    m.part("Passador • brecha", "Hips")
    m.box((12.7, -14.2, 115.7), (6.4, 6, 7.4), "couro", 0.8)
    m.pipe(
        [(9.55, -16.95, 117.3), (10.43, -16.95, 117.3), (15.47, -16.95, 117.3), (16.22, -16.95, 117.3)],
        [1.27, 1.63, 1.63, 1.27],
        ["bronze", "placa", "bronze"],
        9,
        Y,
    )
    m.part("Cilindro • brecha", "Canister")
    base = V((14, -18.15, 109.9))
    axis = unit((-0.21, 0.06, 1))
    m.pipe(
        [base + axis * z for z in (-7, -6.4, -4.8, -4.1, 0.1, 0.65, 4.5, 6.65, 7.05)],
        [3.14, 3.64, 3.64, 3.61, 3.66, 3.77, 3.63, 3.63, 3.1],
        ["aro", "aco", "bronze", "laca", "carmim", "laca", "aro", "placa"],
        12,
    )
    m.box(base + axis * 8, (4.9, 5, 2.55), "aco", 0.6)
    m.sockets["Socket_Belt_Canister"] = ("Hips", base, axis)
    if not m.wolf:
        token(m)
