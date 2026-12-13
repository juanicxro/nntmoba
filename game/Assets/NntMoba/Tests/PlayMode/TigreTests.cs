using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NntMoba.Client;
using NntMoba.Simulation;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.TestTools;

namespace NntMoba.PlayMode.Tests
{
    public partial class TrainingArenaTests
    {
        private static Vector3 Joint(Animator actor, string name)
        {
            var bone = actor.GetComponentsInChildren<Transform>().Single(t => t.name == name);
            return actor.transform.InverseTransformPoint(bone.position);
        }

        private static float Override(Renderer skin, string property)
        {
            var block = new MaterialPropertyBlock();
            skin.GetPropertyBlock(block);
            return block.GetFloat(property);
        }

        [UnityTest]
        public IEnumerator TigreUsesTheSkinnedAssetAndHeatsAtFifty()
        {
            yield return EnterTraining();
            var player = Object.FindFirstObjectByType<LocalMarker>();
            var actor = player.GetComponentInChildren<Animator>();
            Assert.That(actor.applyRootMotion, Is.False);
            var skins = actor.GetComponentsInChildren<SkinnedMeshRenderer>();
            Assert.That(skins.Select(s => s.name), Is.EquivalentTo(new[] { "Tigre_Body", "Cigarro" }));
            Assert.That(skins.Sum(s => s.sharedMesh.GetIndexCount(0) / 3), Is.EqualTo(15466));
            var body = skins.Single(s => s.name == "Tigre_Body");
            Assert.That(body.bones.Length, Is.EqualTo(59));
            Assert.That(body.sharedMaterial.shader.name, Is.EqualTo("NntMoba/Tigre"));
            Assert.That(body.sharedMaterial.GetFloat("_EmberStrength"), Is.GreaterThan(1));
            var sockets = actor.GetComponentsInChildren<Transform>().Where(t => t.name.StartsWith("Socket_"));
            Assert.That(sockets.Select(t => t.name), Is.EquivalentTo(new[] { "Socket_HandL", "Socket_HandR",
                "Socket_FootR", "Socket_ElbowR", "Socket_KneeR", "Socket_Cigarette" }));
            float guard = Joint(actor, "Socket_HandR").y;
            Assert.That(guard, Is.InRange(1.4f, 1.55f));
            for (int i = 0; i < 25; i++) yield return null;
            Assert.That(Mathf.Abs(guard - Joint(actor, "Socket_HandR").y), Is.GreaterThan(.016f));
            foreach (var skin in skins) Assert.That(Override(skin, "_Heated"), Is.Zero);
            yield return Tap(Key.F4);
            Assert.That(fighter.Lombra, Is.EqualTo(50));
            foreach (var skin in skins) Assert.That(Override(skin, "_Heated"), Is.EqualTo(1));
            Assert.That(body.sharedMaterial.GetFloat("_Heated"), Is.Zero, "Heat must be per player.");
            yield return Tap(Key.Q, fighter.Targets[0].Home);
            foreach (var skin in skins) Assert.That(Override(skin, "_Heated"), Is.Zero);
            for (int i = 0; i < 20; i++) yield return null;
            var foot = Joint(actor, "Socket_FootR");
            Assert.That(foot.y, Is.GreaterThan(.94f));
            Assert.That(foot.z, Is.GreaterThan(.9f));
        }

