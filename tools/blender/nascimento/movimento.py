"""Poses amostradas a 24 fps. Apenas testes de movimento, sem temporização de gameplay."""

from corpo import sat
from math import cos, pi, sin
from mathutils import Vector as V

HUMAN = {
    "Idle": 48,
    "Run": 16,
    "AA_Shoot": 16,
    "Q_Charge_Loop": 24,
    "Q_Fire": 18,
    "W_Throw": 21,
    "E_GroundDash": 14,
    "R_RoarTransform": 18,
    "Death": 35,
}
WOLF = {
    "Idle_Combat": 48,
    "Run_Predator": 16,
    "AA_Slash_L": 15,
    "AA_Slash_R": 15,
    "AA_FlashZigZag": 17,
    "Q_Jugular": 16,
    "W_Spin360": 22,
    "R_DragLoop": 16,
    "R_Slam": 19,
    "E_RollRevert": 22,
    "Death": 35,
}


def pulse(t, start, peak, stop):
    return sat((t - start) / (peak - start)) * (1 - sat((t - peak) / (stop - peak)))


def between(a, b, f):
    if type(a) in (tuple, list):
        return tuple(between(x, y, f) for x, y in zip(a, b))
    return a * (1 - f) + b * f


def idle(w, t):
    breath = sin(2 * pi * t)
    sway = sin(2 * pi * t - 0.92)
    o = V((0.68 * sway, 3.5 if w else 1, (-6.3 if w else -2.1) + 0.6 * breath))
    arms = {}
    for s in (-1, 1):
        if w:
            arms[s] = (
                (9 + s * 9 - breath * 1.5, -5 + s, 4),
                (-23 + s * 8 + breath * 2, 6.3, 7),
                (-40 + s * 4 + 2 * sway, -9, -s * 15),
                -9 - 5 * sway,
            )
        elif s < 0:
            arms[s] = ((11 + 2 * sway, 7, 0), (-32 + breath * 2, 8, 7), (-12 + sway * 2, 3, -2), 0)
        else:
            arms[s] = (
                (14 - 2 * sway, 12, 1),
                (-25 + 2 * breath, 13, -6),
                (-16 - 2 * sway, 4, 10),
                29 + 2 * breath,
            )
    return dict(
        spin=0,
        hips=-6 if w else -3,
        tilt=0,
        offset=o,
        feet={s: (s * (4 if w else 0.65), -s * (11 if w else 8.25), 0, 0, s * 3) for s in [-1, 1]},
        body=((8 if w else 2.5) - 1.32 * breath, (-9 if w else 6) + sway, 1.35),
        gaze=((-11 if w else -6) - 1.65 * sway, 3 + 2.68 * sin(2 * pi * t), -2 + sway),
        arms=arms,
    )


def run(w, t, drag=False):
    c = idle(w, t)
    phase = 2 * pi * t
    reach = 31 if w else 28
    lift = 29 if w else 26
    c["offset"] = V(
        (2.4 * sin(phase - 0.6), 4 if w else 1, (-10.5 if w else -7.6) - 3.5 * sin(phase * 2 - 0.49))
    )
    c["hips"] = 7 * cos(phase)
    c["tilt"] = 3.5 * sin(phase + 0.1)
    c["body"] = ((20 if w else 14) + 2.1 * sin(phase * 2 - 0.76), -12.4 * cos(phase), -3.67 * sin(phase))
    c["gaze"] = (-5 + 1.6 * sin(phase * 2), -3.1 * cos(phase), 1.7 * sin(phase))
    for s in [-1, 1]:
        a = (t + (0.5 if s < 0 else 0)) % 1
        contact = 0.365
        x = -s * (6 if w else 8)
        if a <= contact:
            y = reach * (2 * a / contact - 1)
            pitch = 0
            height = 0
        else:
            u = (a - contact) / (1 - contact)
            y = reach * cos(pi * u) + 10 * sin(2 * pi * u)
            height = lift * sin(pi * u) ** 1.6 * (1.08 + 0.31 * cos(pi * u))
            pitch = (29 if w else 46) * pulse(u, 0, 0.285, 0.74) - 6 * pulse(u, 0.67, 0.94, 1)
        c["feet"][s] = (x, y, height, pitch, s * 2)
        swing = cos(2 * pi * a - 0.62)
        if w:
            c["arms"][s] = (
                (20 + 37 * swing, -8, 5),
                (-14 + 35 * swing, 1, 8),
                (-28 + 35 * swing, -7, -8 * s),
                -13,
            )
            if drag:
                c["arms"][s] = (
                    (-58 + 7 * swing, -5, 0),
                    (-78 + 3 * swing, 21, -16),
                    (-71, 18, -15 * s),
                    24,
                )
        else:
            c["arms"][s] = (
                (21 + 38 * swing, 9, 7),
                (-44 + 39 * swing, 13, 12),
                ((-17 if s < 0 else -55) + 21 * swing, 6, -s * 11),
                0 if s < 0 else 45,
            )
    return c


