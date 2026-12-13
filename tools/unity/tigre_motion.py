"""Animation curves for the game rig, sampled at 60 Hz in Blender.

Coordinates use the same drawing scale as rig.py. +X is the fighter's left,
-Y is forward and Z is up. Angles below are art direction for this skeleton.
"""
from dataclasses import dataclass
from math import cos, pi, radians, sin, sqrt

from mathutils import Matrix, Quaternion, Vector as V

from rig import Rig, align, clamp, qx, qy, qz, smooth, solve

FPS = 60
# Last frame, inclusive. The importer keeps one take per track.
CLIPS = dict(Idle_Combat=60, Run=48, AA1_JabCross=34, LowKick=36, Knee=32,
             Teep=46, Elbow=29, Drag=36, Clinch=90, Throw=32, Finish=33,
             FlyingKnee=27, ClinchKnees=34, GuardMove=48, Rush=48)

TRAVEL = ('Run', 'GuardMove', 'Rush')

X, DOWN, FRONT = V((1, 0, 0)), V((0, 0, -1)), V((0, -1, 0))


def ramp(t, a, b):
    return smooth((t-a)/(b-a))


def pulse(t, enter, full, leave, done):
    return ramp(t, enter, full) * (1-ramp(t, leave, done))


def curve(t, keys):
    """Shape-preserving cubic between poses. No easing to a stop at passing keys."""
    if t <= keys[0][0]:
        return keys[0][1:]
    if t >= keys[-1][0]:
        return keys[-1][1:]
    i = next(i for i in range(len(keys)-1) if keys[i+1][0] >= t)
    a, b = keys[i], keys[i+1]
    dt = b[0]-a[0]
    u = (t-a[0])/dt

    def tangent(j, axis):
        if j == 0 or j == len(keys)-1:
            return 0.
        before, at, after = keys[j-1:j+2]
        x = (at[axis]-before[axis])/(at[0]-before[0])
        y = (after[axis]-at[axis])/(after[0]-at[0])
        return 2*x*y/(x+y) if x*y > 0 else 0.

    return tuple(a[j] + (b[j]-a[j])*smooth(u) + dt*u*(1-u)*(
        (1-u)*tangent(i, j) - u*tangent(i+1, j)) for j in range(1, len(a)))


# Shoulder pitch, forearm pitch, spread, inward arc, forearm roll and
# finger relaxation. The shoulder changes direction before the wrist.
# The open fist trails for a few frames past the opposite heel strike.
WALK_ARMS = {
    True: [
        (0, -23, 32, .43, .14, 40, .10),
        (4, -28, 23, .48, .12, 37, .14),
        (8, -24, 21, .51, .10, 36, .16),
        (13, -13, 45, .49, .18, 43, .10),
        (20, 4, 89, .40, .48, 54, .04),
        (26, 12, 109, .36, .62, 63, .025),
        (29, 11, 112, .36, .61, 62, .03),
        (34, 6, 99, .37, .48, 58, .04),
        (41, -10, 63, .41, .28, 52, .07)],
    False: [
        (0, 12, 57, .43, .30, 37, .09),
        (3, 15, 64, .41, .32, 43, .07),
        (6, 13, 66, .42, .30, 43, .06),
        (13, -2, 37, .49, .17, 34, .11),
        (20, -27, 5, .60, -.05, 21, .24),
        (26, -38, -15, .66, -.17, 16, .38),
        (30, -34, -19, .64, -.16, 17, .42),
        (36, -22, -4, .61, -.12, 24, .36),
        (43, -1, 34, .52, .06, 31, .17)]
}


def walk_arm(lead, f):
    poses = WALK_ARMS[lead]
    n = CLIPS['Run']
    return curve(f % n, [(poses[-1][0]-n, *poses[-1][1:])] + poses +
                 [(p[0]+n, *p[1:]) for p in poses[:2]])