        [UnityTest]
        public IEnumerator RunCoversTheBaseDistanceWithoutSlidingOnThePlantedFoot()
        {
            yield return EnterTraining();
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var bones = actor.GetComponentsInChildren<Transform>();
            var left = bones.Single(t => t.name == "Toe.L");
            var right = bones.Single(t => t.name == "Toe.R");
            var head = bones.Single(t => t.name == "Head");
            var start = actor.transform.position;
            Assert.That(fighter.Move(new ArenaPoint(fighter.Position.X + 12, fighter.Position.Z)), Is.True);
            Vector3 anchor = default;
            float low = float.PositiveInfinity, high = float.NegativeInfinity;
            for (int frame = 1; frame <= 60; frame++)
            {
                yield return null;
                if (frame < 10) continue;
                float height = actor.transform.InverseTransformPoint(head.position).y;
                low = Mathf.Min(low, height);
                high = Mathf.Max(high, height);

                // A 48-frame cycle at 60 Hz. Sample both supports, including
                // heel lift, then the left support again across the loop.
                int phase = frame % 24;
                if (phase < 6) continue;
                var foot = frame / 24 % 2 == 0 ? left : right;
                if (frame == 10 || phase == 6) anchor = foot.position;
                Assert.That(Vector3.Distance(foot.position, anchor), Is.LessThan(.01f));
            }
            Assert.That(high - low, Is.LessThan(.05f));
            Assert.That(Joint(actor, "Hand.L").y, Is.LessThan(1.09f), "The lead hand must swing past the waistband.");
            Assert.That(actor.transform.position.x - start.x, Is.EqualTo(4.8f).Within(.001f));
        }

        [UnityTest]
        public IEnumerator DuelWalkOpensTheGuardThenReleasesOnTheSameFootPhase()
        {
            yield return EnterTraining();
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var start = fighter.Position;
            var goal = new ArenaPoint(start.X + 16, start.Z);
            fighter.ReceiveDamage(10);
            Assert.That(fighter.Move(goal), Is.True);
            var hands = new Vector2[169];
            float minRear = float.PositiveInfinity, maxRear = float.NegativeInfinity;
            for (int frame = 1; frame <= 168; frame++)
            {
                // Repeated ground commands must not restart the guard clock.
                if (frame == 46 || frame == 96) Assert.That(fighter.Move(goal), Is.True);
                yield return null;
                float left = Joint(actor, "Hand.L").y, right = Joint(actor, "Hand.R").y;
                hands[frame] = new Vector2(left, right);
                if (frame <= 12)
                    Assert.That(Mathf.Min(left, right), Is.GreaterThan(1.25f));
                if (frame >= 30 && frame <= 90)
                {
                    Assert.That(left, Is.GreaterThan(1.2f));
                    Assert.That(right, Is.LessThan(1.23f));
                    minRear = Mathf.Min(minRear, right);
                    maxRear = Mathf.Max(maxRear, right);
                }
            }
            Assert.That(maxRear - minRear, Is.GreaterThan(.16f), "The rear arm swings as the shoulder turns.");
            // The same phase occurs 48 frames apart. Compare it during the
            // guarded step, halfway through the release and on the free walk.
            Assert.That(hands[57].x, Is.GreaterThan(hands[105].x + .08f));
            Assert.That(hands[105].x, Is.GreaterThan(hands[153].x + .06f));
            Assert.That(Vector2.Distance(hands[120], hands[168]), Is.LessThan(.005f));
            Assert.That(fighter.InCombat, Is.True);
            Assert.That(fighter.Position.X - start.X, Is.EqualTo(13.44f).Within(.001f));

            fighter.ReceiveDamage(10);
            for (int i = 0; i < 13; i++) yield return null;
            Assert.That(Joint(actor, "Hand.L").y, Is.GreaterThan(1.25f));
            Assert.That(Joint(actor, "Hand.R").y, Is.GreaterThan(1.25f));
        }

        [UnityTest]
        public IEnumerator StoppingAndTurningRestartsTheDuelGuardAtThirtyFps()
        {
            yield return EnterTraining();
            Time.captureDeltaTime = 1f / 30;
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var start = fighter.Position;
            fighter.ReceiveDamage(10);
            Assert.That(fighter.Move(new ArenaPoint(start.X + 14, start.Z)), Is.True);
            for (int i = 0; i < 63; i++) yield return null;
            Assert.That(Joint(actor, "Hand.R").y, Is.LessThan(1.09f));
            fighter.Stop();
            for (int i = 0; i < 6; i++) yield return null;
            Assert.That(fighter.InCombat, Is.True);
            Assert.That(fighter.Move(new ArenaPoint(start.X + 8, start.Z + 10)), Is.True);
            for (int frame = 1; frame <= 61; frame++)
            {
                yield return null;
                if (frame <= 6)
                {
                    Assert.That(Joint(actor, "Hand.L").y, Is.GreaterThan(1.25f));
                    Assert.That(Joint(actor, "Hand.R").y, Is.GreaterThan(1.25f));
                }
                if (frame >= 15 && frame <= 45)
                {
                    Assert.That(Joint(actor, "Hand.L").y, Is.GreaterThan(1.2f));
                    Assert.That(Joint(actor, "Hand.R").y, Is.LessThan(1.23f));
                }
            }
            Assert.That(Joint(actor, "Hand.R").y, Is.LessThan(1.09f));
        }

