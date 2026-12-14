"""Corte da farda, perfis anatômicos e esqueleto de repouso."""

from math import cos, sin
from mathutils import Vector as V
from perfil import I, X, Y, Z, rot, side


def sat(a):
    a = min(1, max(0, a))
    return a * a * (3 - 2 * a)


def mix(a, b, t):
    f = sat(t)
    if f <= 0:
        return {a: 1}
    if f >= 1:
        return {b: 1}
    return {a: 1 - f, b: f}


def chain(a, b, x, y, lo, hi):
    d = V(y) - V(x)
    return lambda p: mix(a, b, ((p - V(x)).dot(d.normalized()) - lo) / (hi - lo))


def trunk(p):
    if p.z < 131:
        return mix("Hips", "Spine", (p.z - 115) / 16)
    return mix("Spine", "Chest", (p.z - 131) / 18)


def joints(m):
    wolf = m.wolf
    m.bone("Root", None, (0, 0, 0), (0, 0, 12))
    m.bone("Hips", "Root", (0, 0, 105), (0, 0, 118))
    m.bone("Spine", "Hips", (0, 0, 118), (0, -5 if wolf else 0, 138))
    m.bone("Chest", "Spine", (0, -5 if wolf else 0, 138), (0, -12 if wolf else 0, 158))
    m.bone("Neck", "Chest", (0, -12 if wolf else 0, 158), (0, -26 if wolf else -1, 172))
    m.bone("Head", "Neck", (0, -26 if wolf else -1, 172), (0, -30 if wolf else -1, 191))
    for s in (-1, 1):
        t = side(s)
        hip = (s * 11, 0, 105)
        if wolf:
            shoulder, elbow, wrist, hand = (
                (s * 30, -10, 153),
                (s * 46, -11, 123),
                (s * 58, -26, 93),
                (s * 60, -31, 80),
            )
            knee, ankle, toe = (s * 21, -14, 62), (s * 24, 8, 30), (s * 25, -3, 8)
        else:
            shoulder, elbow, wrist, hand = (
                (s * 26, 0, 155),
                (s * 44, 0, 132),
                (s * 56, -5, 106),
                (s * 60, -7, 94),
            )
            knee, ankle, toe = (s * 19, -3, 62), (s * 24, 0, 13), (s * 25, -11, 6)
        m.bone("Clavicle" + t, "Chest", (s * 6, shoulder[1], 156), shoulder)
        m.bone("UpperArm" + t, "Clavicle" + t, shoulder, elbow)
        m.bone("Forearm" + t, "UpperArm" + t, elbow, wrist)
        m.bone("Hand" + t, "Forearm" + t, wrist, hand)
        m.bone("Thigh" + t, "Hips", hip, knee)
        m.bone("Shin" + t, "Thigh" + t, knee, ankle)
        m.bone("Foot" + t, "Shin" + t, ankle, toe)
        m.bone("Toe" + t, "Foot" + t, toe, V(toe) + V((s, -8, 0)))