# Pelvic turn, thoracic turn, forward inclination, side bend, weight shift XYZ.
# The pelvis leads the shoulders. The arms, soles and gaze have their own keys.
GUARD = (-17, -23, 8, 1, 0, -2, -43)
TIE = (-5, -7, 19, 1, 5, -74, -50)
BODY = {
    'AA1_JabCross': [
        (0, *GUARD), (2, -13, -19, 7, 0, -6, 4, -52),
        (4, -28, -35, 10, -3, 6, -26, -49),
        (6, -27, -45, 13, -5, 14, -42, -46),
        (8, -19, -43, 13, -3, 18, -40, -49),
        (10, -5, -30, 10, 0, 22, -29, -57),
        (13, 22, 5, 11, 3, 31, -44, -55),
        (16, 34, 38, 15, 7, 34, -66, -48),
        (17.5, 32, 43, 17, 6, 32, -70, -47),
        (20, 23, 40, 16, 4, 29, -63, -51),
        (24, -10, 6, 12, 1, 15, -26, -54),
        (29, -20, -25, 7, -1, -6, 4, -46), (34, *GUARD)],
    'LowKick': [
        (0, *GUARD), (3, -24, -15, 9, -5, 14, -9, -64),
        (6, 3, -28, 5, 4, 66, -40, -47),
        (9, 32, -8, -4, 13, 90, -69, -27),
        (13, 56, 19, -10, 12, 85, -85, -18),
        (15, 64, 31, -10, 10, 88, -93, -22),
        (18, 57, 35, -7, 7, 93, -83, -29),
        (22, 26, 10, -4, 9, 100, -56, -37),
        (27, -12, -18, 7, 6, 50, -23, -52),
        (31, -22, -27, 11, 0, -5, 3, -60), (36, *GUARD)],
    'Teep': [
        # Sit into the support leg, rock back under the guard, then send
        # the belt line forwards under the shoulders to drive the sole.
        (0, *GUARD), (3, -20, -21, 13, -2, 25, 5, -64),
        (6, -9, -15, 0, 1, 66, 13, -49),
        (10, 0, -9, -31, 4, 95, 5, -20),
        (13, 4, -8, -39, 4, 100, -12, -14),
        (16, 7, -8, -42, 3, 102, -46, -5),
        (19, 10, -9, -45, 2, 105, -91, 7),
        (23, 12, -11, -44, 2, 106, -114, 13),
        (26, 11, -10, -41, 2, 104, -109, 10),
        (30, 5, -10, -24, 4, 99, -64, -14),
        (33, -1, -13, -8, 4, 95, -28, -31),
        (37, -12, -22, 7, 3, 61, -12, -44),
        (40, -20, -27, 12, 0, 12, 2, -65),
        (43, -19, -24, 9, 0, -3, 1, -51), (46, *GUARD)],
    'Knee': [
        (0, *GUARD), (3, -24, -17, 13, -3, 20, -17, -63),
        (7, 4, -24, 4, 5, 81, -60, -37),
        (10, 27, -6, -6, 9, 98, -118, -13),
        (13, 34, 5, -9, 5, 85, -143, -9),
        (16, 28, 1, -5, 4, 87, -129, -10),
        (21, 7, -15, 5, 3, 77, -73, -28),
        (27, -22, -28, 12, 0, 8, -5, -63), (32, *GUARD)],
    'Elbow': [
        (0, *GUARD), (3, -27, -37, 10, -5, -17, 5, -64),
        (6, 3, -22, 11, 0, 14, -24, -61),
        (9, 33, 20, 15, 5, 34, -57, -50),
        (12, 42, 56, 16, 7, 39, -72, -43),
        (15, 30, 67, 14, 9, 35, -59, -49),
        (20, -5, 16, 12, 3, 21, -20, -57),
        (25, -21, -26, 7, -1, -4, 4, -49), (29, *GUARD)],
    'Drag': [
        (0, *GUARD), (6, -17, -14, 9, 1, 0, -2, -43),
        (14, -17, -6, 7, -7, 0, -2, -43),
        (20, -17, -9, -3, -5, 0, -2, -43),
        (28, -17, -21, 4, -1, 0, -2, -43), (36, *GUARD)],
    'Clinch': [
        (0, *GUARD), (5, 5, 4, 21, 4, 24, -78, -61), (11, *TIE),
        # Maintain the grip for the full 1.5 s including transfer, small neck
        # pulls and re-bracing. The feet stay planted after the entry step.
        (19, 2, 4, 22, -4, 25, -87, -61),
        (30, -10, -13, 16, 3, -9, -65, -43),
        (40, *TIE),
        (50, 1, -1, 23, -3, 19, -80, -63),
        (63, -9, -15, 18, 5, -13, -61, -47),
        (76, 3, 6, 16, -2, 18, -79, -41),
        (84, -1, -2, 21, -1, 10, -83, -56), (90, *TIE)],
    'Throw': [
        (0, *TIE), (4, -21, -24, 12, -7, -12, -34, -77),
        (8, 34, 11, 16, 4, 28, -74, -56),
        (11, 45, 48, 23, 10, 45, -101, -39),
        (15, 38, 59, 24, 11, 46, -91, -45),
        (22, 0, 14, 16, 3, 18, -42, -61),
        (28, -21, -26, 7, 0, -4, 3, -48), (32, *GUARD)],
    'Finish': [
        (0, *TIE), (4, -26, -39, 6, -8, -20, -31, -42),
        (8, 11, -19, 12, -5, 16, -56, -47),
        (11, 41, 30, 22, 7, 41, -84, -59),
        (14, 46, 60, 29, 13, 50, -96, -72),
        (17, 37, 70, 31, 16, 57, -85, -80),
        (23, -2, 12, 18, 3, 14, -29, -62),
        (29, -22, -27, 6, 0, -6, 4, -40), (33, *GUARD)],
    'FlyingKnee': [
        (0, *GUARD), (2, -23, -18, 17, -1, 14, -30, -71),
        (6, 7, -29, 10, 5, 32, -54, -18),
        (10, 29, -13, 2, 8, 15, -107, -7),
        (14, 38, 8, -6, 4, 5, -168, -16),
        (18, 21, 11, 6, 5, 23, -98, -35),
        (22, -7, -13, 18, 4, 21, -45, -79), (27, *GUARD)],
    'ClinchKnees': [
        (0, *TIE), (2, 1, -15, 16, 2, 40, -72, -63),
        (5, 25, -5, 3, 7, 88, -125, -18),
        (7, 27, 1, 2, 6, 88, -127, -18),
        (10, 3, -16, 15, 5, 82, -72, -59),
        (12, 10, -20, 13, 7, 94, -78, -54),
        (15, 34, 2, 0, 6, 87, -139, -12),
        (17, 35, 8, -5, 5, 81, -153, -8),
        (20, 23, 4, 0, 5, 89, -128, -20),
        (25, 0, -9, 13, 3, 71, -60, -43),
        (30, -21, -27, 14, 0, -1, 2, -65), (34, *GUARD)]
}