        [UnityTest]
        public IEnumerator SpeedBoostChangesTheStrideAndReleasesBothArms()
        {
            yield return EnterTraining();
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var goal = new ArenaPoint(fighter.Position.X + 16, fighter.Position.Z);
            Assert.That(fighter.Move(goal), Is.True);
            for (int i = 0; i < 20; i++) yield return null;
            Assert.That(fighter.Cast(Skill.W, goal), Is.True);
            float high = 0, lean = 0;
            for (int i = 1; i <= 114; i++)
            {
                yield return null;
                var back = Joint(actor, "Neck") - Joint(actor, "Hips");
                float angle = Mathf.Atan2(back.z, back.y) * Mathf.Rad2Deg;
                if (i > 38 && i < 56)
                {
                    high = Mathf.Max(high, Mathf.Max(Joint(actor, "Foot.R").y, Joint(actor, "Foot.L").y));
                    lean = Mathf.Max(lean, angle);
                    Assert.That(Joint(actor, "Hand.L").y, Is.LessThan(1.25f));
                    Assert.That(Joint(actor, "Hand.R").y, Is.LessThan(1.25f));
                }
                if (i > 108) Assert.That(angle, Is.LessThan(7));
                Assert.That(Joint(actor, "Root").sqrMagnitude, Is.LessThan(.000001f));
            }
            Assert.That(lean, Is.GreaterThan(10));
            Assert.That(high, Is.GreaterThan(.45f));
        }

        [UnityTest]
        public IEnumerator ReturningToGuardWithTheRightFootAheadKeepsTheSolesAboveTheFloor()
        {
            yield return EnterTraining();
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var body = actor.GetComponentsInChildren<SkinnedMeshRenderer>()
                .OrderByDescending(renderer => renderer.sharedMesh.vertexCount).First();
            var mesh = new Mesh();
            var vertices = new List<Vector3>(body.sharedMesh.vertexCount);
            try
            {
                Assert.That(fighter.Move(new ArenaPoint(fighter.Position.X + 12, fighter.Position.Z)), Is.True);
                // Stop at the opposite stance from Idle_Combat. The pose mixer
                // must bend both knees as the feet come back under the hips.
                for (int frame = 0; frame < 24; frame++) yield return null;
                fighter.Stop();
                var stopped = actor.transform.position;
                for (int frame = 0; frame < 10; frame++)
                {
                    yield return null;
                    Assert.That(actor.transform.position, Is.EqualTo(stopped));
                    body.BakeMesh(mesh);
                    mesh.GetVertices(vertices);
                    var world = Matrix4x4.TRS(body.transform.position, body.transform.rotation, Vector3.one);
                    float floor = float.PositiveInfinity;
                    foreach (var vertex in vertices)
                        floor = Mathf.Min(floor, world.MultiplyPoint3x4(vertex).y);
                    Assert.That(floor, Is.EqualTo(stopped.y).Within(.005f), $"Transition frame {frame}");
                }
            }
            finally { Object.Destroy(mesh); }
        }

