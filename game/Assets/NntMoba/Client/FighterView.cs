using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using Object = UnityEngine.Object;

namespace NntMoba.Client
{
    internal sealed class FighterView : IDisposable
    {
        public const float DummyHeight = 3.55f * Arena.Scale;
        public Vector3? ThrowTip => effects.ThrowTip;
        private readonly FighterState state;
        private readonly GameObject root;
        private readonly MeshRenderer player;
        private readonly MeshRenderer[] targets;
        private readonly Mesh body, dummy;
        private readonly Material normal, ghost;
        private readonly MaterialPropertyBlock tint = new MaterialPropertyBlock();
        private readonly TrainingEffects effects;
        private readonly TrainingAudio audio;
        private readonly Vector3[] rest, vertices;
        private readonly Color[] colors;
        private readonly Dictionary<FighterMove, Vector3[]> poses = new Dictionary<FighterMove, Vector3[]>();
        private readonly float[] hitTimes;
        private Vector3[] pose;
        private float poseLeft, poseDuration, twist;
        private bool facing, hot;
        private int ember = -1;
        private ArenaPoint lastPosition;

        public FighterView(LocalMarker marker, Mesh traveller, FighterState fighter)
        {
            state = fighter;
            lastPosition = state.Position;
            root = new GameObject("Treino");
            player = marker.GetComponent<MeshRenderer>();
            normal = player.sharedMaterial;
            body = traveller;
            rest = body.vertices;
            vertices = body.vertices;
            colors = body.colors;
            body.MarkDynamic();
            var shader = Resources.Load<Shader>("TrainingFeedback");
            ghost = new Material(shader) { name = "Clínche" };
            ghost.SetFloat("_Ghost", 1);
            ghost.SetFloat("_WriteDepth", 1);
            ghost.SetFloat("_Cull", 2);
            dummy = BuildDummy();
            targets = new MeshRenderer[state.Targets.Count];
            hitTimes = new float[targets.Length];
            for (int i = 0; i < targets.Length; i++)
            {
                var bag = new GameObject($"Dummy {i + 1}");
                bag.transform.SetParent(root.transform, false);
                bag.transform.localScale = Vector3.one * Arena.Scale;
                bag.AddComponent<MeshFilter>().sharedMesh = dummy;
                targets[i] = bag.AddComponent<MeshRenderer>();
                targets[i].sharedMaterial = normal;
                tint.SetColor("_BaseColor", new Color(1, .16f, .075f));
                targets[i].SetPropertyBlock(tint);
            }
            effects = new TrainingEffects(root, shader, state);
            audio = new TrainingAudio(root);
            state.Performed += Animate;
            state.Impact += Impact;
        }

        private void Animate(FighterMove move, ArenaPoint origin, ArenaPoint direction, bool enhanced)
        {
            if (move != FighterMove.Drag) facing = true;
            effects.Cast(move, origin, direction, enhanced);
            audio.Cast(move);
            if (move == FighterMove.Release) return;
            if (!poses.TryGetValue(move, out pose))
            {
                // Identical topology to the idle body. Only the authored joints
                // vary. The selection ring is a separate tail in the base mesh.
                var mesh = new ArenaMesh();
                ArenaTraveller.Build(mesh, move);
                pose = mesh.PoseVertices();
                for (int i = 0; i < pose.Length; i++)
                    pose[i].y -= .35f / Arena.Scale;
                poses.Add(move, pose);
            }
            bool quick = move == FighterMove.Jab || move == FighterMove.Straight || move == FighterMove.Pressure;
            poseDuration = poseLeft = quick ? .16f : .34f;
            twist = move == FighterMove.Elbow ? 42 : move == FighterMove.Throw ? 100 :
                move == FighterMove.LowKick ? -30 : move == FighterMove.Jab ? -12 : 12;
        }

        private void Impact(CombatTarget victim, HitKind kind, float amount)
        {
            effects.Hit(victim?.Position ?? state.Position, kind);
            audio.Hit(kind);
            for (int i = 0; i < targets.Length; i++)
                if (state.Targets[i] == victim) hitTimes[i] = .2f;
        }

        public void Order(ArenaPoint point, bool attack, CombatTarget focus) => effects.Order(point, attack, focus);

        public void Step(float dt, CombatTarget hover, ArenaPoint? cursor, Command? preview)
        {
            if (lastPosition.X != state.Position.X || lastPosition.Z != state.Position.Z) facing = true;
            lastPosition = state.Position;
            UpdateBody(dt);
            for (int i = 0; i < targets.Length; i++)
            {
                var target = state.Targets[i];
                var renderer = targets[i];
                var p = ArenaProjection.ToWorld(target.Position, 0);
                var delta = ArenaProjection.ToWorld(state.Position, 0) - p;
                hitTimes[i] = Mathf.Max(0, hitTimes[i] - dt);
                float lean = target.Health <= 0 ? -68 : -13 * Mathf.Sin(hitTimes[i] * Mathf.PI / .2f);
                var yaw = Quaternion.LookRotation(delta.sqrMagnitude < .001f ? Vector3.back : delta);
                renderer.transform.SetPositionAndRotation(p, yaw * Quaternion.Euler(lean, 0, 0));
                renderer.sharedMaterial = target.Clinched ? ghost : normal;
            }
            effects.Draw(dt, hover, cursor, preview);
        }