# Frames, heading, elevation of the femur, axial roll, knee flexion, instep angle.
# These are independent of the trajectory of the supporting shoe.
SWING = {
    'LowKick': [
        (3, -29, 17, 4, 60, 9), (6, -50, 40, 22, 87, 28),
        (9, -44, 62, 42, 71, 44), (11, -25, 73, 58, 44, 47),
        (13, -12, 79, 74, 25, 47), (15, -6, 80, 79, 21, 49),
        (17, -5, 77, 77, 26, 47), (20, -21, 66, 61, 57, 39),
        (23, -32, 52, 34, 84, 33),
        (26, -37, 38, 10, 83, 24), (30, -19, 17, 0, 58, 8)],
    'Teep': [
        (0, -26, 24, 0, 54, -7), (3, -22, 36, 0, 75, 0), (6, -16, 76, 0, 101, 6),
        (8, -8, 112, 0, 119, -3), (11, -3, 138, 0, 127, -18),
        (13, -1, 143, 0, 117, -21), (16, 0, 141, 0, 97, -22),
        (23, 0, 99, 0, 14, -3), (26, 0, 102, 0, 18, -3),
        (30, -2, 133, 0, 110, -17), (32, -5, 125, 0, 121, -5),
        (35, -14, 83, 0, 106, 12), (38, -23, 33, 0, 76, 14),
        (41, -23, 24, 0, 54, 1)],
    'Knee': [
        (3, -22, 18, 0, 58, 12), (7, -24, 61, 8, 114, 41),
        (10, -13, 105, 2, 127, 47), (13, -10, 119, -4, 124, 51),
        (15, -8, 117, -4, 123, 49), (19, -11, 93, 3, 119, 42),
        (24, -22, 39, 7, 90, 32), (27, -21, 17, 3, 58, 8)],
    'FlyingKnee': [
        (1, -20, 18, 0, 62, 7), (6, -19, 80, 8, 121, 41),
        (11, -4, 107, 3, 127, 47), (14, 2, 115, 0, 122, 49),
        (18, -10, 76, 1, 116, 38), (22, -23, 22, 2, 60, 8)],
    'ClinchKnees': [
        (0, -21, 22, 5, 61, 9), (3, -14, 73, 4, 110, 28),
        (5, -12, 112, 1, 117, 43), (7, -9, 104, 4, 123, 45),
        (10, -23, 43, 6, 111, 32), (12, -19, 55, 4, 116, 37),
        (16, -7, 118, 0, 122, 48), (18, -6, 115, 1, 118, 44),
        (22, -19, 76, 5, 113, 34), (26, -24, 26, 4, 90, 23),
        (29, -18, 18, 0, 61, 8)]
}


# During the push, follow the front of the sole in the sagittal plane.
# Local metres along the line of attack, height, and boot pitch in degrees.
TEEP_DRIVE = [
    (13, .720, .866, -47), (15, .810, 1.023, -64),
    (16, .894, 1.047, -69), (18, 1.068, 1.057, -77),
    (20, 1.201, 1.061, -82), (23, 1.254, 1.062, -87),
    (26, 1.241, 1.055, -86), (27, 1.213, 1.04, -84),
    (28, 1.138, 1.028, -76),
    (30, .834, .936, -47), (31, .740, .815, -32)
]


@dataclass
class Step:
    yaw: float
    pitch: float = 0
    x: float = 0
    y: float = 0
    lift: float = 0
    advance: float = 0
    toe_pitch: float = 0


def footwork(move, f, side):
    """Turn about the ball of the stance foot. Never key a sideways ankle slide."""
    front = side > 0
    base = Step(7) if front else Step(-27, 4)
    if move in ('AA1_JabCross', 'Elbow', 'Finish', 'Throw'):
        start, peak, hold, end = {
            'AA1_JabCross': (7, 16, 18, 29), 'Elbow': (3, 11, 14, 23),
            'Finish': (4, 12, 16, 27), 'Throw': (4, 10, 14, 26)
        }[move]
        turn = pulse(f, start, peak, hold, end)
        if front:
            base.yaw += (7 if move == 'AA1_JabCross' else 14)*turn
            base.pitch += 3*turn
        else:
            base.yaw += (49 if move == 'AA1_JabCross' else 58)*turn
            base.pitch += (22 if move == 'AA1_JabCross' else 27)*pulse(
                f, start-1, peak-2, hold+1, end+1)
            if move == 'AA1_JabCross':
                base.pitch += 7*pulse(f, 0, 4, 6, 10)
    elif move in SWING:
        if front:
            turn, pitch, a, b, c, d = {
                'LowKick': (91, 24, 3, 14, 16, 30),
                'Teep': (12, 12, 5, 17, 26, 38),
                'Knee': (31, 22, 4, 12, 15, 25),
                'ClinchKnees': (22, 16, 0, 5, 18, 28),
                'FlyingKnee': (12, 19, 1, 5, 15, 22)
            }[move]
            base.yaw += turn*pulse(f, a, b, c, d)
            base.pitch = pitch*pulse(f, a-1, b-2, c+2, d)
            if move == 'ClinchKnees':
                base.pitch += 8*pulse(f, 12, 16, 18, 23) - 10*pulse(f, 7, 10, 11, 14)
        else:
            start, end = SWING[move][0][0], SWING[move][-1][0]
            if move == 'Teep':
                base.pitch += 19*pulse(f, start, start+4, end-4, end+2)
            else:
                release = start + (2.25 if move == 'ClinchKnees' else 1)
                base.pitch += 24*pulse(f, max(0, start-2), release, end-2, end+1)
            base.yaw += 10*pulse(f, start, start+3, end-4, end+2)
    # Land the rear foot under the hip in the clinch. Keep that shorter
    # stance while turning, then *step* it back rather than sliding the sole.
    if not front:
        if move == 'Clinch':
            base.advance = ramp(f, 0, 8)
        elif move in ('Finish', 'Throw'):
            base.advance = 1-ramp(f, 17, 28)
        elif move == 'ClinchKnees':
            base.advance = 1-ramp(f, 3, 9)
        base.pitch += 6*base.advance
        if move != 'ClinchKnees':
            base.lift = 20*sin(pi*base.advance)
    return base