        [UnityTest]
        public IEnumerator PursuitPlaysRunThenTheTwoPunchesAndLowKickInPlace()
        {
            yield return EnterTraining();
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            int jab = -1;
            fighter.Performed += (move, origin, direction, hot) =>
            {
                if (move == FighterMove.Jab) jab = Time.frameCount;
            };
            var target = fighter.Targets[1];
            yield return Click(Pixel(target.Position, 1.6f));
            float swing = 0, guardHeight = 0;
            for (int i = 0; i < 130 && jab < 0; i++)
            {
                yield return null;
                swing = Mathf.Max(swing, Joint(actor, "Socket_FootR").z);
                if (jab < 0)
                    guardHeight = Mathf.Min(Joint(actor, "Hand.L").y, Joint(actor, "Hand.R").y);
            }
            Assert.That(swing, Is.GreaterThan(.38f));
            Assert.That(jab, Is.Positive);
            Assert.That(guardHeight, Is.GreaterThan(1.25f), "Both hands must be up before the jab starts.");
            Assert.That(Vector3.Dot(actor.transform.forward, ArenaProjection.ToWorld(fighter.Facing, 0)),
                Is.GreaterThan(.999f));
            var position = actor.transform.position;
            while (Time.frameCount - jab < 6) yield return null;
            Assert.That(Joint(actor, "Socket_HandL").z, Is.GreaterThan(.85f));
            Assert.That(Joint(actor, "Socket_HandR").z, Is.LessThan(.52f));
            while (Time.frameCount - jab < 17) yield return null;
            Assert.That(Joint(actor, "Socket_HandR").z, Is.GreaterThan(.9f));
            Assert.That(Joint(actor, "Socket_HandL").z, Is.LessThan(.65f));
            while (Time.frameCount - jab < 58) yield return null;
            Assert.That(Joint(actor, "Socket_FootR").z, Is.GreaterThan(.8f));
            Assert.That(Vector3.Distance(position, actor.transform.position), Is.LessThan(.001f));
            Assert.That(Joint(actor, "Root").sqrMagnitude, Is.LessThan(.000001f));
        }

        [UnityTest]
        public IEnumerator StoppingAfterTheJabNeverShowsAnUncommittedCross()
        {
            yield return EnterTraining();
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var target = fighter.Targets[1];
            yield return Click(Pixel(target.Position, 1.6f));
            for (int i = 0; i < 130 && target.Health == target.MaxHealth; i++) yield return null;
            Assert.That(target.Health, Is.LessThan(target.MaxHealth));
            yield return Tap(Key.S);
            for (int i = 0; i < 26; i++)
            {
                yield return null;
                Assert.That(Joint(actor, "Socket_HandR").z, Is.LessThan(.55f));
            }
        }

        [UnityTest]
        public IEnumerator HandsCanMoveIndependentlyOfRunningAndTheRingStaysGroundedDuringDash()
        {
            yield return EnterTraining();
            var player = Object.FindFirstObjectByType<LocalMarker>();
            var actor = player.GetComponentInChildren<Animator>();
            Assert.That(fighter.Move(new ArenaPoint(-Arena.SpawnOffset + 6, 0)), Is.True);
            for (int i = 0; i < 9; i++) yield return null;
            float x = player.transform.position.x;
            yield return Tap(Key.W);
            for (int i = 0; i < 12; i++) yield return null;
            Assert.That(player.transform.position.x, Is.GreaterThan(x + 1));
            Assert.That(Joint(actor, "Socket_HandL").z, Is.LessThan(.33f));
            Assert.That(Joint(actor, "Socket_FootR").x, Is.LessThan(.3f));
            fighter.Stop();
            var target = fighter.Targets[0];
            yield return Tap(Key.E, target.Position);
            for (int i = 0; i < 10; i++) yield return null;
            Assert.That(Joint(actor, "Socket_ElbowR").z, Is.GreaterThan(.52f));
            yield return Tap(Key.R, target.Position);
            for (int i = 0; i < 9; i++) yield return null;
            Assert.That(fighter.Dashing, Is.True);
            Assert.That(actor.transform.position.y, Is.GreaterThan(1));
            Assert.That(player.transform.position.y, Is.EqualTo(.35f).Within(.001f));
            for (int i = 0; i < 30; i++) yield return null;
            Assert.That(fighter.Clinched, Is.True);
            Assert.That(actor.transform.position.y, Is.EqualTo(0).Within(.001f));
            Assert.That(Joint(actor, "Socket_HandL").z, Is.GreaterThan(.54f));
            yield return Tap(Key.W);
            for (int i = 0; i < 3; i++) yield return null;
            Assert.That(Joint(actor, "Socket_KneeR").y, Is.GreaterThan(.98f));
        }