        private void UpdateBody(float dt)
        {
            player.sharedMaterial = state.Clinched ? ghost : normal;
            if (hot != state.Heated)
            {
                hot = state.Heated;
                player.GetPropertyBlock(tint);
                tint.SetColor("_BaseColor", hot ? new Color(2.4f, 1.05f, .08f) : normal.GetColor("_BaseColor"));
                player.SetPropertyBlock(tint);
            }
            int fire = state.InCombat ? hot ? 2 : 1 : 0;
            if (ember != fire)
            {
                ember = fire;
                // The ember is the only fully emissive piece of the traveller.
                for (int i = 0; i < colors.Length; i++)
                    if (colors[i].a >= 5)
                        colors[i] = fire == 0 ? new Color(.008f, .005f, .004f, 5) :
                            fire == 1 ? new Color(1, .1f, .01f, 7) : new Color(1, .44f, .04f, 18);
                body.colors = colors;
            }
            float weight = 0;
            bool held = state.Dashing || state.Clinched;
            if (pose != null)
            {
                poseLeft = Mathf.Max(0, poseLeft - dt);
                weight = held ? 1 : Mathf.Sin((1 - poseLeft / poseDuration) * Mathf.PI);
                if (poseLeft <= 0 && !held) weight = 0;
                float rise = state.Dashing ? Mathf.Sin(state.DashProgress * Mathf.PI) * 1.5f : 0;
                for (int i = 0; i < pose.Length; i++)
                {
                    vertices[i] = Vector3.LerpUnclamped(rest[i], pose[i], weight);
                    vertices[i].y += rise;
                }
                body.vertices = vertices;
                body.RecalculateNormals();
                body.RecalculateBounds();
                if (weight <= 0 && poseLeft <= 0) pose = null;
            }
            if (!facing) return;
            float turn = held ? 0 : twist * weight;
            var yaw = Quaternion.LookRotation(ArenaProjection.ToWorld(state.Facing, 0));
            player.transform.rotation = yaw * Quaternion.Euler(0, turn, 0) * Quaternion.Inverse(ArenaTraveller.Forward);
        }

        private static Mesh BuildDummy()
        {
            var mesh = new ArenaMesh();
            Color dark = new Color32(59, 39, 43, 255), wood = new Color32(152, 79, 43, 255);
            Color rope = new Color32(241, 195, 122, 255), pad = new Color32(192, 49, 44, 255);
            void Section(Vector3 a, Vector3 b, float bottom, float top, Color color)
            {
                var rotation = Quaternion.FromToRotation(Vector3.up, b - a);
                Vector3 Offset(int i)
                {
                    float angle = i * Mathf.PI / 6;
                    return rotation * new Vector3(Mathf.Sin(angle), 0, Mathf.Cos(angle));
                }
                for (int i = 0; i < 12; i++)
                {
                    var n = Offset(i);
                    var m = Offset(i + 1);
                    mesh.Quad(a + n * bottom, a + m * bottom, b + m * top, b + n * top, color);
                    mesh.Tri(b, b + n * top, b + m * top, color);
                    mesh.Tri(a, a + m * bottom, a + n * bottom, color);
                }
            }
            void Post(float bottom, float top, float r0, float r1, Color color) =>
                Section(Vector3.up * bottom, Vector3.up * top, r0, r1, color);

            Post(0, .26f, .94f, .81f, dark);
            Post(.25f, .43f, .8f, .52f, wood);
            Post(.42f, 3.1f, .28f, .25f, wood);
            Post(.74f, 1, .42f, .63f, dark);
            Post(.98f, 2.42f, .62f, .78f, pad);
            Post(1.05f, 1.19f, .66f, .72f, rope);
            Post(2.38f, 2.61f, .8f, .6f, dark);
            for (int side = -1; side <= 1; side += 2)
            {
                var arm = new Vector3(side * 1.25f, 2.18f, .38f);
                Section(Vector3.up * 2.07f, arm, .24f, .2f, wood);
                Section(arm * .82f + Vector3.up * .39f, arm, .265f, .26f, rope);
            }
            Post(2.67f, 3.31f, .47f, .57f, rope);
            Post(3.12f, 3.34f, .58f, .6f, pad);
            Post(3.33f, DummyHeight / Arena.Scale, .55f, .32f, wood);
            Vector3 Mark(float depth) => new Vector3(0, 1.8f, depth);
            Section(Mark(.59f), Mark(.76f), .43f, .44f, rope);
            Section(Mark(.75f), Mark(.78f), .255f, .255f, pad);
            return mesh.Bake("Saco de treino");
        }

        public void Dispose()
        {
            state.Performed -= Animate;
            state.Impact -= Impact;
            audio.Dispose();
            effects.Dispose();
            Object.Destroy(root);
            Object.Destroy(ghost);
            Object.Destroy(dummy);
        }
    }
}
