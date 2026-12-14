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
        private readonly Dictionary<CombatTarget, Pad> pads = new Dictionary<CombatTarget, Pad>();
        private readonly Mesh dummy;
        private readonly TigreAvatar character;
        internal NascimentoAvatar Nascimento { get; }
        private readonly Material normal, ghost;
        private readonly MaterialPropertyBlock tint = new MaterialPropertyBlock();
        private readonly TrainingEffects effects;
        private readonly TrainingAudio audio;
        private readonly List<HitCue> cues = new List<HitCue>(8);
        private CombatTarget clinchTarget;
        private float delay, sway;
        private bool teep, teepPush, hot, clinched;
        public event Action<CombatTarget, HitKind, float> ImpactShown;

        private struct HitCue
        {
            public CombatTarget Target;
            public HitKind Kind;
            public float Damage, Wait, Sway, PressTime, PressAngle;
        }

        // Training bodies can be pushed on the very tick a skill is issued.
        // Hold the rendered pad until contact, then catch up to the true path.
        // Nothing here writes a position back into the combat state.
        private sealed class Pad
        {
            public MeshRenderer Body;
            public float Recoil, Hold, Speed, Sway, Pull, PullTime;
            public float PressLeft, PressScale, RecoilAngle;
            private float pressTime;
            private const float Dwell = .05f, ReturnTime = .085f;
            public bool Moving => Hold > 0 || Speed > 0;

            public void React(HitCue cue)
            {
                Sway = cue.Sway;
                pressTime = cue.PressTime;
                RecoilAngle = pressTime > 0 ? cue.PressAngle : 12;
                // Wait can be negative by the fraction of the update that
                // already elapsed after first contact.
                Recoil = pressTime > 0 ? Mathf.Max(0, pressTime + Dwell + ReturnTime + cue.Wait) : .17f;
            }

            public float Deflection()
            {
                if (pressTime <= 0) return Mathf.Sin(Recoil * Mathf.PI / .17f);
                // Load the pad as the sole advances, then keep it compressed
                // until the leg begins to fold back under the knee.
                if (Recoil <= ReturnTime) return Mathf.SmoothStep(0, 1, Recoil / ReturnTime);
                float left = Mathf.Clamp01((Recoil - ReturnTime - Dwell) / pressTime);
                return 1 - left * left;
            }

            public void Follow(Vector3 destination, float dt)
            {
                if (Hold > 0)
                {
                    Hold -= dt;
                    if (Hold > 0) return;
                    dt = -Hold;
                }
                if (Speed > 0)
                {
                    // Integrate the decelerating sole over just the part of
                    // this tick before release. The balance follows the push.
                    float pressing = Mathf.Min(PressLeft, dt);
                    float step = PressScale * pressing * (2 * PressLeft - pressing) + Speed * (dt - pressing);
                    PressLeft -= pressing;
                    Body.transform.position = Vector3.MoveTowards(Body.transform.position, destination, step);
                    if (Body.transform.position == destination) Speed = PressLeft = 0;
                }
                else Body.transform.position = destination;
            }
        }

        public FighterView(LocalMarker marker, FighterState fighter)
        {
            state = fighter;
            root = new GameObject("Treino");
            player = marker.GetComponent<MeshRenderer>();
            normal = player.sharedMaterial;
            character = marker.Character;
            if (state.IsNascimento)
            {
                Nascimento = marker.Nascimento;
                Nascimento.Bind(state);
            }
            else character.Bind(state);
            var shader = Resources.Load<Shader>("TrainingFeedback");
            ghost = new Material(shader) { name = "Clínche" };
            ghost.SetFloat("_Ghost", 1);
            ghost.SetFloat("_WriteDepth", 1);
            ghost.SetFloat("_Cull", 2);
            dummy = BuildDummy();
            for (int i = 0; i < state.Targets.Count; i++)
            {
                var bag = new GameObject($"Dummy {i + 1}");
                bag.transform.SetParent(root.transform, false);
                bag.transform.localScale = Vector3.one * Arena.Scale;
                bag.AddComponent<MeshFilter>().sharedMesh = dummy;
                var renderer = bag.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = normal;
                var target = state.Targets[i];
                bag.transform.position = ArenaProjection.ToWorld(target.Position, 0);
                pads.Add(target, new Pad { Body = renderer });
                tint.SetColor("_BaseColor", new Color(1, .16f, .075f));
                renderer.SetPropertyBlock(tint);
            }
            effects = new TrainingEffects(root, shader, state, character, this);
            audio = new TrainingAudio(root);
            state.Performed += Animate;
            state.Impact += Impact;
        }

        public ArenaPoint DisplayPosition(CombatTarget target) =>
            ArenaProjection.FromWorld(pads[target].Body.transform.position);

        // A wall collision can already have happened in simulation while
        // the displayed bag is still waiting for the sole to reach it.
        public bool ShowStun(CombatTarget target) => target.StunRemaining > 0 && !pads[target].Moving;

        private void Animate(FighterMove move, ArenaPoint origin, ArenaPoint direction, bool enhanced)
        {
            if (state.IsNascimento)
            {
                delay = Nascimento.Perform(move);
                Transform focus = state.AttackTarget != null ? pads[state.AttackTarget].Body.transform : null;
                effects.Cast(move, origin, direction, enhanced, focus);
                audio.Cast(move);
                return;
            }
            character.Perform(move, enhanced);
            delay = character.ContactDelay;
            sway = move is FighterMove.LowKick or FighterMove.Elbow ? -15 : 0;
            teep = move == FighterMove.Teep;
            teepPush = teep && enhanced;
            if (move == FighterMove.Clinch) clinchTarget = state.ClinchTarget;
            if (clinchTarget != null && move is FighterMove.Pressure or FighterMove.Throw or FighterMove.Finish)
                pads[clinchTarget].PullTime = delay;
            if (move == FighterMove.Throw && clinchTarget != null)
            {
                var opponent = pads[clinchTarget];
                opponent.PressLeft = 0;
                opponent.Hold = delay;
                opponent.Speed = MuayThaiFighterConfig.ThrowSpeed * 1.65f;
            }
            Transform pad = character.Contact != null && state.AttackTarget != null
                ? pads[state.AttackTarget].Body.transform : null;
            effects.Cast(move, origin, direction, enhanced, pad);
            audio.Cast(move);
        }

        private void Impact(CombatTarget victim, HitKind kind, float amount)
        {
            if (!state.IsNascimento && kind != HitKind.Immune) character.RenewGuard();
            var cue = new HitCue { Target = victim, Kind = kind, Damage = amount, Wait = delay, Sway = sway };
            if (victim == null)
            {
                Show(cue);
                return;
            }
            if (teep && kind is not (HitKind.Wall or HitKind.Clash))
            {
                var pad = pads[victim];
                var delta = pad.Body.transform.position - ArenaProjection.ToWorld(state.Position, 0);
                float gap = delta.magnitude - .76f * Arena.Scale;
                cue.Wait = character.TeepContact(gap, out cue.PressTime, out float travel);
                // A fixed pad rotates around its base. At the contact height
                // (~2.24 units), ten degrees absorb about .40 units of travel.
                cue.PressAngle = teepPush ? 3 : Mathf.Clamp(25 * travel / Arena.Scale, 3, 21);
                if (teepPush)
                {
                    pad.Hold = cue.Wait;
                    pad.PressLeft = cue.PressTime;
                    // Three degrees of tilt contribute about .11 units.
                    pad.PressScale = Mathf.Max(0, travel - .11f * Arena.Scale) / (cue.PressTime * cue.PressTime);
                    pad.Speed = MuayThaiFighterConfig.PushSpeed * 1.8f;
                }
            }
            cues.Add(cue);
        }

        private void Show(HitCue cue)
        {
            if (cue.Target != null && !cue.Target.Visible) return;
            effects.Hit(cue.Target != null ? DisplayPosition(cue.Target) : state.Position, cue.Kind);
            audio.Hit(cue.Kind);
            if (cue.Target != null) pads[cue.Target].React(cue);
            ImpactShown?.Invoke(cue.Target, cue.Kind, cue.Damage);
        }

        private void Reactions(float dt)
        {
            delay = sway = 0;
            teep = teepPush = false;
            for (int i = 0; i < cues.Count;)
            {
                var cue = cues[i];
                cue.Wait -= dt;
                bool collision = cue.Kind is HitKind.Wall or HitKind.Clash;
                if (cue.Wait > .00001f || (collision && pads[cue.Target].Moving))
                {
                    cues[i++] = cue;
                    continue;
                }
                Show(cue);
                cues.RemoveAt(i);
            }
        }

        public void Order(ArenaPoint point, bool attack, CombatTarget focus) => effects.Order(point, attack, focus);

        public void Step(float dt, CombatTarget hover, ArenaPoint? cursor, Command? preview)
        {
            player.transform.position = ArenaProjection.ToWorld(state.Position, .35f);
            if (state.IsNascimento) Nascimento.Sample(dt);
            else character.Sample(dt);
            if (hot != state.Heated || clinched != state.Clinched)
            {
                hot = state.Heated;
                clinched = state.Clinched;
                player.sharedMaterial = clinched ? ghost : normal;
                player.GetPropertyBlock(tint);
                tint.SetColor("_BaseColor", hot ? new Color(2.4f, 1.05f, .08f) : normal.GetColor("_BaseColor"));
                player.SetPropertyBlock(tint);
                character.Appearance();
            }
            foreach (var pair in pads)
                pair.Value.Follow(ArenaProjection.ToWorld(pair.Key.Position, 0), dt);
            Reactions(dt);
            foreach (var pair in pads)
            {
                var target = pair.Key;
                var pad = pair.Value;
                var renderer = pad.Body;
                var delta = ArenaProjection.ToWorld(state.Position, 0) - renderer.transform.position;
                renderer.enabled = target.Visible;
                float tug = target.Dragged ? 24 : pad.PullTime > 0 ? 9 : 0;
                if (target.Clinched)
                {
                    float seconds = MuayThaiFighterConfig.ClinchDuration - state.ClinchLeft;
                    tug = 5.5f + .72f * Mathf.Cos((seconds - .32f) * Mathf.PI * 4);
                }
                pad.PullTime = Mathf.Max(0, pad.PullTime - dt);
                pad.Pull = Mathf.MoveTowards(pad.Pull, tug, 95 * dt);
                float lean = target.Health <= 0 ? -68 : pad.Pull;
                float pulse = pad.Deflection();
                float response = pad.Sway == 0 ? Mathf.Lerp(pad.RecoilAngle, 5, pad.Pull / 5.5f) : 5;
                lean -= response * pulse;
                pad.Recoil = Mathf.Max(0, pad.Recoil - dt);
                var yaw = Quaternion.LookRotation(delta.sqrMagnitude < .001f ? Vector3.back : delta);
                renderer.transform.rotation = yaw * Quaternion.Euler(lean, 0, pad.Sway * pulse);
                renderer.sharedMaterial = target.Clinched ? ghost : normal;
            }
            effects.Draw(dt, hover, cursor, preview);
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
            if (player != null)
            {
                player.sharedMaterial = normal;
                player.SetPropertyBlock(null);
                if (character != null) character.Bind(null);
            }
            if (root != null) root.SetActive(false);
            Object.Destroy(root);
            Object.Destroy(ghost);
            Object.Destroy(dummy);
        }
    }
}