        [UnityTest]
        public IEnumerator ReplicaUsesSnapshotsWithoutStartingTrainingOrSharingLombra()
        {
            yield return EnterTraining();
            var player = Object.FindFirstObjectByType<LocalMarker>();
            var remote = Object.Instantiate(player);
            remote.enabled = false;
            try
            {
                remote.gameObject.SetActive(false);
                var tint = new MaterialPropertyBlock();
                var orange = new Color(1, .45f, .2f);
                tint.SetColor("_BaseColor", orange);
                remote.GetComponent<MeshRenderer>().SetPropertyBlock(tint);
                remote.gameObject.SetActive(true);
                var actor = remote.GetComponentsInChildren<Animator>().Single();
                var skin = actor.GetComponentInChildren<SkinnedMeshRenderer>();
                skin.GetPropertyBlock(tint);
                Assert.That(tint.GetColor("_BaseColor").r, Is.EqualTo(orange.r).Within(.001f));
                Assert.That(tint.GetColor("_BaseColor").b, Is.EqualTo(orange.b).Within(.001f));
                Assert.That(Override(skin, "_ShowSilhouette"), Is.Zero);
                view.GetComponent<ArenaCamera>().Follow(remote.transform);
                Assert.That(Override(skin, "_ShowSilhouette"), Is.EqualTo(1));
                view.GetComponent<ArenaCamera>().Follow(player.transform);
                Assert.That(Override(skin, "_ShowSilhouette"), Is.Zero);
                remote.PresentSnapshot(Vector3.right, false);
                yield return Tap(Key.F4);
                float stride = 0;
                for (int i = 0; i < 40; i++)
                {
                    yield return null;
                    stride = Mathf.Max(stride, Joint(actor, "Socket_FootR").z);
                }
                Assert.That(stride, Is.GreaterThan(.38f));
                Assert.That(remote.Fighter, Is.Null);
                Assert.That(actor.transform.forward.x, Is.EqualTo(1).Within(.001f));
                Assert.That(Override(skin, "_Heated"), Is.Zero);
                remote.PresentSnapshot(Vector3.zero, true);
                for (int i = 0; i < 9; i++) yield return null;
                Assert.That(Joint(actor, "Socket_FootR").z, Is.LessThan(.05f));
            }
            finally
            {
                Object.Destroy(remote.gameObject);
            }
        }

        // Probe the weight-bearing point underneath the toe joint in the
        // character's own metres. Measuring the ankle would count heel lift
        // and rotation around the ball of the foot as a slide.
        private sealed class FootProbe
        {
            private readonly Transform toe, body;
            private readonly Vector3 offset, anchor;
            private readonly Quaternion facing;

            public FootProbe(Animator actor, string side)
            {
                body = actor.transform;
                toe = actor.GetComponentsInChildren<Transform>().Single(t => t.name == "Toe." + side);
                Vector3 ball = Joint(actor, toe.name);
                Vector3 forward = Vector3.ProjectOnPlane(ball - Joint(actor, "Foot." + side), Vector3.up);
                anchor = ball + .033f * forward.normalized - .049f * Vector3.up;
                offset = toe.InverseTransformPoint(body.TransformPoint(anchor));
                facing = Quaternion.Inverse(body.rotation) * toe.rotation;
            }

            public float Turn => Quaternion.Angle(facing, Quaternion.Inverse(body.rotation) * toe.rotation);

            public float Slide
            {
                get
                {
                    Vector3 ball = body.InverseTransformPoint(toe.TransformPoint(offset));
                    return Vector3.ProjectOnPlane(ball - anchor, Vector3.up).magnitude;
                }
            }
        }

