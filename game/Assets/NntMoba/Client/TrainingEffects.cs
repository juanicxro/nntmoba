using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using static NntMoba.Simulation.MuayThaiFighterConfig;
using Object = UnityEngine.Object;

namespace NntMoba.Client
{
    // One dynamic mesh for the entire practice range. No lights or physics bodies.
    internal sealed partial class TrainingEffects : IDisposable
    {
        private struct Ripple
        {
            public Vector3 Origin;
            public HitKind Kind;
            public float Life;
        }

        private readonly FighterState fighter;
        private readonly TigreAvatar avatar;
        private readonly FighterView presentation;
        private Transform strikeTarget;
        private readonly Material ink;
        private readonly Mesh mesh;
        private readonly List<Vector3> points = new List<Vector3>(2048);
        private readonly List<Color> colors = new List<Color>(2048);
        private readonly List<int> indices = new List<int>(4096);
        private readonly List<Ripple> ripples = new List<Ripple>();
        private FighterMove cast;
        private Vector3 origin, axis;
        private Color tint;
        private float remaining;
        private Vector3 orderPoint;
        private CombatTarget orderFocus;
        private bool attackOrder;
        private float orderLeft;
        private const float OrderDuration = .42f;
        private static readonly Color Gold = new Color(1.8f, .78f, .08f);
        private static readonly Color Cyan = new Color(.04f, 1, 1.3f);
        private static readonly Color Scarlet = new Color(1.45f, .11f, .045f);
        private static readonly Vector3[] Directions = { Vector3.right, Vector3.left, Vector3.forward, Vector3.back };
        private const float S = Arena.Scale;
        public Vector3? ThrowTip { get; private set; }

        public TrainingEffects(GameObject root, Shader shader, FighterState state, TigreAvatar character,
            FighterView presentation)
        {
            fighter = state;
            avatar = character;
            this.presentation = presentation;
            if (state.IsNascimento) AttachBreach(root.transform);
            ink = new Material(shader) { name = "Indicadores", renderQueue = 3010 };
            mesh = new Mesh { name = "Indicadores de treino" };
            mesh.MarkDynamic();
            root.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = root.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = ink;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
        }

        private static Vector3 Floor(ArenaPoint p) => ArenaProjection.ToWorld(p, .14f * S);

        public void Cast(FighterMove move, ArenaPoint start, ArenaPoint direction, bool hot, Transform pad)
        {
            if (fighter.IsNascimento)
            {
                NascimentoCast(move, start, direction, pad);
                return;
            }
            if (move != FighterMove.Drag) strikeTarget = pad;
            if (move != FighterMove.Teep && move != FighterMove.Elbow &&
                move != FighterMove.Dash && move != FighterMove.Throw) return;
            cast = move;
            origin = Floor(start);
            axis = ArenaProjection.ToWorld(direction, 0);
            tint = hot ? Gold : Cyan;
            remaining = move == FighterMove.Teep ? .52f : .38f;
        }

        public void Hit(ArenaPoint position, HitKind kind)
        {
            ripples.Add(new Ripple { Origin = Floor(position), Kind = kind, Life = 1 });
        }

        public void Order(ArenaPoint point, bool attack, CombatTarget focus)
        {
            // A held movement order tracks the pointer without pulsing at
            // the path refresh rate.
            bool continuing = orderLeft > 0 && !attackOrder && !attack;
            orderLeft = continuing ? Mathf.Max(orderLeft, .24f) : OrderDuration;
            orderFocus = focus;
            orderPoint = Floor(point);
            attackOrder = attack;
        }