def torso(m):
    wolf = m.wolf
    m.part("Farda • túnica", trunk)

    def fit(p, a, j):
        if wolf:
            p.y -= max(0, p.z - 120) ** 1.46 * 0.044
        return p

    m.body(
        [
            (105, 0, 0, 17, 11),
            (110, 0, 0, 20, 13),
            (117, 0, 0, 18, 12),
            (120, 0, 0, 19.6, 12.4),
            (122, 0, 0, 19.1, 12.2),
            (125, 0, 0, 18.9, 12),
            (135, 0, 0, 21, 13),
            (146, 0, 0, 24, 14),
            (155, 0, 0, 25.8, 14),
            (160, 0, 1, 24, 12),
            (164, 0, 1, 14, 10),
            (165, 0, 1, 10, 9),
        ],
        "tatico",
        16,
        0.82,
        fit,
    )
    m.part("Colete • couraça", trunk)
    m.body(
        [
            (122, 0, 0, 18, 11.5),
            (124, 0, 0, 20.2, 13),
            (133, 0, 0, 21.7, 14),
            (141, 0, 0, 23.5, 15.1),
            (150, 0, 0, 24.2, 15.8),
            (155, 0, 0, 22, 15.2),
            (158, 0, 0, 19, 13),
            (159, 0, 0, 16, 11),
        ],
        "nylon",
        16,
        0.69,
        fit,
    )
    for z, w, h in [
        (125, 20.8, 13.6),
        (130, 21.6, 14.3),
        (135, 22.7, 15),
        (140, 23.8, 15.6),
        (145, 24.6, 16.2),
        (150, 24.8, 16.3),
    ]:
        m.body(
            [
                (z, 0, 0, w - 0.8, h - 0.6),
                (z + 0.55, 0, 0, w, h),
                (z + 3.5, 0, 0, w + 0.3, h + 0.1),
                (z + 4, 0, 0, w - 0.6, h - 0.6),
            ],
            ["couro", "tatico", "nylon"],
            16,
            0.68,
            fit,
        )
    m.part("Pescoço", "Neck")
    if wolf:
        m.body(
            [
                (153, 0, -9, 19, 16),
                (161, 0, -12, 21, 19),
                (171, 0, -18, 18, 19),
                (180, 0, -22, 16, 16),
                (185, 0, -25, 13, 13),
            ],
            "manto",
            14,
        )
        m.sockets["Socket_Chest"] = ("Chest", (0, -25, 148), (0, -1, 0))
    else:
        m.body(
            [
                (150, 0, -5, 10, 5),
                (155, 0, -4, 11, 9),
                (161, 0, -2, 12, 10),
                (165, 0, 0, 9, 9.7),
                (171, 0, 0, 8.3, 8.8),
                (178, 0, -1, 8.7, 9.2),
                (181, 0, -1, 7, 8),
            ],
            "pele",
            14,
            0.88,
            b=lambda p: mix("Chest", "Neck", (p.z - 156) / 14),
        )
        for s in (-1, 1):
            m.pipe(
                [(s * 2, -12.2, 154), (s * 3, -11.1, 162), (s * 6.2, -5.6, 171), (s * 7, -3, 174)],
                [0.2, (1.5, 0.7), (1.35, 0.9), 0.15],
                "pele",
                7,
            )
            m.part("Gola" + side(s), "Chest")
            m.pipe(
                [
                    (s * 1, -15.7, 155),
                    (s * 10, -12, 159),
                    (s * 14, -5, 163),
                    (s * 12, 5, 164),
                    (s * 7, 11, 164),
                    (-s * 0.32, 12, 164),
                ],
                [(0.8, 1.8), (1, 5), (1.7, 6.6), (1.4, 6), (1.1, 5), (1, 4.8)],
                "couro",
                8,
                Y,
                e=0.54,
            )
            edge = [
                (s * 1, -16.5, 155),
                (s * 10, -12, 163),
                (s * 15, -6, 170),
                (s * 13, 5, 170),
                (s * 7, 11, 169),
                (-s * 0.36, 12, 169),
            ]
            m.loft(
                [
                    [
                        V(p) + V((dx * s, dy, dz))
                        for dx, dy, dz in [
                            (0, -0.47, 0),
                            (0.9, 0.45, -0.5),
                            (0.73, 0.51, -7),
                            (-0.3, -0.32, -7.8),
                        ]
                    ]
                    for p in edge
                ],
                "vinho",
                hard=True,
            )
            m.pipe(edge, 0.62, "carmim", 6, Z)
    m.part("Cinturão", "Hips")
    m.body(
        [
            (109, 0, 0, 19, 12.9),
            (110, 0, 0, 21, 14.8),
            (117.6, 0, 0, 21.1, 14.6),
            (118.6, 0, 0, 19, 12.5),
        ],
        ["marrom", "couro", "marrom"],
        20,
        0.68,
    )
    m.box((0, -15, 114), (11, 2.5, 7.8), "aro", 0.7)
    m.box((0, -16.3, 114), (9, 1.25, 6.2), "aco", 0.55)
    for s in (-1, 1):
        m.box((s * 7.4, -14.6, 114), (2.5, 2.3, 8.6), "marrom")
        m.pipe([(s * 3, -17, 115.6), (0, -17, 113.6), (s * -3, -17, 115.6)], 0.48, "bronze", 5, Z)
        m.part("Suspensório" + side(s), trunk)
        for f in [-1, 1]:
            strip = [
                fit(V((s * x, y * f, z)), 0, 0)
                for x, y, z in [
                    (14, 12.9, 123),
                    (15, 14.2, 135),
                    (16, 15, 145),
                    (19, 13.6, 155),
                    (20, 9, 161),
                    (20, 0, 164),
                ]
            ]
            m.pipe(
                strip,
                [(2, 1.7), (2, 1.8), (2.5, 1.9), (2.8, 2), (3.1, 2.1), (3, 2)],
                ["couro", "couro", "marrom", "carmim", "couro"],
                8,
                X,
                e=0.55,
            )
            for off in [-2, 2]:
                m.pipe([p + V((off, 1.63 * f, 0)) for p in strip], 0.18, "linha", 5, X)
            buckle = strip[3] + V((0, f * 1.6, 0))
            m.box(buckle, (6.7, 2, 5.2), "bronze", 0.65)
            m.box(buckle + V((0, f, 0)), (5.2, 1.5, 3.5), "couro", 0.4)
            m.box(buckle + V((0, 2 * f, 0)), (0.85, 1, 2.8), "bronze", 0.24)