        private IEnumerator FaceDummy(float distance)
        {
            var point = fighter.Targets[0].Home;
            Time.captureDeltaTime = 1f / 30;
            foreach (float gap in new[] { distance + 3, distance })
            {
                Assert.That(fighter.Move(new ArenaPoint(point.X - gap, point.Z)), Is.True);
                for (int i = 0; i < 180 && !fighter.Body.AtDestination; i++) yield return null;
                Assert.That(fighter.Body.AtDestination, Is.True);
            }
            Time.captureDeltaTime = 1f / 120;
            for (int i = 0; i < 20; i++) yield return null;
        }

        [UnityTest]
        public IEnumerator StraightRollsTheRearHeelAndTransfersTheTurnIntoTheLowKick()
        {
            yield return EnterTraining();
            yield return FaceDummy(3);
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var front = new FootProbe(actor, "L");
            var back = new FootProbe(actor, "R");
            float rest = Joint(actor, "Foot.R").y;
            Vector3 Axis(string name) => Vector3.ProjectOnPlane(
                Joint(actor, name + ".L") - Joint(actor, name + ".R"), Vector3.up);
            var pelvis = Axis("Thigh");
            var shoulders = Axis("UpperArm");
            float rearTurn = 0, lift = 0, hip = 0, chest = 0, support = 0, slip = 0;
            int hipPeak = 0, chestPeak = 0;
            Assert.That(fighter.Attack(fighter.Targets[0]), Is.True);
            for (int i = 0; i < 160; i++)
            {
                yield return null;
                if (i < 75)
                {
                    rearTurn = Mathf.Max(rearTurn, back.Turn);
                    lift = Mathf.Max(lift, Joint(actor, "Foot.R").y - rest);
                    slip = Mathf.Max(slip, back.Slide);
                    float h = Vector3.Angle(pelvis, Axis("Thigh"));
                    float c = Vector3.Angle(shoulders, Axis("UpperArm"));
                    if (h > hip) { hip = h; hipPeak = i; }
                    if (c > chest) { chest = c; chestPeak = i; }
                }
                else
                {
                    support = Mathf.Max(support, front.Turn);
                    slip = Mathf.Max(slip, front.Slide);
                }
            }
            Assert.That(rearTurn, Is.InRange(38, 65));
            Assert.That(lift, Is.GreaterThan(.03f));
            Assert.That(hip, Is.GreaterThan(40));
            Assert.That(chest, Is.GreaterThan(60));
            Assert.That(hipPeak, Is.LessThan(chestPeak));
            Assert.That(support, Is.InRange(75, 110));
            Assert.That(slip, Is.LessThan(.015f));
            Assert.That(front.Turn, Is.LessThan(2));
        }