def shoot(c, t, key):
    charge = key == "Q_Charge_Loop"
    strong = key != "AA_Shoot"
    aim = 1 if charge else pulse(t, 0, 0.24, 0.99)
    if 0.24 < t < 0.47:
        aim = 1
    elif not charge and t >= 0.47:
        aim = 1 - sat((t - 0.47) / 0.53)
    recoil = 0 if charge else pulse(t, 0.27, 0.38, 0.73) * (1.32 if strong else 0.89)
    tremor = sin(2 * pi * t)
    c["arms"][-1] = between(
        c["arms"][-1],
        (
            (-83 + recoil * 4, 17, -11),
            (-80 - recoil * 13 + 1.5 * tremor, 25, -10),
            (-33.1 - 15 * recoil + tremor, 0, 17.5),
            0,
        ),
        aim,
    )
    c["arms"][1] = between(c["arms"][1], ((1 + 3 * recoil, 3, 8), (-53, 19, 9), (-49, 11, -22), 46), aim)
    c["body"] = between(
        c["body"], (9 - 8 * recoil if strong else 5 - 6 * recoil, 24 + recoil * 6, -3), aim
    )
    c["gaze"] = between(c["gaze"], (-3 - 3 * recoil, -2, 2), aim)
    c["offset"] += V((1.64 * aim, -4 * aim + 6 * recoil, -3 * aim))


def slash(c, t, s, finish=False):
    wind = pulse(t, 0, 0.23, 0.49)
    slash = pulse(t, 0.22, 0.49, 0.93)
    through = pulse(t, 0.42, 0.61, 1)
    lean = pulse(t, 0.2, 0.53, 0.99)
    power = 1.27 if finish else 1.0
    c["body"] = (
        8 - 6 * wind + power * 16 * lean,
        -9 + s * (43 * wind - 42 * lean - 16 * through),
        1.35 + 9 * s * (wind - through),
    )
    c["gaze"] = (-11 + 12 * lean, 3 + s * (11 * wind - 13 * through), -2 + s * 8 * (wind - slash))
    c["hips"] += s * (14 * wind - 15 * through)
    c["offset"] += V((s * 5 * (wind - through), 6 * wind - 12 * lean, -5 * lean - 3 * wind))
    a = between(c["arms"][s], ((35, -31, 11), (-44, -9, 11), (-63, -13, 12 * s), -21), wind)
    a = between(a, ((-81, 20, 3), (-75, 37, 8), (-94, 15, -27 * s), -17), slash)
    c["arms"][s] = between(a, ((-70, 46, 0), (-53, 56, 10), (-53, 22, -64 * s), -7), through)
    c["arms"][-s] = between(c["arms"][-s], ((47, -23, 4), (33, -6, 3), (22, -7, 15 * s), -12), lean)