        public void Draw(float dt, CombatTarget hover, ArenaPoint? cursor, Command? preview)
        {
            ThrowTip = null;
            points.Clear();
            colors.Clear();
            indices.Clear();
            var center = Floor(fighter.Position);
            if (strikeTarget != null && avatar.Contact != null && avatar.ContactWeight > 0)
                DrawContact(avatar.Contact.position, avatar.ContactWeight);
            for (int i = 0; i < fighter.Targets.Count; i++)
            {
                var target = fighter.Targets[i];
                if (!target.Visible) continue;
                var p = Floor(presentation.DisplayPosition(target));
                bool active = target == fighter.AttackTarget || target == hover;
                Ring(p, Arena.MarkerRadius, active ? .12f : .055f, Alpha(Scarlet, active ? .96f : .5f));
                if (fighter.IsNascimento) DrawMark(target, p);
                else if (presentation.ShowStun(target) || target.MiniRemaining > 0)
                {
                    var above = p + Vector3.up * FighterView.DummyHeight;
                    Ring(above, .82f * S, .065f, Gold);
                    for (int j = 0; j < 3; j++)
                    {
                        float a = Time.time * 6 + j * Mathf.PI * 2 / 3;
                        Diamond(above + new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a)) * (.82f * S), .22f, Gold);
                    }
                }
                else if (target.Slow > 0)
                    Ring(p, 1.38f * S, .085f, Alpha(Cyan, .8f));
            }

            if (fighter.Heated)
            {
                Ring(center, 1.36f * S, .08f, Alpha(Gold, .8f));
                Ring(center, 1.53f * S, .025f, Alpha(Gold, .5f));
            }
            if (fighter.RegenLeft > 0 || fighter.Shield > 0)
            {
                Color shell = fighter.Shield > 0 ? Gold : Cyan;
                Ring(center, 1.78f * S, .08f, shell);
                var middle = center + Vector3.up * (1.68f * S);
                for (int i = -2; i <= 2; i++)
                {
                    float y = i * .65f;
                    float radius = Mathf.Sqrt(4 - y * y);
                    Band(middle, radius, y, radius - .09f * i, y + .62f, Alpha(shell, .10f));
                }
                Ring(middle, 2 * S, .055f, Alpha(shell, .45f));
            }

            if (orderLeft > 0)
            {
                DrawOrder();
                orderLeft -= dt;
            }
            if (fighter.Clinched)
            {
                var from = Floor(presentation.DisplayPosition(fighter.ClinchTarget));
                Ring((center + from) * .5f, 2.7f * S, .09f, Gold);
                if (preview == Command.Q && cursor.HasValue)
                    ThrowTip = Arrow(from, AimAxis(from, cursor.Value), ThrowRange, Gold);
            }
            else if (preview == Command.AttackMove)
            {
                Ring(center, fighter.AttackRange - .07f * S, .14f, Alpha(new Color(.08f, .018f, .012f), .65f));
                Ring(center, fighter.AttackRange - .045f * S, .09f, Scarlet);
                if (cursor.HasValue) Reticle(Floor(cursor.Value));
            }
            else if (!fighter.IsNascimento && preview.HasValue && cursor.HasValue)
            {
                var direction = AimAxis(center, cursor.Value);
                var color = fighter.Heated ? Gold : Cyan;
                if (preview == Command.Q) Area(center, direction, TeepRange, TeepHalfWidth, false, color);
                if (preview == Command.E) Area(center, direction, ElbowRange, ElbowHalfWidth, true, color);
                if (preview == Command.R) Arrow(center, direction, DashRange, color);
            }
            else if (remaining > 0)
            {
                var color = Alpha(tint, Mathf.Clamp01(remaining * 6));
                if (cast == FighterMove.Teep) Area(origin, axis, TeepRange, TeepHalfWidth, false, color);
                if (cast == FighterMove.Elbow) Area(origin, axis, ElbowRange, ElbowHalfWidth, true, color);
                if (cast == FighterMove.Dash) Arrow(origin, axis, DashRange, color);
                if (cast == FighterMove.Throw) Arrow(origin, axis, ThrowRange, color);
            }
            if (fighter.IsNascimento) DrawNascimento(dt, center, cursor, preview);
            remaining -= dt;
            if (fighter.Shot.HasValue)
            {
                var p = Floor(fighter.Shot.Value) + Vector3.up * (1.66f * S);
                var tail = p + (Floor(fighter.Shooter.Position) - center).normalized * (1.5f * S);
                Line(p, tail, .19f, Scarlet);
                Diamond(p, .47f, Scarlet);
                Diamond(p, .26f, new Color(2, 1.7f, .8f));
            }

