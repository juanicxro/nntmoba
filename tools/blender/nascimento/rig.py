"""Armação unificada por nomes. Pés resolvidos antes de gravar as curvas em FK."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np
from corpo import mix, trunk
from math import atan2, pi, radians, sqrt
from mathutils import Matrix, Quaternion, Vector as V
from perfil import X, Y, Z, side, unit


def rx(deg):
    return Quaternion(X, radians(deg))


def ry(deg):
    return Quaternion(Y, radians(deg))


def rz(deg):
    return Quaternion(Z, radians(deg))


def chain_solve(a, v, w, target, pole):
    r = target - a
    length = min(v.length + w.length - 0.006, max(abs(v.length - w.length) + 0.006, r.length))
    axis = r.normalized()
    u = (v.length_squared + length * length - w.length_squared) / (2 * length)
    h = sqrt(max(0, v.length_squared - u * u))
    perp = (pole - axis * axis.dot(pole)).normalized()
    joint = a + axis * u + perp * h
    return v.rotation_difference(joint - a), w.rotation_difference(a + axis * length - joint)


def play(sc, rig, name, f=1):
    for tr in rig.animation_data.nla_tracks:
        tr.mute = tr.name != name
    sc.frame_set(f)
    bpy.context.view_layer.update()


class Actor:
    def __init__(self, sc, m, obs):
        self.scene = sc
        self.m = m
        self.k = m.scale()
        self.obs = obs
        self.w = m.wolf
        # Rigid patellas bisect the flexion instead of shearing the plate.
        for s in (-1, 1):
            t = side(s)
            kn = m.bones["Shin" + t][1]
            m.bone("Knee" + t, "Thigh" + t, kn, kn - Y * 8)
        m.bone("Canister", "Hips", (13, -17.45, 117.4), (14, -18.45, 106.4))
        _, p, d = m.sockets["Socket_Belt_Canister"]
        m.sockets["Socket_Belt_Canister"] = ("Canister", p, d)
        data = bpy.data.armatures.new(m.key + "_Rig")
        rig = bpy.data.objects.new("Nascimento_" + m.key + "_Rig", data)
        sc.collection.objects.link(rig)
        self.rig = rig
        bpy.ops.object.select_all(action="DESELECT")
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for key, (parent, a, b) in m.bones.items():
            bone = data.edit_bones.new(key)
            bone.head = a * self.k
            bone.tail = b * self.k
            if parent:
                bone.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.data.display_type = "OCTAHEDRAL"
        rig.animation_data_create()
        rig.pose.bones["Root"].lock_location = (True,) * 3
        self.rest = {b.name: b.matrix_local.to_quaternion() for b in data.bones}
        self.sockets = []
        for name, (bone, pt, d) in m.sockets.items():
            if self.w and name == "Socket_Belt_Canister":
                continue
            ob = bpy.data.objects.new(name, None)
            sc.collection.objects.link(ob)
            ob.empty_display_type = "ARROWS"
            ob.empty_display_size = 0.065
            ob.parent = rig
            ob.parent_type = "BONE"
            ob.parent_bone = bone
            # Local -Y forward in Blender, +Z after glTF conversion.
            mat = (
                Matrix.Translation(V(pt) * self.k) @ unit(d).to_track_quat("-Y", "Z").to_matrix().to_4x4()
            )
            parent = data.bones[bone]
            ob.matrix_basis = (
                parent.matrix_local @ Matrix.Translation((0, parent.length, 0))
            ).inverted() @ mat
            self.sockets.append(ob)
        self.soles = {}
        for ob in obs:
            name = ob["part"]
            if name.startswith(("Colar", "Cilindro", "Joelheira")):
                ob.vertex_groups.clear()
                for v in ob.data.vertices:
                    co = v.co / self.k
                    if name.startswith("Colar"):
                        weights = trunk(co)
                    elif name.startswith("Cilindro"):
                        weights = {"Canister": 1}
                    else:
                        t = name[-2:]
                        # articulated straps, rigid outer plate
                        weights = (
                            {"Knee" + t: 1}
                            if v.index >= 48
                            else mix("Shin" + t, "Thigh" + t, (co.z - 54) / 15)
                        )
                    for key, u in weights.items():
                        if u > 0:
                            g = ob.vertex_groups.get(key) or ob.vertex_groups.new(name=key)
                            g.add([v.index], u, "REPLACE")
            assert all(g.name in m.bones for g in ob.vertex_groups)
            ob.parent = rig
            mod = ob.modifiers.new("Nascimento • skin", "ARMATURE")
            mod.object = rig
            mod.use_deform_preserve_volume = False
            if ob["part"].startswith(("Coturno", "Pata")):
                suffix = ob["part"][-2:]
                pivot = m.bones["Foot" + suffix][1]
                self.soles[suffix] = [
                    v.co / self.k - pivot for v in ob.data.vertices if v.co.z < self.k * 10
                ]
        self.skin = {}
        for ob in obs:
            gnames = [g.name for g in ob.vertex_groups]
            w = np.zeros((len(ob.data.vertices), len(gnames)))
            xyz = []
            for v in ob.data.vertices:
                xyz.append(v.co / self.k)
                for g in v.groups:
                    w[v.index, g.group] = g.weight
            self.skin[ob["part"]] = (np.array(xyz), gnames, w)
        self.prev = {}
        self.q = {}
        self.pos = {}
        self.ref = m.bones

    def axis(self, key):
        _, a, b = self.ref[key]
        return b - a

    def put(self, key, q=None, p=None):
        par, a, _ = self.ref[key]
        if q is None:
            q = self.q[par]
        if p is None:
            p = self.pos[par] + self.q[par] @ (a - self.ref[par][1])
        self.q[key] = q
        self.pos[key] = p

    def cloud(self):
        coords = {}
        for label, (points, names, w) in self.skin.items():
            result = np.zeros_like(points)
            for j, key in enumerate(names):
                transformed = (points - np.array(self.ref[key][1])) @ np.array(self.q[key].to_matrix()).T
                result += (transformed + np.array(self.pos[key])) * w[:, j, None]
            coords[label] = result
        return coords

    def frame(self, f=None):
        for key, (par, start, _) in self.ref.items():
            if key not in self.q:
                self.put(key)
            rest = self.rest[key]
            local = self.q[par].inverted() @ self.q[key] if par else self.q[key]
            rot = rest.inverted() @ local @ rest
            rot.normalize()
            if key in self.prev and self.prev[key].dot(rot) < 0:
                rot.negate()
            self.prev[key] = rot.copy()
            b = self.rig.pose.bones[key]
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = rot
            if key == "Hips":
                b.location = rest.inverted() @ ((self.pos[key] - start) * self.k)
                if f:
                    b.keyframe_insert("location", frame=f, group=key)
            if f and not key.startswith(("Root", "Toe", "Clavicle")):
                b.keyframe_insert("rotation_quaternion", frame=f, group=key)
        if not f:
            bpy.context.view_layer.update()

    def foot(self, s, state):
        t = side(s)
        x, y, h, pitch, yaw = state["feet"][s]
        turn = rz(state["spin"])
        q = turn @ rz(yaw) @ rx(pitch)
        o = self.ref["Foot" + t][1]
        p = turn @ (V((x, y, 0)) + rz(yaw) @ V((o.x, o.y, 0)))
        p.z = h - min((q @ v).z for v in self.soles[t])
        return p, q

    def locomotion(self, state):
        hips = rz(state["hips"] + state["spin"]) @ ry(state["tilt"])
        waist = self.ref["Hips"][1] + rz(state["spin"]) @ state["offset"]
        feet = {s: self.foot(s, state) for s in [-1, 1]}
        for s, (p, _) in feet.items():
            t = side(s)
            base = hips @ (self.ref["Thigh" + t][1] - self.ref["Hips"][1])
            diff = waist + base - p
            reach = self.axis("Thigh" + t).length + self.axis("Shin" + t).length - 0.51
            waist.z = min(waist.z, p.z - base.z + sqrt(max(0, reach**2 - diff.x**2 - diff.y**2)))
        self.put("Root", Quaternion(), V((0, 0, 0)))
        self.put("Hips", hips, waist)
        for s, (target, fq) in feet.items():
            t = side(s)
            a = "Thigh" + t
            b = "Shin" + t
            root = waist + hips @ (self.ref[a][1] - self.ref["Hips"][1])
            pole = rz(state["spin"]) @ V((s * 0.245, -1, 0))
            one, two = chain_solve(root, self.axis(a), self.axis(b), target, pole)
            self.put(a, one)
            self.put(b, two)
            self.put("Knee" + t, one.slerp(two, 0.5))
            self.put("Foot" + t, fq)
            self.put("Toe" + t)

    def pose(self, state, f=None):
        self.q = {}
        self.pos = {}
        self.locomotion(state)
        spin = state["spin"]
        raised = state["feet"][1][2]
        knee = self.q["Hips"].inverted() @ (self.q["Thigh.L"] @ self.axis("Thigh.L"))
        follow = max(0, -atan2(knee.y, -knee.z) * 180 / pi - 14)
        swing = min(68, 18 + max(1.46 * follow, 1.25 * raised + max(0, -state["offset"].z - 5)))
        self.put("Canister", self.q["Hips"] @ rx(-swing))
        lean, yaw, bank = state["body"]
        nod, pan, roll = state["gaze"]
        self.put("Spine", rz(spin + 0.45 * yaw + 0.55 * state["hips"]) @ rx(lean * 0.52) @ ry(bank * 0.5))
        self.put("Chest", rz(spin + yaw) @ rx(lean) @ ry(bank))
        self.put(
            "Neck",
            rz(spin + 0.64 * pan + 0.36 * yaw)
            @ rx(0.47 * nod + 0.53 * lean)
            @ ry(0.6 * bank + 0.4 * roll),
        )
        self.put("Head", rz(spin + pan) @ rx(nod) @ ry(roll))
        for s in (-1, 1):
            t = side(s)
            self.put("Clavicle" + t)
            upper, fore, hand, curl = state["arms"][s]

            def direction(key, angles):
                # Absolute swing relative to the co-rotating rest, then twist in limb space.
                pitch, add, twist = angles
                return (
                    rz(spin)
                    @ rx(pitch)
                    @ ry(s * add)
                    @ Quaternion(self.axis(key).normalized(), radians(s * twist))
                )

            self.put("UpperArm" + t, direction("UpperArm" + t, upper))
            self.put("Forearm" + t, direction("Forearm" + t, fore))
            self.put("Hand" + t, rz(spin + hand[2]) @ rx(hand[0]) @ ry(hand[1] * s))
            for j, k in enumerate(["Index", "Middle", "Ring", "Pinky", "Thumb"]):
                self.put(k + t, self.q["Hand" + t] @ rx(curl * (0.54 if j == 4 else 0.89 + 0.065 * j)))
        if "roll" in state:
            q = rx(state["roll"])
            h = self.pos["Hips"]
            for k in self.q:
                if k == "Root":
                    continue
                self.pos[k] = h + q @ (self.pos[k] - h)
                self.q[k] = q @ self.q[k]
            z = min(x[:, 2].min() for x in self.cloud().values())
            for k in self.q:
                if k != "Root":
                    self.pos[k].z -= float(z)
        self.frame(f)

    def animate(self, clips, pose):
        ad = self.rig.animation_data
        for key, frames in clips.items():
            a = bpy.data.actions.new(key)
            ad.action = a
            self.prev = {}
            for f in range(frames + 1):
                self.pose(pose(self.w, key, f / frames), f + 1)
            for layer in a.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            for pt in curve.keyframe_points:
                                pt.interpolation = "LINEAR"
            ad.action = None
            track = ad.nla_tracks.new()
            track.name = key
            strip = track.strips.new(key, 1, a)
            strip.name = key
            strip.extrapolation = "NOTHING"
            strip.blend_type = "REPLACE"
            track.mute = True
        self.scene.frame_start = 1
        self.scene.frame_end = next(iter(clips.values())) + 1
        play(self.scene, self.rig, next(iter(clips)))