def leg(m, s):
    wolf = m.wolf
    t = side(s)
    thigh = "Thigh" + t
    shin = "Shin" + t
    foot = "Foot" + t
    _, hip, knee = m.bones[thigh]
    ankle = m.bones[shin][2]
    ky = knee.y
    kx = knee.x

    def leg_weight(p):
        if p.z > 91:
            return mix(thigh, "Hips", max((p.z - 99) / 13, (9 - abs(p.x)) / 10))
        return mix(shin, thigh, (p.z - 55) / 15)

    m.part("Calça" + t, leg_weight)

    def folds(p, a, j):
        v = sin(a * 3 + j * 1.8)
        p.z += v * 0.85 if 1 < j < 11 else 0
        return p

    m.body(
        [
            (54, kx, ky, 8.4, 8.2),
            (58, kx, ky, 9.7, 9),
            (62, kx, ky, 10, 10.2),
            (65, kx, ky, 10, 10.3),
            (68, kx - 0.6 * s, ky * 0.93, 12, 11.4),
            (70, kx - 0.8 * s, ky * 0.88, 10.8, 10),
            (74, kx - s, ky * 0.8, 13.2, 12),
            (81, 16 * s, ky * 0.6, 13.3, 12.4),
            (88, 14 * s, ky * 0.45, 13, 12.5),
            (94, 12.8 * s, ky * 0.32, 13.1, 12.8),
            (99, 11.7 * s, ky * 0.18, 12, 13),
            (104, 10 * s, 0, 11.1, 13.1),
            (110, 9.5 * s, 0, 10, 12.7),
            (114, 9.5 * s, 0, 9.5, 12),
        ],
        "camuflagem",
        12,
        0.79,
        folds,
    )
    m.part("Painel lateral" + t, thigh)
    origin = V((s * 27.6, ky * 0.43, 88))
    axes = (Y, X * (-s), Z)
    m.box(origin, (12, 4.8, 17), "tatico", 1.5, axes)
    m.box(origin + X * s * 1.5, (10.4, 3.8, 15.4), "camuflagem", 1.0, axes)
    m.box(origin + V((s * 3.2, 0, 5)), (12.5, 2, 6), "nylon", 0.8, axes)
    for y in (-3, 3):
        m.ball(origin + V((s * 4.4, y, 4)), (0.55, 0.65, 0.65), "bronze", 6, 3)
    if s < 0:
        for z, x, fac in [(80, 16.4, 0.63), (90, 13.8, 0.41)]:
            m.body(
                [(z + h, (x - h * 0.23) * s, ky * (fac - h * 0.023), 14.4, 13.5) for h in (-2.1, 2.1)],
                "carmim",
                12,
                0.76,
            )
            m.box((s * x, ky * fac - 13.4, z), (7, 2.2, 5), "bronze")
            m.box((s * x, ky * fac - 14.5, z), (5.3, 1.5, 3.5), "vinho")
        m.box(origin + V((s * 5, 0, 1)), (8.4, 4, 23), "couro", 1.2, axes)
        m.box(origin + V((s * 6, 0, 6)), (9, 4.2, 3.6), "marrom", 0.6, axes)
    m.part("Joelheira" + t, lambda p: mix(shin, thigh, (p.z - 54) / 16))
    for z in (56, 65):
        m.body(
            [
                (z + h, kx, ky + (max(0, 60 - z - h) * 0.85 if wolf else 0.3), 11.1, 11.23)
                for h in (-1.7, 1.7)
            ],
            "couro",
            12,
            0.76,
        )
    outline = [(-9, 3), (-6, 10), (4, 10), (8, 6), (9, 0), (6, -8), (0, -10), (-6, -8)]
    for sc, off, c, dp in [
        (1.15, -11, "sola", 5),
        (1, -12.3, "aro", 2),
        (0.94, -13, "aco", 1.6),
        (0.73, -14.1, "placa", 1.8),
    ]:
        m.panel([(kx + x * sc, ky + off, 61 + z * sc) for x, z in outline], c, dp, 0.17)
    for x in (-5, 5):
        m.ball((kx + x, ky - 13.1, 68), (0.7, 0.55, 0.7), "bronze", 6, 3)
    if s == 1:
        for j in [-1, 0, 1]:
            m.pipe(
                [
                    (kx - 4.7, ky - 14.2, 56 + j * 3),
                    (kx, ky - 14.3, 60 + j * 3),
                    (kx + 5, ky - 14.2, 65 + j * 3),
                ],
                [0.06, 0.58, 0.06],
                "laca",
                5,
            )
    if wolf:
        m.part("Jarrete" + t, leg_weight)
        m.body(
            [
                (28, s * 24, 8, 6, 6.6),
                (32, s * 24, 8, 6.6, 7.2),
                (37, s * 24, 5, 7, 7.4),
                (43, s * 23, 1, 8.5, 8.4),
                (49, s * 22, -4, 10, 9.6),
                (55, kx, -9, 9, 9),
                (64, kx, -14, 8, 8),
            ],
            "pelo",
            12,
            0.87,
        )
        m.body(
            [
                (47, s * 22, -4, 10.5, 10.2),
                (49, s * 22, -4, 11.2, 11),
                (53, kx, -8, 10.6, 10.8),
                (57, kx, -11, 10.5, 10),
            ],
            ["couro", "camuflagem", "dobra"],
            12,
            0.72,
        )
        m.part("Pata" + t, chain(shin, foot, ankle, (s * 25, -3, 8), -6, 5))
        m.body(
            [
                (5, s * 25, -5, 9, 8),
                (9, s * 25, -4, 8.4, 8.5),
                (15, s * 25, 1, 6.2, 6.8),
                (23, s * 24, 5.4, 5.3, 5.8),
                (28, s * 24, 7.8, 6.4, 6.4),
                (32, s * 24, 8, 6, 7),
                (35, s * 24, 8, 4.4, 5),
            ],
            "manto",
            12,
            0.87,
        )
        m.body(
            [
                (0, s * 25, -5, 7.6, 8.5),
                (2, s * 25, -6, 9.9, 10.6),
                (6, s * 25, -6, 10, 10.4),
                (9, s * 25, -5, 8, 8),
                (12, s * 25, -3, 6.6, 7.3),
            ],
            ["grafite", "grafite", "manto", "pelo"],
            12,
            0.78,
        )
        for j in (-1.5, -0.5, 0.5, 1.5):
            x = s * 25 + 5 * j
            y = -15 + abs(j) * 2
            m.body(
                [
                    (0, x, y, 2.2, 3.8),
                    (1, x, y, 3, 5.6),
                    (4, x, y, 3, 6.6),
                    (7, x, y + 0.6, 2.65, 5.1),
                    (8.3, x, y + 2, 1.4, 2.9),
                ],
                "grafite",
                8,
                0.85,
                b="Toe" + t,
            )
            m.pipe(
                [
                    (x, y - 4, 5.4),
                    (x + j * 0.25, y - 6.4, 5.3),
                    (x + j * 0.37, y - 8, 3.6),
                    (x + j * 0.4, y - 9, 0.38),
                ],
                [1.32, 1.74, 1.16, 0.14],
                ["bronze", "osso", "marfim"],
                8,
                b="Toe" + t,
            )
        for j in (-1, 0, 1):
            m.pipe(
                [
                    (s * (24 + j * 3), 4.9, 34),
                    (s * (24 + j * 4.3), 9, 28),
                    (s * (24 + j * 5), 14, 24 - abs(j) * 2),
                ],
                [2.1, 3, 0.1],
                "pelo",
                7,
            )
        m.part("Pelagem • jarrete" + t, shin)
        for j in range(5):
            a = (j - 2) * 0.76
            m.pipe(
                [
                    (s * 22 + 6 * sin(a), -4 - 6 * cos(a), 48),
                    (s * 22.7 + 9.31 * sin(a), -2.37 - 9.1 * cos(a), 45),
                    (s * 23.4 + 8.2 * sin(a), 3.1 - 8.56 * cos(a), 40),
                    (s * 24 + 8.8 * sin(a), 8 - 7.8 * cos(a), 32.6 + j % 2 * 3.58),
                ],
                [2.1, 3.2, 2.65, 0.08],
                "manto" if j % 2 else "pelo",
                7,
            )
    else:
        m.part("Polaina" + t, leg_weight)
        m.body(
            [
                (21, s * 24, 0, 7.8, 8.7),
                (25, s * 24, 0, 8, 9.2),
                (29, s * 24, 0, 10.5, 10.8),
                (31, s * 24, 0, 12, 11.8),
                (34, s * 23, 0, 10.2, 10.5),
                (39, s * 22.7, 0.2, 11, 12),
                (46, s * 22, 0.5, 11, 11.8),
                (50, s * 21, -1, 10.1, 10.3),
                (54, s * 20, -2, 9.3, 9.7),
                (61, s * 19, -3, 9, 9.1),
            ],
            "camuflagem",
            12,
            0.84,
            folds,
        )
        m.body(
            [(47, s * 22, 0.1, 11.2, 12.1), (50, s * 21, -1, 10.5, 11)],
            "carmim" if s > 0 else "couro",
            12,
            0.8,
        )
        m.part("Coturno" + t, lambda p: mix(foot, shin, (p.z - 10) / 13))
        a = rot(10 * s)
        axes = [a @ v for v in I]

        def boot(p):
            return V((s * 24, 0, 0)) + a @ V(p)

        def shape(p, *_):
            return boot(p)

        m.body(
            [
                (0, 0, -6, 9, 15.7),
                (1.6, 0, -6, 9.6, 16.4),
                (4, 0, -6, 9.4, 16.1),
                (4.7, 0, -6, 8.8, 15.7),
            ],
            ["sola", "sola", "linha"],
            12,
            0.48,
            shape,
        )
        m.body(
            [
                (4.3, 0, -6, 9, 15.8),
                (7.3, 0, -6, 9, 15.3),
                (10, 0, -5, 8.7, 13.5),
                (12.4, 0, -2, 8.2, 10.4),
                (15, 0, -0.4, 7.4, 9),
                (18.5, 0, 0, 7.5, 8),
                (22, 0, 0, 8.3, 8.9),
                (25, 0, 0, 8.7, 9.4),
                (26, 0, 0, 8.7, 9.6),
            ],
            ["couro", "couro", "marrom", "couro", "couro", "couro", "nylon", "marrom"],
            12,
            0.56,
            shape,
        )
        m.body(
            [
                (4.9, 0, -14, 8.6, 7.4),
                (7, 0, -14, 8.6, 7.6),
                (9.5, 0, -13, 8.1, 6.2),
                (10.8, 0, -12, 6.4, 3.1),
            ],
            "borracha",
            10,
            0.57,
            shape,
        )
        m.body(
            [(23, 0, 0, 8.9, 9.8), (28.5, 0, 0, 10.8, 11.2), (30.4, 0, 0, 10, 10.6)],
            ["couro", "marrom"],
            12,
            0.65,
            shape,
        )
        for j in range(4):
            for f in (-1, 1):
                z = 11.5 + j * 2.9
                y = -13.1 + min(3.8, j * 1.55)
                m.pipe(
                    [
                        boot((f * 4, y + 0.1, z)),
                        boot((0, y - 0.95, z + 1.2)),
                        boot((-f * 4, y + 1.2, z + 2.5)),
                    ],
                    0.38,
                    "linha",
                    5,
                    Y,
                )
                m.ball(boot((f * 4, y + 0.2, z)), (0.62, 0.52, 0.64), "bronze", 6, 3, axes)
        for j in range(4):
            m.box(boot((0, -17 + 7 * j, 1.25)), (18.6, 4.2, 2.5), "sola", 0.42, axes)


def base(m):
    joints(m)
    torso(m)
    for s in (-1, 1):
        leg(m, s)