def core(move, f):
    if move == 'Idle_Combat':
        a = 2*pi*f/CLIPS[move]
        return (-17+2*sin(a), -23+3*sin(a-.26), 8+1.1*sin(a), 1+1.4*sin(a),
                9*sin(a), -2+7*sin(a+.18), -49+6*cos(a))
    if move in TRAVEL:
        a = 2*pi*f/CLIPS[move]
        # All three cycles share a left heel strike on 0 and right on 24.
        # Let the chest arrive after the sole. The lead shoulder stays ahead
        # on a guarded advance, while the rear arm can still take the load.
        turn = cos(a-.34) + .075*sin(2*a-.18)
        load = sin(a-.29)
        dip = sin(2*a-.10)
        if move == 'GuardMove':
            chest, lean, roll = -17+9*turn, 12+1.35*dip, -.4-3.3*load
        elif move == 'Rush':
            chest, lean, roll = -3+18*turn, 22+2*dip, -4*load
        else:
            chest = -10 + 13*turn + 1.6*cos(2*a-.8)
            lean = 7 + 1.5*dip - .85*sin(a-.3)
            roll = -1.2 - 3.35*load + 1.05*sin(2*a-.5)
        if move == 'Rush':
            # Load after impact, push off, then recover the trailing shin.
            return (-13*cos(a+.12), chest, lean, roll, 14*sin(a+.12),
                    0, -28-13*cos(2*a-1.54))
        return (-13*cos(a+.12), chest, lean, roll, 19*sin(a+.12),
                0, -23-8*cos(2*a-.55))
    return curve(f, BODY[move])