def pose(w, key, t):
    if key in ("Run", "Run_Predator", "R_DragLoop"):
        return run(w, t, key == "R_DragLoop")
    c = idle(w, t if key in ("Idle", "Idle_Combat", "Q_Charge_Loop") else 0)
    if key in ("AA_Shoot", "Q_Charge_Loop", "Q_Fire"):
        shoot(c, t, key)
    if key == "W_Throw":
        wind = pulse(t, 0, 0.3, 0.55)
        release = pulse(t, 0.3, 0.58, 1)
        c["arms"][1] = between(c["arms"][1], ((47, -49, 12), (-125, 1, 22), (-131, 4, 2), 47), wind)
        c["arms"][1] = between(c["arms"][1], ((-90, 20, 15), (-88, 27, 2), (-78, 8, -7), -23), release)
        c["body"] = (
            2.5 - 7 * wind + 15 * release,
            6 + 28 * wind - 35 * release,
            1.35 - 6 * wind + 4 * release,
        )
        c["offset"] += V((4 * wind, -6 * release, -4 * wind))
    if key == "E_GroundDash":
        p = pulse(t, 0, 0.39, 1)
        c["offset"] += V((0, -6 * p, -18 * p))
        c["body"] = (2.5 + 30 * p, 6 + 12 * p, 1.35 - 8 * p)
        c["arms"][-1] = between(c["arms"][-1], ((-38, 10, 9), (-70, 20, 6), (-27, 6, 12), 0), p)
        c["arms"][1] = between(c["arms"][1], ((48, -12, 0), (33, -4, 3), (23, -4, 14), 29), p)
    if key == "R_RoarTransform":
        gather = pulse(t, 0, 0.34, 0.65)
        roar = sat((t - 0.31) / 0.42)
        c["offset"] += V((0, 1.2, -11 * gather + 0.94 * roar))
        c["gaze"] = (-6 + 22 * gather - 24 * roar, 3, -2)
        c["body"] = (2.5 + 17 * gather - 12 * roar, 6, 1)
        for s in (-1, 1):
            c["arms"][s] = between(
                c["arms"][s], ((14, -24, 14), (-24, -26, 5), (-5, -18, 0), -9 if s > 0 else 0), roar
            )
    if key in ("AA_Slash_L", "AA_Slash_R", "Q_Jugular", "AA_FlashZigZag"):
        slash(c, t, 1 if key == "AA_Slash_L" else -1, key == "Q_Jugular")
        if key == "AA_FlashZigZag":
            c["offset"] += V((12 * sin(2 * pi * t), 0, -7 * sin(pi * t)))
            c["body"] = tuple(c["body"][i] + k * sin(2 * pi * t) for i, k in enumerate((2, -17, 14)))
        if key == "Q_Jugular":
            c["arms"][1] = between(
                c["arms"][1],
                ((-74, 15, 5), (-74, 26, -3), (-89, 8, -15), -22),
                pulse(t, 0.29, 0.43, 0.75),
            )
    if key == "W_Spin360":
        p = pulse(t, 0.06, 0.45, 0.97)
        c["spin"] = 360 * sat((t - 0.12) / 0.79) - 25 * pulse(t, 0, 0.14, 0.49)
        c["offset"].z -= 10 * p
        c["body"] = (8 + 4 * p, -9 + 25 * p, 1.35 + 8 * p)
        for s in (-1, 1):
            c["arms"][s] = between(c["arms"][s], ((5, -54, 0), (8, -56, 0), (-7, -54, 7 * s), -6), p)
    if key == "R_Slam":
        up = pulse(t, 0, 0.33, 0.58)
        down = pulse(t, 0.32, 0.58, 1)
        c["offset"] += V((0, -5 * down, 5 * up - 21 * down))
        c["body"] = (8 - 20 * up + 28 * down, -9 + 9 * down, 1.35)
        c["gaze"] = (-11 - 19 * up + 31 * down, 3, -2)
        for s in (-1, 1):
            c["arms"][s] = between(c["arms"][s], ((-94, 15, 0), (-133, 26, 5), (-145, 9, 0), 20), up)
            c["arms"][s] = between(c["arms"][s], ((-33, 9, 3), (-24, 8, 0), (-28, 9, 2), -14), down)
    if key == "E_RollRevert":
        fold = pulse(t, 0, 0.33, 1)
        if 0.33 < t < 0.68:
            fold = 1
        if t >= 0.68:
            fold = 1 - sat((t - 0.68) / 0.32)
        c["offset"].z -= 29 * fold
        c["body"] = (8 + 44 * fold, -9 + 20 * fold, 1.35)
        c["gaze"] = (-11 + 58 * fold, 3, 0)
        for s in (-1, 1):
            c["feet"][s] = (4 * s, -s * (11 - 6 * fold), 8 * fold, 4 * fold, s * 3)
            c["arms"][s] = between(c["arms"][s], ((-6, 8, 5), (-100, 24, 8), (-120, 9, 0), 22), fold)
        c["roll"] = -360 * sat((t - 0.22) / 0.57)
    if key == "Death":
        hit = pulse(t, 0, 0.19, 0.54)
        p = sat((t - 0.19) / 0.61)
        c["offset"] += V((0, 3 * hit, -23 * p))
        c["hips"] += 10 * p
        c["body"] = (6 - 21 * hit + 10 * p, 4 + 16 * hit - 15 * p, 7 * hit + 6 * p)
        c["gaze"] = (-5 - 21 * hit + 14 * p, 3 + 21 * p, 4 + 16 * p)
        for s in (-1, 1):
            c["arms"][s] = between(c["arms"][s], ((2, -24, 0), (7, -6, 0), (4, -11, 7 * s), 0), p)
        c["roll"] = -87 * p
    return c
