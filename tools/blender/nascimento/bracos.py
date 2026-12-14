"""Cortes das mangas, musculatura, luvas e dedos articulados."""

import numpy as np
from corpo import chain, mix
from math import cos, pi, sin
from mathutils import Vector as V
from perfil import X, Y, Z, side, sp, unit


def arm(m, s):
    t = side(s)
    wolf = m.wolf
    upper = "UpperArm" + t
    fore = "Forearm" + t
    _, a, b = m.bones[upper]
    w = m.bones[fore][2]
    u = (b - a).normalized()
    v = (w - b).normalized()
    path = [
        a - u * 5,
        a + u * 0.5,
        a + u * 6,
        a + u * 13,
        a + u * 18,
        a + u * 21,
        a + u * 24,
        a + u * 26.5,
        a + u * 28,
    ]
    m.part("Manga" + t, lambda p, a=a: mix("Chest", upper, ((p - a).dot(u) + 10) / 13))
    width = 1.18 if wolf else 1.0
    path[0] = a + V((-s * 7, 0, 3))
    path[1] = a + V((-s * 2, 0, -1))
    m.pipe(
        path,
        [
            (x * width, y * width)
            for x, y in [
                (8, 8.3),
                (11, 11),
                (12.3, 12.5),
                (11, 11.2),
                (10.6, 11.8),
                (11, 11.5),
                (10, 10),
                (10.1, 10.5),
                (9, 9.1),
            ]
        ],
        "camuflagem",
        12,
        Y,
        e=0.87,
    )
    m.part("Punho dobrado" + t, upper)
    m.pipe(
        [a + u * r for r in (19.5, 21, 23, 25.5, 27.5, 29.5)],
        [r * width for r in (10, 11.85, 11.5, 12, 11.85, 9.9)],
        ["nylon", "dobra", "dobra", "dobra", "couro"],
        12,
        Y,
        e=0.85,
    )
    m.pipe(
        [a + u * r for r in (22.2, 22.87)],
        [(11.82 * width, 11.82 * width), (11.73 * width, 11.73 * width)],
        "marrom",
        12,
        Y,
        e=0.85,
    )
    if wolf:
        for j in (-1, 0, 1):
            p = a + V((s * (4 - j * 2), j * 4, 6.2))
            m.pipe(
                [p, p + V((s * 5, 0, -4)), p + V((s * 10, 2, -12 + j))],
                [0.85, (3.3, 4.3), 0.09],
                ["manto", "pelo"],
                7,
                Z,
            )
        m.pipe(
            [a + V((s * 1, -12, 2)), a + V((s * 8, -14.4, -2)), a + V((s * 14, -12, -6))],
            [0.1, (1, 0.56), 0.1],
            "corte",
            6,
            Z,
        )
    else:
        patch = a + u * 11 - Y * 11.4
        e = unit((s * u.z, 0, -s * u.x))
        m.box(patch, (8, 1.7, 9), "nylon", 0.75, (e, Y, u))
        for j in (-1, 1):
            m.pipe(
                [
                    patch + u * j * 1.7 - Y - e * 3.3,
                    patch + u * (j * 1.7 + 1.5) - Y,
                    patch + u * j * 1.7 - Y + e * 3.3,
                ],
                0.51,
                "linha",
                5,
                Z,
            )
    m.part(("Antebraço • pelo" if wolf else "Antebraço") + t, chain(upper, fore, b, w, -6, 6))
    ax = (X - v * X.dot(v)).normalized()
    normal = v.cross(ax)
    d = (w - b).length
    stations = [-11, -5, 0, 4, 8, 13, 19, d - 5, d + 0.4, d + 2]
    rad = [7, 8.6, 8.1, 9, 9.3, 8.8, 7, 5.55, 5, 4.8]
    if wolf:
        rad = [9.3, 10.6, 9.7, 10.75, 12.1, 11.8, 10.6, 8.1, 7.4, 7.4]
    line = [b + v * h for h in stations]
    m.pipe(line, [(r, r * 1.03) for r in rad], "pelo" if wolf else "pele", 12, ax, e=0.9)

    def surface(h, ang, offset):
        r = np.interp(h, stations, rad) + offset
        return b + v * h + ax * (sp(sin(ang), 0.9) * s * r) + normal * (sp(cos(ang), 0.9) * r * 1.03)

    for j, ang in enumerate([-0.91, 0.78, 1.45]):
        pts = [surface(h, ang + 0.18 * i - 0.45, -0.34) for i, h in enumerate([3, 7, 11, 17, 22, d - 2])]
        m.pipe(
            pts,
            [0.1, (0.82, 1.1), (1, 1.49), (0.93, 1.24), 0.68, 0.13],
            "manto" if wolf else "pele",
            6,
            normal,
        )
    for j, start in enumerate([-0.43, 0.22] if not wolf else [-0.4]):
        track = [(4, -0.98), (5.8, -0.52), (9, -0.16), (10.7, 0.1), (14, 0.33), (16, 0.69), (19, 0.87)]
        ps = [surface(h + (5 * j), ang + start, 0.33) for h, ang in track]
        m.pipe(
            ps,
            [0.07, 0.38, 0.55, 0.48, 0.49, 0.23, 0.04]
            if not wolf
            else [0.1, 1, 1.35, 1.2, 1.1, 0.6, 0.06],
            "sulco" if not wolf else "corte",
            6,
            v,
        )
        m.pipe(
            [p + v * 0.45 + normal * 0.16 for p in ps],
            [0.04, 0.14, 0.22, 0.2, 0.15, 0.08, 0.03],
            "marca" if not wolf else "claro",
            5,
            v,
        )
        if wolf:
            for i in (2, 4):
                p = ps[i]
                m.pipe(
                    [p - v * 2, p + normal * 0.46, p + v * 2.6 + ax * s * 1.8],
                    [0.06, 0.55, 0.09],
                    "corte",
                    6,
                )
            for i in (-1, 1):
                p = surface(10, i * 1.62, -3.5)
                m.pipe(
                    [p, p + ax * i * s * 2 + v * 4, p + ax * i * s * 5 + v * 10 + Y * 1.7],
                    [2.4, 3.1, 0.09],
                    "manto",
                    7,
                )
    m.part("Munhequeira" + t, fore)
    r = 8.7 if wolf else 6.5
    m.pipe(
        [w + v * h for h in [-7.5, -6.7, -4, 0, 1.2]],
        [r + 0.25, r + 1, r + 0.7, r + 0.6, r * 0.82],
        ["couro", "nylon", "couro", "marrom"],
        12,
        ax,
        e=0.78,
    )
    for i in [-1, 1]:
        m.ball(w - v * 1.23 + ax * i * r * 0.81 + normal * r * 0.64, (0.73, 0.72, 0.75), "bronze", 6, 3)
    if s > 0:
        c = w - v * 3.7 + normal * (r + 0.65)
        m.pipe(
            [c + normal * k for k in [-1, 0.7, 1.7, 1.91]],
            [4.4, 4.5, 3.9, 3.5],
            ["aco", "aro", "sombra"],
            12,
            ax,
        )
        for j in range(8):
            a = j * pi / 4
            m.pipe(
                [c + normal * 2 + (ax * sin(a) + v * cos(a)) * k for k in [2.6, 3.25]],
                0.19,
                "latão",
                5,
                normal,
            )
        m.pipe(
            [c + normal * 2.1 + ax * 1.7, c + normal * 2.1, c + normal * 2.1 - v * 2 + ax * 0.8],
            0.2,
            "prata",
            5,
            normal,
        )
    else:
        m.pipe([w + v * h for h in [-6, -2]], [r + 1.2, r + 0.98], "carmim", 12, ax, e=0.78)
        for i in (-1, 0, 1):
            m.ball(
                w - v * 4 + normal * (r + 1.1 - abs(i)) + ax * i * 3.8, (0.66, 0.66, 0.66), "bronze", 6, 3
            )
    glove(m, s, w)