            for (int i = ripples.Count - 1; i >= 0; i--)
            {
                var hit = ripples[i];
                bool heavy = hit.Kind == HitKind.Burst || hit.Kind == HitKind.Critical ||
                    hit.Kind == HitKind.Wall || hit.Kind == HitKind.Clash;
                var color = fighter.IsNascimento ? Red : heavy ? Gold : hit.Kind == HitKind.Normal ? Color.white : Cyan;
                float size = (1 - hit.Life) * (heavy ? 2.8f : 1.6f);
                Ring(hit.Origin, (.75f + size) * S, .13f * hit.Life, Alpha(color, hit.Life));
                if (heavy)
                {
                    var p = hit.Origin + Vector3.up * (2 * S);
                    for (int j = 0; j < 9; j++)
                    {
                        float angle = j * Mathf.PI * 2 / 9;
                        var delta = new Vector3(Mathf.Cos(angle), .2f, Mathf.Sin(angle)) * S;
                        Line(p + delta * size, p + delta * (size + hit.Life), .16f * hit.Life, Alpha(color, hit.Life));
                    }
                }
                hit.Life -= dt / (heavy ? .39f : .24f);
                if (hit.Life <= 0) ripples.RemoveAt(i);
                else ripples[i] = hit;
            }

            mesh.Clear();
            mesh.SetVertices(points);
            mesh.SetColors(colors);
            mesh.SetTriangles(indices, 0);
        }

        // The simulation's melee range extends beyond the fist. A short,
        // tapered accent on the frame of full extension bridges that gap.
        private void DrawContact(Vector3 socket, float weight)
        {
            // Aim at the moving face of the bag, including its recoil.
            float height = Mathf.Clamp(socket.y / S, 1.1f, 3.25f);
            float radius = height > 2.6f ? .53f : .75f;
            var end = strikeTarget.TransformPoint(0, height, radius);
            var reach = end - socket;
            if (reach.sqrMagnitude < .12f * S * S || Vector3.Dot(reach, avatar.transform.forward) < .24f * S) return;
            var side = Vector3.Cross(Vector3.up, reach).normalized;
            var color = fighter.Heated ? Gold : new Color(1.9f, 1.64f, 1.21f);
            for (int i = -1; i <= 1; i++)
            {
                var from = socket + side * (i * .12f * S);
                var tip = end + side * (i * .32f * S);
                var span = side * ((i == 0 ? .14f : .065f) * weight * S);
                Quad(from - span, from + span, tip + span * .14f, tip - span * .14f,
                    Alpha(color, weight * (i == 0 ? .87f : .62f)));
            }
        }

        private Vector3 AimAxis(Vector3 from, ArenaPoint cursor)
        {
            var aim = Floor(cursor) - from;
            return aim.sqrMagnitude < .000001f ? ArenaProjection.ToWorld(fighter.Facing, 0) : aim.normalized;
        }

        private void DrawOrder()
        {
            var p = orderFocus == null ? orderPoint : Floor(presentation.DisplayPosition(orderFocus));
            float fade = Mathf.Clamp01(orderLeft * 6);
            var color = Alpha(attackOrder ? Scarlet : Cyan, fade);
            float size = orderFocus == null ? .6f : 1.4f;
            float r = (size + Mathf.Pow(orderLeft / OrderDuration, 4) * .95f) * S;
            Ring(p, r, .105f, color);
            if (orderFocus == null) Diamond(p, .16f, color);
            foreach (var n in Directions)
            {
                Vector3 tip = p + n * (r + .18f * S);
                Vector3 tail = tip + n * (.45f * S);
                Vector3 side = Vector3.Cross(n, Vector3.up) * (.42f * S);
                Line(tip, tail + side, .16f, color);
                Line(tip, tail - side, .16f, color);
            }
        }

        private void Reticle(Vector3 p)
        {
            Ring(p, .67f * S, .11f, Scarlet);
            Diamond(p, .13f, Scarlet);
            foreach (var n in Directions)
                Line(p + n * (.46f * S), p + n * (1.09f * S), .13f, Scarlet);
        }

        private void Area(Vector3 origin, Vector3 axis, float length, float width, bool triangle, Color color)
        {
            var end = origin + axis * length;
            var side = Vector3.Cross(Vector3.up, axis) * width;
            var a = triangle ? origin : origin - side;
            var b = triangle ? origin : origin + side;
            Quad(a, b, end + side, end - side, Alpha(color, .17f * color.a));
            if (!triangle) Line(a, b, .09f, color);
            Line(a, end - side, .085f, color);
            Line(b, end + side, .085f, color);
            Line(end + side, end - side, .1f, color);
        }

        private Vector3 Arrow(Vector3 from, Vector3 direction, float range, Color color)
        {
            // Put the chevron on the visible side of the obstacle, including
            // when the cursor points deep into a bank to aim a throw.
            if (Physics.Raycast(from, direction, out var hit, range, ArenaFloor.ObstacleMask,
                QueryTriggerInteraction.Ignore))
                range = Mathf.Max(.25f * S, hit.distance - .35f * S);
            var end = from + direction * range;
            var side = Vector3.Cross(Vector3.up, direction) * Mathf.Min(Arena.MarkerRadius, range * .3f);
            var stem = end - direction * Mathf.Min(1.65f * S, range * .42f);
            Quad(from - side, from + side, stem + side, stem - side, Alpha(color, color.a * .13f));
            Line(from, end, .16f, color);
            Line(end, stem + side, .28f, color);
            Line(end, stem - side, .28f, color);
            return end;
        }

        private static Color Alpha(Color c, float a) => new Color(c.r, c.g, c.b, a);

        private void Ring(Vector3 p, float radius, float width, Color color) =>
            Band(p, radius / S, 0, radius / S + width, 0, color);

        private void Band(Vector3 p, float r0, float y0, float r1, float y1, Color color)
        {
            Vector3 prev = Vector3.forward;
            for (int i = 1; i <= 40; i++)
            {
                float a = i * Mathf.PI / 20;
                var n = new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a));
                Vector3 At(Vector3 v, float r, float y) => p + S * (v * r + Vector3.up * y);
                Quad(At(prev, r0, y0), At(n, r0, y0), At(n, r1, y1), At(prev, r1, y1), color);
                prev = n;
            }
        }

        private void Line(Vector3 a, Vector3 b, float width, Color color)
        {
            var side = Vector3.Cross(Vector3.up, b - a).normalized * (width * .5f * S);
            Quad(a - side, a + side, b + side, b - side, color);
        }

        private void Diamond(Vector3 p, float size, Color color)
        {
            var x = Vector3.right * (size * S);
            var z = Vector3.forward * (size * S);
            Quad(p - x, p + z, p + x, p - z, color);
        }

        private void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color color)
        {
            int i = points.Count;
            points.Add(a); points.Add(b); points.Add(c); points.Add(d);
            for (int j = 0; j < 4; j++) colors.Add(color);
            indices.Add(i); indices.Add(i + 1); indices.Add(i + 2);
            indices.Add(i); indices.Add(i + 2); indices.Add(i + 3);
        }

        public void Dispose()
        {
            Object.Destroy(mesh);
            Object.Destroy(ink);
        }
    }
}