        [UnityTest]
        public IEnumerator TeepChambersThenPushesAndRecoversWithALimitedPivot()
        {
            yield return EnterTraining();
            yield return FaceDummy(3);
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var foot = new FootProbe(actor, "L");
            var target = fighter.Targets[0];
            var pad = GameObject.Find("Dummy 1").transform;
            var start = pad.position;
            var head = Joint(actor, "Head");
            fighter.CycleLombra();
            fighter.CycleLombra();
            Assert.That(fighter.Cast(Skill.Q, target.Position), Is.True);
            Assert.That(target.Health, Is.LessThan(target.MaxHealth));
            float turn = 0, slip = 0;
            Vector3 pressStart = default;
            for (int i = 1; i <= 100; i++)
            {
                yield return null;
                turn = Mathf.Max(turn, foot.Turn);
                slip = Mathf.Max(slip, foot.Slide);
                // Sample twice per authored frame. Raising the knee and
                // pressing the sole forward must be two separate phases.
                if (i <= 34) Assert.That(Vector3.Distance(start, pad.position), Is.LessThan(.01f));
                if (i == 24)
                {
                    Assert.That(Joint(actor, "Socket_KneeR").y, Is.GreaterThan(1.12f));
                    Assert.That(Joint(actor, "Socket_FootR").z, Is.LessThan(.72f));
                    Assert.That(Joint(actor, "Head").z, Is.LessThan(head.z - .23f));
                }
                if (i == 32) pressStart = Joint(actor, "Socket_FootR");
                if (i >= 32 && i <= 46)
                {
                    var travel = Joint(actor, "Socket_FootR") - pressStart;
                    Assert.That(Mathf.Abs(travel.y), Is.LessThan(.035f));
                    Assert.That(Mathf.Abs(travel.x), Is.LessThan(.02f));
                    if (i == 46)
                    {
                        Assert.That(travel.z, Is.GreaterThan(.32f));
                        Assert.That(Joint(actor, "Neck").z - Joint(actor, "Hips").z, Is.LessThan(-.23f));
                        Assert.That(Vector3.Distance(start, pad.position), Is.InRange(.2f, .5f));
                    }
                }
                if (i == 52) Assert.That(Joint(actor, "Socket_FootR").z, Is.GreaterThan(1.14f));
                if (i == 64)
                {
                    Assert.That(Joint(actor, "Socket_KneeR").y, Is.GreaterThan(1));
                    Assert.That(Joint(actor, "Socket_FootR").z, Is.LessThan(.72f));
                }
            }
            Assert.That(turn, Is.InRange(7, 24));
            Assert.That(slip, Is.LessThan(.015f));
            Assert.That(Vector3.Distance(pad.position, ArenaProjection.ToWorld(target.Position, 0)), Is.LessThan(.01f));
            Assert.That(Joint(actor, "Socket_FootR").z, Is.LessThan(.1f));
        }

        [UnityTest]
        public IEnumerator ColdTeepLoadsThePadAtContactWithoutMovingItsBaseAtThirtyFps()
        {
            yield return EnterTraining();
            yield return FaceDummy(3);
            Time.captureDeltaTime = 1f / 30;
            var target = fighter.Targets[0];
            var pad = GameObject.Find("Dummy 1").transform;
            var start = pad.position;
            Assert.That(fighter.Heated, Is.False);
            Assert.That(fighter.Cast(Skill.Q, target.Position), Is.True);
            for (int i = 1; i <= 24; i++)
            {
                yield return null;
                Assert.That(Vector3.Distance(start, pad.position), Is.LessThan(.01f));
                float tilt = Vector3.Angle(Vector3.up, pad.up);
                if (i <= 8 || i >= 18) Assert.That(tilt, Is.LessThan(.1f));
                if (i >= 11 && i <= 13) Assert.That(tilt, Is.InRange(7, 12));
            }
            Assert.That(Vector3.Distance(start, ArenaProjection.ToWorld(target.Position, 0)), Is.LessThan(.01f));
        }

        [UnityTest]
        public IEnumerator TeepBetweenJabAndStraightKeepsBothHitsAndExtendsTheFoot()
        {
            yield return EnterTraining();
            yield return FaceDummy(3);
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var target = fighter.Targets[0];
            var health = target.Health;
            Assert.That(fighter.Attack(target), Is.True);
            for (int i = 0; i < 11; i++) yield return null;
            Assert.That(fighter.Cast(Skill.Q, target.Position), Is.True);
            float reach = 0;
            for (int i = 1; i <= 46; i++)
            {
                yield return null;
                if (i >= 12 && i <= 22) reach = Mathf.Max(reach, Joint(actor, "Socket_HandR").z);
            }
            float damage = MuayThaiFighterConfig.JabDamage + MuayThaiFighterConfig.StraightDamage +
                MuayThaiFighterConfig.TeepDamage;
            Assert.That(health - target.Health, Is.EqualTo(damage).Within(.01f));
            Assert.That(reach, Is.GreaterThan(.55f));
            Assert.That(Joint(actor, "Socket_FootR").z, Is.GreaterThan(1.16f));
            Assert.That(Joint(actor, "Neck").z - Joint(actor, "Hips").z, Is.LessThan(-.23f));
        }