def glove(m, s, w):
    t = side(s)
    wolf = m.wolf
    closed = not wolf and s < 0
    hand = "Hand" + t
    m.part("Luva" + t, chain("Forearm" + t, hand, w, m.bones[hand][2], -2.7, 3.9))
    # dorsal plane faces forward, thumbs point medially
    zaxis = unit((s * (0.13 if wolf else 0.28), -0.24, -1))
    xaxis = unit(zaxis.cross(Y)) * s
    front = unit(zaxis.cross(xaxis)) * s

    def pt(x, y, d):
        return w + xaxis * x + front * y + zaxis * d

    def hang(x, y, d):
        return pt(x * (1.4 if wolf else 1.0), y * (1.28 if wolf else 1.0), d * (1.42 if wolf else 1.0))

    m.pipe(
        [hang(0, 0, d) for d in (-1, 2, 6, 10, 11.5)],
        [
            (x * (1.4 if wolf else 1), y * (1.28 if wolf else 1))
            for x, y in [(4.65, 4), (5.15, 4.4), (6.8, 4.5), (6.9, 3.9), (5.7, 3.2)]
        ],
        ["couro", "couro", "borracha", "couro"],
        10,
        xaxis,
        e=0.68,
    )

    def panel(x, y, z):
        return hang(x, y, z)

    m.panel(
        [
            panel(x, y, z)
            for x, y, z in [
                (-5.6, 4, 4.5),
                (-4, 4.9, 2),
                (3.9, 4.9, 2),
                (5.7, 4, 5),
                (4, 4.6, 8.2),
                (-4, 4.6, 8.2),
            ]
        ],
        "placa" if wolf else "nylon",
        1.15,
        0.21,
        -front,
    )
    m.pipe([hang(-4, 4.2, 4), hang(0, 5, 5.9), hang(4, 4.2, 4)], 0.42, "bronze", 5)
    m.pipe(
        [hang(0, 0, 1), hang(0, 0, 3)],
        [(7.89, 6.42), (8.4, 6.36)] if wolf else [(5.6, 4.9), (5.85, 5)],
        "carmim" if wolf else "couro",
        10,
        xaxis,
        e=0.74,
    )
    for j, x in enumerate([-4.7, -1.58, 1.58, 4.65]):
        name = ["Index", "Middle", "Ring", "Pinky"][j] + t
        length = [0.95, 1.05, 1, 0.78][j]
        a = hang(x, 0, 9.5)
        if closed:
            p = [
                a,
                hang(x, 1.3, 11.9),
                hang(x, 0.4, 14.3),
                hang(x, -3, 14.7),
                hang(x * 0.92, -5.1, 11.75),
            ]
        elif wolf:
            p = [
                a,
                hang(x * 1.15, 1, 12),
                hang(x * 1.39, 0.15, 13 + 1.6 * length),
                hang(x * 1.53, -1.3, 13 + 3.6 * length),
                hang(x * 1.46, -3, 13 + 4.8 * length),
            ]
        else:
            p = [
                a,
                hang(x * 1.04, 0.4, 11.3),
                hang(x * 1.12, 0.28, 11.5 + 2.7 * length),
                hang(x * 1.1, -0.5, 11.5 + 5.4 * length),
                hang(x * 1.02, -2, 11.5 + 7.2 * length),
            ]
        m.bone(name, hand, a, p[-1])
        r = (2.15 if wolf else 1.48) * (0.9 if j == 3 else 1)
        m.pipe(p[:3], [r * 1.09, r * 1.11, r], "couro", 7, xaxis, b=name)
        m.pipe(
            [p[1].lerp(p[2], 0.7)] + p[2:],
            [r * 0.82, r * 1.02, r * 0.98, r * 0.75],
            "grafite" if wolf else "pele",
            7,
            xaxis,
            b=name,
        )
        m.ball(hang(x, 3.27, 9.6), (r * 0.92, r * 0.74, r * 1.05), "aco", 7, 4, (xaxis, front, zaxis))
        m.ball(hang(x, 3.96, 9.7), (r * 0.33, r * 0.26, r * 0.35), "bronze", 6, 3)
        if wolf:
            tip = p[-1] - front * 5.1 + zaxis * 7.2 - xaxis * x * 0.39
            m.pipe(
                [p[-2], p[-1], p[-1] - front * 1.7 + zaxis * 4.7 - xaxis * x * 0.32, tip],
                [1.64, 2.08, 1.3, 0.1],
                ["bronze", "osso", "marfim"],
                8,
                xaxis,
                b=name,
            )
            if j == 1:
                m.sockets["Socket_Claw" + ("_L" if s > 0 else "_R")] = (name, tip, tip - p[-1])
        elif not closed:
            m.ball(
                p[-1] + front * 0.96 - zaxis * 0.54,
                (0.78, 0.25, 0.87),
                "marca",
                6,
                3,
                (xaxis, front, zaxis),
                b=name,
            )
    a = hang(-4.5, -0.45, 5.7)
    p = [a, hang(-7, 0, 7), hang(-8, -1, 10), hang(-8, -3.54, 12)]
    if closed:
        p = [a, hang(-7, -2, 7), hang(-6, -5.5, 9), hang(-3, -6, 10)]
    m.bone("Thumb" + t, hand, a, p[-1])
    m.pipe(
        p,
        [2.9, 2.36, 2.08, 1.72] if not wolf else [4, 3.55, 3.1, 2.5],
        ["couro", "couro", "manto" if wolf else "pele"],
        8,
        xaxis,
        b="Thumb" + t,
    )
    if wolf:
        m.pipe(
            [p[-2], p[-1], hang(-7, -5, 14), hang(-5.85, -7, 15)],
            [1.88, 2.25, 1.56, 0.11],
            ["bronze", "osso", "marfim"],
            8,
            xaxis,
            b="Thumb" + t,
        )
    if closed:
        m.sockets["Socket_Weapon_R"] = (hand, hang(0, -3.7, 10.2), -Y)


def arms(m):
    for s in (-1, 1):
        arm(m, s)
