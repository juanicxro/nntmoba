using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.Client
{
    internal sealed partial class TrainingEffects
    {
        private static readonly Color Red = new Color(1.9f, .023f, .037f);
        private static readonly Color Core = new Color(2.4f, .28f, .19f);
        private NascimentoAvatar Rig => presentation.Nascimento;
        private Transform cylinder;
        private struct Accent
        {
            public FighterMove Move;
            public Vector3 From, Axis;
            public Transform Target;
            public float Age, Length;
        }
        // The charge, detonation, flight and a following dash can overlap.
        private readonly List<Accent> accents = new List<Accent>(8);

        private void AttachBreach(Transform root)
        {
            cylinder = Object.Instantiate(Rig.cylinder, root, false).transform;
            var bounds = cylinder.GetComponentInChildren<Renderer>().bounds;
            cylinder.localScale *= (1.7f * S) / bounds.size.y;
            cylinder.gameObject.SetActive(false);
        }

        private void NascimentoCast(FighterMove move, ArenaPoint start, ArenaPoint direction, Transform target)
        {
            if (move is FighterMove.Charge or FighterMove.Breach) return;
            float length = move switch
            {
                FighterMove.Roar => N.RoarTime,
                FighterMove.DragRush => N.HuntRange / N.HuntSpeed,
                FighterMove.Frenzy => .41f,
                FighterMove.Slam or FighterMove.Detonate => .35f,
                FighterMove.Flash => .22f,
                FighterMove.Pierce => .14f,
                _ => .31f
            };
            accents.Add(new Accent
            {
                Move = move, From = Floor(move == FighterMove.Flash ? fighter.FlashStart : start),
                Axis = ArenaProjection.ToWorld(direction, 0), Target = target, Length = length
            });
        }

        private void DrawMark(CombatTarget target, Vector3 p)
        {
            if (target.Health <= 0) return;
            if (target.ExposedLeft > 0)
            {
                Ring(p, 1.49f*S, .13f, Red);
                foreach (var n in Directions) Line(p+n*(1.79f*S), p+n*(2.06f*S), .13f, Red);
            }
            if (target.RootLeft > 0 || target.Dragged)
            {
                Ring(p, 1.01f*S, .10f, Core);
                Band(p, 1.06f, 0, 1.06f, .72f, Alpha(Red, .25f));
                Ring(p+Vector3.up*(.72f*S), 1.02f*S, .08f, Red);
            }
            else if (target.InBreach) Ring(p, 1.35f*S, .08f, Red);
        }

        private void DrawNascimento(float dt, Vector3 center, ArenaPoint? cursor, Command? preview)
        {
            bool deployed = fighter.BreachLeft > 0;
            if (cylinder.gameObject.activeSelf != deployed) cylinder.gameObject.SetActive(deployed);
            if (deployed)
            {
                var p = Floor(fighter.BreachCenter);
                cylinder.position = p - Vector3.up * (.12f*S);
                Zone(p, fighter.BreachLeft/N.BreachDuration);
            }

            if (fighter.IsCharging)
            {
                var direction = ArenaProjection.ToWorld(fighter.Facing, 0);
                float length = fighter.LaserRange;
                var end = center + direction * length;
                Area(center, direction, length, fighter.AimWidth, false, Alpha(Red, .8f));
                Line(center, end, Mathf.Lerp(.22f, .07f, fighter.Charge), Red);
                Diamond(end, .22f, Core);
                if (length > S)
                    Line(Rig.Muzzle.position, center + direction * Mathf.Min(3*S, length), .055f, Alpha(Red, .75f));
            }
            else if (cursor.HasValue && preview.HasValue)
            {
                var facing = AimAxis(center, cursor.Value);
                switch (preview.Value)
                {
                    case Command.W:
                        if (!fighter.IsWorgen) Zone(Floor(fighter.BreachPoint(cursor.Value)), 1);
                        break;
                    case Command.E:
                        Arrow(center, facing, fighter.IsWorgen ? N.RetreatRange : N.AdvanceRange, Red);
                        break;
                    case Command.R:
                        Arrow(center, facing, N.HuntRange, Red);
                        break;
                    case Command.Q:
                        var end = Arrow(center, facing, N.LungeRange, Red);
                        Arc(end, facing, N.SlashReach, -N.SlashHalfAngle, N.SlashHalfAngle, .13f, Red);
                        break;
                }
            }

            for (int i = accents.Count-1; i >= 0; i--)
            {
                var fx = accents[i];
                bool inFlight = fx.Move == FighterMove.Pierce && fighter.PierceActive;
                if (!inFlight) fx.Age += dt;
                if (fx.Age > fx.Length) { accents.RemoveAt(i); continue; }
                DrawAccent(fx, center);
                accents[i] = fx;
            }
        }

        private void Zone(Vector3 p, float life)
        {
            float radius = N.BreachRadius;
            Band(p, 0, 0, radius/S, 0, Alpha(Red, .068f));
            Ring(p, radius, .12f, Red);
            Arc(p, Vector3.forward, radius-.29f*S, 0, 360*life, .07f, Core);
            foreach (var n in Directions) Line(p+n*(radius-.56f*S), p+n*(radius+.16f*S), .13f, Red);
            Ring(p, .71f*S, .09f, Core);
        }

        private void DrawAccent(Accent fx, Vector3 center)
        {
            float t = fx.Age / fx.Length;
            float fade = Mathf.Clamp01((1-t)*2);
            Color color = Alpha(Red, fade);
            Vector3 high = Vector3.up * (1.75f*S);
            switch (fx.Move)
            {
                case FighterMove.RangedBasic:
                case FighterMove.Pierce:
                    bool basic = fx.Move == FighterMove.RangedBasic;
                    if (basic && (fx.Age < NascimentoAvatar.RangedContact - .025f || fx.Target == null)) break;
                    var end = (basic ? fx.Target.position : Floor(fighter.PiercePosition)) + high;
                    var muzzle = Rig.ShowingWolf ? fx.From + high : Rig.Muzzle.position;
                    float thickness = basic ? .095f : .17f + fighter.PiercePower * .15f;
                    Line(muzzle, end, thickness * 2.6f, Alpha(Red, .15f*fade));
                    Line(muzzle, end, thickness, color);
                    Line(muzzle, end, thickness*.33f, Alpha(Core, fade));
                    Diamond(end, .35f*fade, Core);
                    break;
                case FighterMove.Roar:
                    Ring(fx.From, (.6f+4.7f*t)*S, .18f, color);
                    Ring(fx.From, (.3f+4.2f*t)*S, .06f, color);
                    Arrow(fx.From, fx.Axis, N.HuntRange, Alpha(Red,.65f));
                    break;
                case FighterMove.Detonate:
                case FighterMove.Slam:
                    float radius = fx.Move == FighterMove.Slam ? 4.7f*S : N.BreachRadius;
                    Ring(fx.From, radius*Mathf.Sqrt(t), .3f*fade, color);
                    Ring(fx.From, radius*t*.81f, .13f, color);
                    if (fx.Move == FighterMove.Slam)
                        Ring(Rig.Chest.position, radius*t*.75f, .11f, color);
                    break;
                case FighterMove.DragRush:
                    if (fighter.GroundDash != FighterMove.DragRush) return;
                    var side = Vector3.Cross(Vector3.up, fx.Axis)*N.HuntHalfWidth;
                    float span = Mathf.Min(6.8f*S, Vector3.Distance(fx.From, center));
                    var tail = center - fx.Axis * span;
                    Quad(tail-side*.22f, tail+side*.22f, center+side, center-side, Alpha(Red, .12f));
                    Line(tail-side*.22f, center-side, .13f, color);
                    Line(tail+side*.22f, center+side, .13f, color);
                    Arc(center, fx.Axis, N.HuntHalfWidth, -90, 90, .15f, Red);
                    break;
                case FighterMove.Retreat:
                case FighterMove.Advance:
                    Line(fx.From, center, .17f, color);
                    Ring(fx.From, (1+1.8f*t)*S, .09f, color);
                    break;
                case FighterMove.Flash:
                    var claw = Rig.RightClaw.position;
                    Line(fx.From+high, claw, .5f*fade, Alpha(Red, .16f*fade));
                    Line(fx.From+high, claw, .18f*fade, color);
                    Line(fx.From+high*.75f, Rig.LeftClaw.position, .09f, color);
                    Line(fx.From, center, .14f, color);
                    break;
                case FighterMove.Frenzy:
                    Arc(center+high*.58f, fx.Axis, N.SpinRadius, 480*t-165, 480*t, .16f, color);
                    Arc(center+high*.77f, fx.Axis, N.SpinRadius*.87f, 480*t+15, 480*t+180, .11f, color);
                    Ring(center, N.SpinRadius, .075f, color);
                    break;
                case FighterMove.SlashLeft:
                case FighterMove.SlashRight:
                case FighterMove.Jugular:
                    bool left = fx.Move == FighterMove.SlashLeft;
                    bool lunge = fx.Move == FighterMove.Jugular;
                    float reach = lunge ? N.SlashReach : fx.Target != null ?
                        Mathf.Min(N.MeleeReach, Vector3.Distance(center, fx.Target.position)) : N.MeleeReach;
                    var hand = left ? Rig.LeftClaw : Rig.RightClaw;
                    var point = center+Vector3.up*Mathf.Clamp(hand.position.y, S, 2.55f*S);
                    float angle = (left ? 1 : -1) * (135*t-68);
                    for (int j = 0; j < (lunge ? 3 : 1); ++j)
                        Arc(point-Vector3.up*(.26f*S*j), fx.Axis, reach-j*.15f*S, angle-34, angle+34, .135f, color);
                    break;
            }
        }

        private void Arc(Vector3 p, Vector3 forward, float radius, float from, float to, float width, Color color)
        {
            int steps = Mathf.Max(2, Mathf.CeilToInt(Mathf.Abs(to-from)/7));
            var side = Vector3.Cross(Vector3.up, forward);
            Vector3 Point(float a) => p + (forward*Mathf.Cos(a) + side*Mathf.Sin(a))*radius;
            var previous = Point(from*Mathf.Deg2Rad);
            for (int i = 1; i <= steps; i++)
            {
                var next = Point(Mathf.Lerp(from, to, i/(float)steps)*Mathf.Deg2Rad);
                Line(previous, next, width, color);
                previous = next;
            }
        }
    }
}