class MotionRig(Rig):
    def __init__(self, obj, body):
        self.ob, self.b, self.r, self.rest = obj, {}, {}, {}
        self.k = obj.data.bones['Thigh.L'].head_local.x / 49
        self.floor = 425 + obj.data.bones['Hips'].head_local.z / self.k
        self.soles = {}
        for bone in obj.data.bones:
            self.r[bone.name] = (bone.parent.name if bone.parent else None,
                                 bone.head_local.copy(), bone.tail_local.copy())
            self.rest[bone.name] = bone.matrix_local.copy()
        for s, suffix in [(1, '.L'), (-1, '.R')]:
            # The glTF stores joint positions, not the original bone lengths.
            for first, last in [('Clavicle', 'UpperArm'), ('UpperArm', 'Forearm'),
                                ('Forearm', 'Hand'), ('Thigh', 'Shin'), ('Shin', 'Foot'),
                                ('Foot', 'Toe')]:
                name = first+suffix
                self.r[name] = (*self.r[name][:2], self.start(last+suffix))
            name = 'Hand'+suffix
            self.r[name] = (*self.r[name][:2], self.p((273*s, -30, 450)))
            toe = body.vertex_groups['Toe'+suffix].index
            sole = []
            for v in body.data.vertices:
                if v.co.z > .072 or v.co.x*s < 0:
                    continue
                w = sum(g.weight for g in v.groups if g.group == toe)
                sole.append((v.co - self.start('Toe'+suffix), w))
            self.soles[suffix] = sole
        self.teep_sole = self.d('Foot.R') + self.pivot(-1)

    def pivot(self, side):
        return V((side*1.5, -15, -22))*self.k

    def stride(self, side):
        # 4.8 map units/s, a 1.90 m character scaled to four map units.
        cycle = CLIPS['Run']
        p = (self.f/cycle + (0 if side > 0 else .5)) % 1
        travel = 4.8 * 1.90/4 * cycle/FPS / self.k
        plant, release = -191, 26/cycle
        if self.move == 'Rush':
            # Keep the original heel and speed through contact. Unload 3.5
            # frames before the next step, recover high, then reach forward.
            toe_off = 20.5/cycle
            y = plant + travel*p
            if p > toe_off:
                y, = curve(p, [(toe_off-.04, plant+travel*(toe_off-.04)),
                               (toe_off, plant+travel*toe_off), (.52, 249),
                               (.574, 272), (.65, 225), (.72, 119), (.80, -42),
                               (.88, -179), (.94, -215), (1, plant), (1.06, plant+travel*.06)])
            pitch, lift, arc, curl = curve(p, [
                (-.06, -15, 11, 0, 0), (0, -12, 0, 0, 0), (.085, 0, 0, 0, 0),
                (.25, 0, 0, 0, 0), (.34, 12, 0, 0, 0), (.385, 28, 0, 0, 0),
                (toe_off, 46, 0, 0, 0), (.51, 61, 26, 4, 22),
                (.60, 69, 67, 9, 55), (.675, 56, 88, 12, 55),
                (.757, 32, 72, 13, 32), (.837, 1, 48, 7, 1),
                (.90, -11, 23, 2, 0), (.94, -15, 11, 0, 0),
                (1, -12, 0, 0, 0), (1.085, 0, 0, 0, 0)])
            return Step(side*(7-.4*arc), pitch, side*(65+arc), y, lift, toe_pitch=curl)
        # Roll heel to ball with two frames of double support. The extra
        # keys on either side continue the ground speed through the seam.
        y = plant + travel*p
        if p > release:
            y, = curve(p, [(release-.04, plant+travel*(release-.04)),
                           (release, plant+travel*release), (.586, 275),
                           (.64, 247), (.71, 160), (.79, 15), (.875, -151),
                           (.934, -203), (.95, -210), (1, plant), (1.06, plant+travel*.06)])
        pitch, lift, arc, curl = curve(p, [
            (-.05, -14, 7, 0, 0), (0, -12, 0, 0, 0), (.102, 0, 0, 0, 0),
            (.32, 0, 0, 0, 0), (.43, 10, 0, 0, 0), (.5, 25.5, 0, 0, 0),
            (release, 40, 0, 0, 0), (.602, 51, 11, 3, 11),
            (.69, 37, 23, 8, 25), (.77, 15, 16, 10, 15),
            (.832, 0, 20, 7, 0), (.881, -9, 13, 3, 0),
            (.95, -14, 7, 0, 0), (1, -12, 0, 0, 0), (1.102, 0, 0, 0, 0)])
        return Step(side*(7-.4*arc), pitch, side*(65+arc), y, lift, toe_pitch=curl)

    def ground(self, s, suffix, step):
        k = self.k
        yaw = qz(step.yaw)
        boot = yaw @ qx(step.pitch)
        toe = yaw @ qx(min(step.pitch, 0))
        pivot = self.pivot(s)
        offset = self.d('Foot'+suffix)
        if self.move in TRAVEL:
            ankle = V((step.x, step.y, 0))*k
            if step.pitch < 0:
                heel = V((-s*5, 69, -116))*k
                ankle += yaw @ heel - boot @ heel
            else:
                toe = yaw @ qx(step.toe_pitch)
                ankle += yaw @ (offset+pivot) - boot @ offset - toe @ pivot
        else:
            # Inverse of a rotation around a stationary point just below the
            # toe joint. The heel describes an arc, with the forefoot still flat.
            x, y, neutral = (133, -88, 7) if s > 0 else (-133, 99, -27)
            x += 15*step.advance
            y -= 77*step.advance
            anchor = V((x, y, 116))*k + qz(neutral) @ (offset+pivot)
            ankle = anchor - toe @ pivot - boot @ offset
        foot_z, toe_z = boot.to_matrix()[2].copy(), toe.to_matrix()[2].copy()
        low = min(foot_z.dot(v)*(1-w)+toe_z.dot(v)*w for v,w in self.soles[suffix])
        ankle.z = step.lift*k - low - foot_z.dot(offset)
        return ankle, boot, toe

    def teep_drive(self, hip, thigh, shin, upper, lower, instep):
        # Lift first. Once the knee is folded, solve from the shoe back to
        # the hip so the last part of the push does not swing upwards.
        amount = pulse(self.f, 13, 16, 28, 31)
        if not amount:
            return upper, lower, instep
        reach, height, pitch = curve(self.f, TEEP_DRIVE)
        boot = qx(pitch)
        pad = V((.104, -reach, height))
        ankle = pad - boot @ self.teep_sole
        knee, ankle = solve(hip, ankle, thigh.length, shin.length, V((-.027, 0, 1)))
        a, b = knee-hip, ankle-knee
        hinge = a.cross(b).normalized()
        return (upper.slerp(align(thigh, X, a, hinge), amount),
                lower.slerp(align(shin, X, b, hinge), amount),
                instep.slerp(boot, amount))

    def legs(self, s, suffix, step, contact):
        k = self.k
        hip = self.b['Hips'] @ self.start('Thigh'+suffix)
        thigh = self.d('Thigh'+suffix)
        shin = self.d('Shin'+suffix)
        ankle, boot, toe = contact
        pelvis = self.b['Hips'].to_quaternion()
        # Keep the bent knee travelling in the direction of the supporting foot.
        knee_dir = qz(.82*step.yaw+.18*self.yaw) @ V((s*.12, -1, 0))
        knee, target = solve(hip, ankle, thigh.length, shin.length, knee_dir)
        normal = (knee-hip).cross(target-knee).normalized()
        upper = align(thigh, X, knee-hip, normal)
        lower = align(shin, X, target-knee, normal)
        air = 0
        if s < 0 and self.move in SWING:
            path = SWING[self.move]
            t0, t1 = path[0][0], path[-1][0]
            lift, land = (5.5, 5) if self.move == 'Teep' else (3.5 if self.move == 'ClinchKnees' else 3, 4)
            air = pulse(self.f, t0, t0+lift, t1-land, t1)
            heading, height, bank, bend, extension = curve(self.f, path)
            rotation = qz(heading) @ qx(-height) @ qz(bank)
            shank = rotation @ qx(bend)
            upper = upper.slerp(align(thigh, X, rotation @ DOWN, rotation @ X), air)
            lower = lower.slerp(align(shin, X, shank @ DOWN, shank @ X), air)
            instep = shank @ qx(extension)
            if self.move == 'Teep':
                upper, lower, instep = self.teep_drive(hip, thigh, shin, upper, lower, instep)
            boot = boot.slerp(instep, air)
            toe = toe.slerp(instep, air)
        elif s > 0 and self.move == 'FlyingKnee':
            air = pulse(self.f, 3, 8, 15, 22)
            angle = qz(17) @ qx(17)
            shank = angle @ qx(64)
            upper = upper.slerp(align(thigh, X, angle @ DOWN, angle @ X), air)
            lower = lower.slerp(align(shin, X, shank @ DOWN, shank @ X), air)
            instep = shank @ qx(34)
            boot = boot.slerp(instep, air)
            toe = toe.slerp(instep, air)
        if air:
            # The unloaded foot must clear the floor through take-off *and*
            # landing. Test actual skinned sole vertices before re-solving IK.
            a, b = upper @ thigh, lower @ shin
            ball = boot @ self.d('Foot'+suffix)
            minimum = (hip + a + b + ball).z + min(
                (boot @ v).z*(1-w)+(toe @ v).z*w for v,w in self.soles[suffix])
            # A little extra clearance through the curved travel between
            # baked frames, especially when attacking straight from the tie.
            amount = .032 if self.move == 'ClinchKnees' else .009
            clearance = .038*air + amount*sin(pi*air)
            if minimum < clearance:
                goal = hip + a + b
                goal.z += clearance - minimum
                knee, target = solve(hip, goal, thigh.length, shin.length, a)
                upper = a.rotation_difference(knee-hip) @ upper
                lower = b.rotation_difference(target-knee) @ lower
        self.put('Thigh'+suffix, upper)
        self.put('Shin'+suffix, lower)
        self.put('Knee'+suffix, upper.slerp(lower, .5))
        self.put('Foot'+suffix, boot)
        self.put('Toe'+suffix, toe)

        # Keep the existing inner lining behind the thigh and lift the hem
        # in the hip's own frame, including when the pelvis turns sideways.
        direction = (upper @ thigh).normalized()
        rise = clamp((direction.dot(pelvis @ FRONT) - .51)/.48)
        rise = max(rise, air*clamp((direction.z+.86)*1.14))
        self.put('Liner'+suffix, upper)
        center = self.start('Liner'+suffix)
        self.b['Liner'+suffix] = (Matrix.Translation(pelvis @ V((0, -13.5, -27))*k*rise)
                                  @ self.b['Liner'+suffix] @ Matrix.Translation(center)
                                  @ Matrix.Scale(.32, 4) @ Matrix.Translation(-center))
        self.put('Shorts'+suffix, pelvis.slerp(upper, .45+.15*rise),
                 hip+pelvis @ V((0, -25, 10))*k*rise)
        hem = self.b['Hips'] @ self.start('Hem'+suffix)
        self.put('Hem'+suffix, pelvis @ qx(-rise*20),
                 hem+pelvis @ V((s*6, -11, 19))*k*rise)

    def arms(self, s, suffix):
        f, move, k = self.f, self.move, self.k
        lead = s > 0
        turn = 0
        if not lead and move in ('Elbow', 'Finish'):
            turn = pulse(f, 2, 9, 14, 24) if move == 'Elbow' else pulse(f, 2, 10, 16, 27)
        grip = {'Clinch': ramp(f, 0, 9), 'Throw': 1-ramp(f, 13, 24),
                'ClinchKnees': 1-ramp(f, 17, 28), 'Finish': 1-ramp(f, 3 if lead else 0, 13 if lead else 5)}.get(move, 0)
        chest = self.b['Chest'].to_quaternion()
        punch = recover = shoulder_drive = 0
        if move == 'AA1_JabCross':
            recover = pulse(f, 10, 16.7, 19, 26) if lead else pulse(f, 2, 5.4, 7.25, 12)
            shoulder_drive = pulse(f, 1, 5, 7, 11) if lead else pulse(f, 9, 16, 18, 25)
            punch = pulse(f, 2, 5.7, 7.25, 12) if lead else pulse(f, 11.3, 18.5, 19.75, 26)
        protraction = 4 + 15*shoulder_drive + 10*grip + 9*turn
        lift = 3 + 10*shoulder_drive + 7*turn + 5*grip
        if move in TRAVEL:
            phase = 2*pi*f/CLIPS[move]
            # Offset the shoulder, elbow, wrist and fist reversals in time.
            drive = -s*cos(phase-.38)
            trail = -s*cos(phase-.66)
            protraction = -1.5 + 4*drive + 2*s
            lift = 3.8 - 3.2*s*sin(phase-.63) + 1.4*s + 1.55*drive
            if move == 'GuardMove':
                protraction = 3 + 2.7*drive + 2*s
                lift += 2.1*s
            elif move == 'Rush':
                protraction = 1 + 6*drive
        self.put('Clavicle'+suffix, chest @ qz(-s*protraction) @ qy(-s*lift))
        shoulder = self.end('Clavicle'+suffix)
        neck = self.pos('Neck')
        u, v = self.d('UpperArm'+suffix), self.d('Forearm'+suffix)
        guard = V((s*(83+3*s), -125-15*s, -20-10*s+4*self.breath))
        guard += V((-s*10, 17, 18))*recover
        pole = V((s*.84, .04, -1))
        target = neck+guard*k
        # Retain a bent guard as the opposite shoulder comes forward.
        if (target-shoulder).length > .346:
            target = shoulder + (target-shoulder).normalized()*.346
        hand = V((-s*.36, -.45, .86)).normalized()
        pronation = 70 - 18*grip
        if move in TRAVEL:
            # The left hand floats higher; the heavy right passes the seam.
            # Angles are measured from vertically down, in the travel plane.
            drag = s*sin(phase-.48)
            relax = .04
            if move == 'Run':
                shoulder_arc, fore_arc, outside, inside, pronation, relax = walk_arm(lead, f)
            elif move == 'GuardMove':
                shoulder_arc = -3 + 11*drive if lead else -13 + 19*drive
                fore_arc = 116+12*trail if lead else 79+31*trail
                inside = .58+.10*trail if lead else .33+.24*trail
                outside = .51 if lead else .415
                pronation = 60+7*trail if lead else 45+13*trail
            elif move == 'Rush':
                shoulder_arc = -22+37*drive
                fore_arc = 64+46*trail
                outside, inside = .39-.05*drive, .17+.31*trail
                pronation = 45+13*trail
            pitch, fold = radians(shoulder_arc), radians(fore_arc)
            pole = V((s*outside, -sin(pitch), -cos(pitch))).normalized()
            fore = V((-s*inside, -sin(fold), -cos(fold))).normalized()
            target = shoulder + pole*u.length + fore*v.length
            hand = fore + V((-s*.075, .07*drag, -.08+.07*drive))
        elif move == 'AA1_JabCross':
            # Scapular reach comes before the last few degrees of extension.
            reach = V((-s*.18, -1, .14 if lead else .18)).normalized()
            target = target.lerp(shoulder+reach*(u.length+v.length)*.994, punch)
            pole = pole.lerp(V((s*.34, .1, -1)), punch)
            hand = hand.lerp(reach, punch)
            pronation += 78*punch
        elif move in ('LowKick', 'Teep', 'Knee', 'FlyingKnee'):
            balance = {
                'LowKick': (4, 14, 16, 29), 'Teep': (7, 20, 25, 39),
                'Knee': (4, 12, 15, 25), 'FlyingKnee': (1, 10, 15, 24)
            }[move]
            w = pulse(f, *balance)
            if lead:
                target += V((-20, 17, 29))*k*w
                if move == 'Teep':
                    target += V((-9, 18, -7))*k*pulse(f, 4, 12, 26, 37)
            else:
                if move == 'LowKick':
                    # Counter-sweep the strong-side arm during hip turnover.
                    x, y, z = curve(f, [(0, -50, -130, 0), (7, -80, -160, -11),
                                        (13, -151, -10, -92), (17, -123, 97, -101),
                                        (23, -114, -23, -94), (29, -47, -118, -7)])
                    target = target.lerp(shoulder+V((x, y, z))*k, w)
                    pole = pole.lerp(V((-.15, .78, .31)), w)
                    pronation += 11*w
                elif move == 'Teep':
                    # The open side balances the forward leg. Draw the
                    # elbow along the flank and keep the other hand high.
                    sweep = pulse(f, 4, 10, 32, 40)
                    arc = curve(f, [(6, 4, -136, 34), (10, -34, -162, -8),
                                    (14, -61, -142, -68), (18, -56, -92, -153),
                                    (22, -44, -43, -194), (25, -45, -33, -195),
                                    (30, -56, -116, -125), (34, -31, -155, -30),
                                    (38, -11, -136, 23)])
                    target = target.lerp(shoulder+V(arc)*k, sweep)
                    pole = pole.lerp(V((-.65, .88, -.55)), sweep)
                    hand = hand.lerp(V((-.15, -.68, -.81)), w)
                    pronation += 20*w
                else:
                    target += V((-16, -27, 35 if move == 'FlyingKnee' else 7))*k*w
        elif move == 'Drag':
            w = pulse(f, 1, 12, 21, 33)
            if lead:
                mouth = self.b['Head'] @ self.p((38, -90, 137.7))
                gesture = V((-.55, .14, .82)).normalized()
                target = target.lerp(mouth+V((16, -11, -10))*k-gesture*self.d('Hand.L').length, w)
                hand = hand.lerp(gesture, w)
                pole = pole.lerp(V((.48, .13, -1)), w)
            else:
                target += V((-9, -24, -77))*k*w
                hand = hand.lerp(V((.25, -.9, .13)), w)

        push = 0
        if grip:
            draw = pulse(f, 0, 4, 5, 10) if move == 'Throw' else 0
            push = pulse(f, 5, 10, 14, 23) if move == 'Throw' else 0
            if move == 'Clinch':
                draw = .18*pulse(f, 11, 19, 20, 31) + .21*pulse(f, 40, 49, 51, 63)
                draw += .13*pulse(f, 75, 83, 84, 90)
            if move == 'ClinchKnees':
                draw = pulse(f, 1, 5, 6, 10)+pulse(f, 11, 16, 18, 24)
            grip_target = V((s*(102+13*push), -327+59*draw-58*push, 648-43*draw-45*push))*k
            target = target.lerp(grip_target, grip)
            hand = hand.lerp(V((-s*.26, -.93, -.16-.19*draw)), grip)
            pole = pole.lerp(V((s*.78, .08, -.81)), grip)
        if lead and move in ('Elbow', 'Finish'):
            target += V((-24, 34, 32))*k*pulse(f, 3, 10, 16, 24)*(1-grip)
        if grip or turn:
            # A soft reach limit avoids a near-straight elbow snapping back
            # into flexion as two hands pull against a turning shoulder girdle.
            reach = target - shoulder
            limit = (u.length + v.length) * (.915 + .078*push)
            soft = .118
            distance = max(.19, reach.length)
            if distance > limit-soft:
                distance = limit - soft**2 / (distance - limit + 2*soft)
            target = target.lerp(shoulder + reach.normalized()*distance, smooth((grip+turn)*4))
        elbow, wrist = solve(shoulder, target, u.length, v.length, pole)
        a, b = elbow-shoulder, wrist-elbow
        normal = a.cross(b).normalized()
        upper = align(u, u.cross(FRONT), a, normal)
        lower = align(v, v.cross(FRONT), b, normal)
        if turn:
            # Fold at the elbow and carry the elbow in a horizontal arc for E.
            # The finisher takes a higher, descending diagonal out of the tie.
            if move == 'Elbow':
                yaw, slope = curve(f, [(2, -65, .14), (6, -58, .22),
                                       (11, -6, .16), (14, 31, .07), (19, 44, -.1)])
            else:
                yaw, slope = curve(f, [(2, -49, .55), (7, -46, .79),
                                       (11, -12, .38), (14, 17, -.1), (19, 46, -.56)])
            axis = qz(yaw)
            strike_axis = (axis @ V((0, -1, slope))).normalized()
            fore = (axis @ V((-.64, .82, .21-.53*slope))).normalized()
            fold = align(u, u.cross(FRONT), strike_axis, strike_axis.cross(fore))
            # Swing the upper arm and hinge the forearm about its carried axis.
            # Solving for the wrist alone is singular as the hand folds back.
            upper = upper.slerp(fold, turn)
            normal = upper @ u.cross(FRONT).normalized()
            flexion = a.angle(b)*(1-turn) + strike_axis.angle(fore)*turn
            flexion = min(radians(144), flexion)
            b = Quaternion(normal, flexion) @ (upper @ u)
            lower = align(v, v.cross(FRONT), b, normal)
            hand = hand.lerp(b.normalized(), turn)
            pronation -= turn*29
        self.put('UpperArm'+suffix, upper)
        self.put('Elbow'+suffix, upper.slerp(lower, .5))
        self.put('Forearm'+suffix, lower)
        touch = pulse(f, 3, 11, 20, 31) if move == 'Drag' and lead else 0
        if move in TRAVEL:
            grip = relax
        self.fist(s, suffix, hand, pronation, lower, b.normalized(), grip, touch)

    def fist(self, s, suffix, direction, pronation, lower, axis, grip, touch):
        # Limit wrist deflection. The two twist bones carry the same continuous
        # roll into the hand, even when the arm sweeps behind the torso.
        tilt = axis.rotation_difference(direction)
        tilt = Quaternion().slerp(tilt, min(.65, radians(16)/max(.001, tilt.angle)))
        angle = radians(s*pronation)
        hand = tilt @ Quaternion(axis, angle) @ align(
            self.d('Hand'+suffix), FRONT, axis, lower @ FRONT)
        for n, part in (('TwistA', 1/3), ('TwistB', 2/3)):
            self.put(n+suffix, Quaternion(axis, angle*part) @ lower)
        self.put('Hand'+suffix, hand)
        hinge = V((1, 0, .42*s)).normalized()
        for i in range(4):
            # Relax the palm around the neck in the clinch. The index and
            # middle finger separate and unfold independently for W.
            open_finger = touch if i >= 2 else 0
            base = -94 + (43+i*5)*grip + 26*open_finger
            tip = -191 + (89+i*7)*grip + 97*open_finger
            spread = qx((i-2.5)*10*open_finger)
            self.put('Finger'+str(i)+suffix, hand @ spread @ Quaternion(hinge, radians(base)))
            self.put('Tip'+str(i)+suffix, hand @ spread @ Quaternion(hinge, radians(tip)))
        self.put('Thumb'+suffix, hand @ self.d('Thumb'+suffix).rotation_difference(V((s*5,-22,-16))))
        self.put('ThumbTip'+suffix, hand @ self.d('ThumbTip'+suffix).rotation_difference(V((-s*23,-7,-14))))

    def pose_at(self, move, f):
        self.f, self.move = f, move
        self.b.clear()
        self.put('Root', Quaternion())
        yaw, chest, lean, roll, x, y, z = core(move, f)
        self.yaw = yaw
        self.breath = cos(2*pi*f/CLIPS[move]) if move == 'Idle_Combat' else 1
        # Solve the hips against both finite leg lengths before keying any
        # joint. This keeps the shoe planted, even in the cross follow-through.
        supports = []
        center = self.start('Hips')+V((x, y, z))*self.k
        rock = pulse(f, 3, 10, 30, 38) if move == 'Teep' else 0
        # Tip the pelvis with the trunk on the Teep so the lumbar joint
        # shares the backward arc instead of taking the entire bend.
        pelvis = qz(yaw) @ qx(.36*lean*rock)
        if move in TRAVEL:
            pelvis = pelvis @ qy(-2.7*sin(2*pi*f/CLIPS[move]-.16))
        for s, suffix in ((1, '.L'), (-1, '.R')):
            step = self.stride(s) if move in TRAVEL else footwork(move, f, s)
            foot = self.ground(s, suffix, step)
            supports.append((s, suffix, step, foot))
            path = SWING.get(move)
            if s < 0 and path and path[0][0]+2 <= f <= path[-1][0]-3:
                continue
            hip = center+pelvis @ (self.start('Thigh'+suffix)-self.start('Hips'))
            length = self.d('Shin'+suffix).length+self.d('Thigh'+suffix).length-.006
            max_height = sqrt(max(.01, length**2-(hip-foot[0]).xy.length_squared))
            if move in TRAVEL:
                max_height -= hip.z-center.z
            center.z = min(center.z, foot[0].z+max_height)
        self.put('Hips', pelvis, center)
        self.put('Spine', qz(.72*yaw+.28*chest) @ qx((.49+.21*rock)*lean) @ qy(.36*roll))
        self.put('Spine2', qz(.37*yaw+.63*chest) @ qx((.83+.10*rock)*lean) @ qy(.73*roll))
        self.put('Chest', qz(chest) @ qx(lean) @ qy(roll))
        self.put('Neck', qz(chest*.54) @ qx(lean*(.66-.43*rock)) @ qy(roll*.46))
        drag = pulse(f, 3, 13, 21, 32) if move == 'Drag' else 0
        head = qz(-3+.18*chest+17*drag) @ qx(4+.22*lean+13*drag+11*rock) @ qy(roll*.22-4*drag)
        if move in TRAVEL:
            head = qz(-3+.095*chest) @ qx(2+.21*lean) @ qy(-1.7+.18*roll)
        self.put('Head', head)
        delay = core(move, (f-3)%CLIPS[move] if move in TRAVEL or move == 'Idle_Combat' else f-3)
        swing = .52*(delay[1]-chest)
        bob = -.54*lean+.47*(delay[6]-z)
        if move in TRAVEL:
            bob *= .74
            swing *= 1.2
        self.put('PonyBase', head @ qx(.33*bob) @ qz(.33*swing))
        self.put('PonyTip', head @ qx(bob) @ qz(swing) @ qy(.48*roll))
        for s, suffix, step, contact in supports:
            self.legs(s, suffix, step, contact)
            self.arms(s, suffix)

    def bake(self, name):
        import bpy

        ad = self.ob.animation_data
        self.previous = {}
        action = bpy.data.actions.new(name)
        ad.action = action
        for f in range(CLIPS[name]+1):
            self.pose_at(name, f)
            self.keyframe(f)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for channel in bag.fcurves:
                        for pt in channel.keyframe_points:
                            pt.interpolation = 'LINEAR'
        ad.action = None
        track = ad.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 0, action)
        strip.name, strip.extrapolation, track.mute = name, 'NOTHING', True