        [UnityTest]
        public IEnumerator CloseTeepTiltsThePadFarEnoughToFollowTheSoleAtSixtyFps()
        {
            yield return EnterTraining();
            yield return FaceDummy(2.58f);
            Time.captureDeltaTime = 1f / 60;
            var target = fighter.Targets[0];
            var pad = GameObject.Find("Dummy 1").transform;
            var start = pad.position;
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            Assert.That(fighter.Cast(Skill.Q, target.Position), Is.True);
            for (int i = 1; i <= 26; i++)
            {
                yield return null;
                if (i < 18) continue;
                var foot = actor.transform.TransformPoint(Joint(actor, "Socket_FootR"));
                // The socket is about .05 model metres behind the sole.
                var gap = pad.InverseTransformPoint(foot).z - .76f;
                Assert.That(gap, Is.InRange(-.03f, .21f));
                Assert.That(Vector3.Distance(start, pad.position), Is.LessThan(.01f));
            }
        }

        [UnityTest]
        public IEnumerator FlyingKneeLandsSmoothlyIntoTwoDistinctClinchKnees()
        {
            yield return EnterTraining();
            yield return FaceDummy(11.2f);
            var actor = Object.FindFirstObjectByType<LocalMarker>().GetComponentInChildren<Animator>();
            var skin = actor.GetComponentsInChildren<SkinnedMeshRenderer>().Single(t => t.name == "Tigre_Body");
            var target = fighter.Targets[0];
            Assert.That(fighter.Cast(Skill.R, target.Position), Is.True);
            float height = 0, largestStep = 0, apex = 0;
            for (int i = 0; i < 75; i++)
            {
                yield return null;
                float current = actor.transform.position.y;
                largestStep = Mathf.Max(largestStep, Mathf.Abs(current - height));
                apex = Mathf.Max(apex, current);
                height = current;
            }
            Assert.That(apex, Is.GreaterThan(1));
            Assert.That(largestStep, Is.LessThan(.23f));
            Assert.That(height, Is.EqualTo(0).Within(.001f));
            Assert.That(fighter.Clinched, Is.True);

            float brace = Joint(actor, "Hips").y;
            float reach = Joint(actor, "Socket_HandL").z;
            for (int i = 0; i < 18; i++) yield return null;
            Assert.That(Mathf.Abs(brace - Joint(actor, "Hips").y) +
                Mathf.Abs(reach - Joint(actor, "Socket_HandL").z), Is.GreaterThan(.008f),
                "The clinch must keep moving while waiting for a finisher.");

            var foot = new FootProbe(actor, "L");
            var baked = new Mesh();
            var points = new System.Collections.Generic.List<Vector3>();
            float first = 0, reset = 2, second = 0, minimum = 0, slip = 0;
            try
            {
                Assert.That(fighter.Cast(Skill.W, target.Position), Is.True);
                for (int i = 1; i <= 69; i++)
                {
                    yield return null;
                    float y = Joint(actor, "Socket_KneeR").y;
                    if (i < 16) first = Mathf.Max(first, y);
                    if (i >= 16 && i < 25) reset = Mathf.Min(reset, y);
                    if (i >= 25) second = Mathf.Max(second, y);
                    slip = Mathf.Max(slip, foot.Slide);
                    if (i > 7 && i < 46) continue;
                    // Include inter-frame samples of the sole at lift-off and landing.
                    skin.BakeMesh(baked, false);
                    baked.GetVertices(points);
                    var local = actor.transform.worldToLocalMatrix * skin.transform.localToWorldMatrix;
                    foreach (var vertex in points)
                        minimum = Mathf.Min(minimum, local.MultiplyPoint3x4(vertex).y / actor.transform.lossyScale.y);
                }
            }
            finally
            {
                Object.Destroy(baked);
            }
            Assert.That(first, Is.GreaterThan(1));
            Assert.That(reset, Is.LessThan(.75f));
            Assert.That(second, Is.GreaterThan(1.05f));
            Assert.That(minimum, Is.GreaterThan(-.007f));
            Assert.That(slip, Is.LessThan(.016f));
            Assert.That(Joint(actor, "Socket_KneeR").y, Is.LessThan(.7f));
        }
    }
}
