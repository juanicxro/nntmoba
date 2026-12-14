using System;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.InputSystem;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Client
{
    internal sealed class TrainingArena : IDisposable
    {
        public FighterState State { get; }
        public bool SwitchRequested { get; private set; }

        private readonly ArenaInput input;
        private readonly Camera camera;
        private readonly FighterHud hud;
        private readonly FighterView view;
        private readonly FighterControls controls;

        public TrainingArena(LocalMarker player, MarkerState body, ArenaInput input, FighterKind kind)
        {
            this.input = input;
            camera = input.GetComponent<Camera>();
            var targets = TrainingTargets(kind == FighterKind.Nascimento ? NascimentoConfig.TrainingArmor : 0);
            State = new FighterState(body, targets, kind: kind);
            view = new FighterView(player, State);
            hud = new FighterHud(State, camera, view);
            controls = new FighterControls(input, State, hud, view, Pick);
            input.OverTrainingHud = p => hud.Contains(p, controls.Aim.HasValue);
        }

        public void Step(float dt)
        {
            controls.BeforeStep();
            State.Step(dt);

            var keys = Keyboard.current;
            if (keys != null && input.isActiveAndEnabled && !input.MenuOpen)
            {
                if (keys.f1Key.wasPressedThisFrame) hud.Help = !hud.Help;
                if (keys.f3Key.wasPressedThisFrame) State.ReceiveDamage(State.HealthCap * TestDamageRatio);
                if (keys.f4Key.wasPressedThisFrame)
                {
                    if (State.IsNascimento)
                        foreach (var target in State.Targets) target.Heal(NascimentoConfig.TestHeal);
                    else State.CycleLombra();
                }
                if (keys.f5Key.wasPressedThisFrame) State.ResetCooldowns();
                if (keys.f6Key.wasPressedThisFrame) State.ToggleShooter();
                if (keys.f7Key.wasPressedThisFrame) SwitchRequested = true;
                if (State.IsNascimento && keys.f8Key.wasPressedThisFrame)
                    State.Targets[0].Concealed = !State.Targets[0].Concealed;
            }

            SwitchRequested |= controls.SwitchRequested;
            if (SwitchRequested) return;
            controls.AfterStep(dt);
            ArenaPoint? cursor = null;
            var ray = input.CursorRay;
            if (ray.HasValue && ArenaInput.TryGround(ray.Value, out var world, out _))
                cursor = ArenaProjection.FromWorld(world);
            var hover = cursor.HasValue ? Pick(input.Cursor) : null;
            var preview = controls.Aim;
            if (State.Clinched && !input.MenuOpen && hud.Settings[Skill.Q] == CastMode.QuickCast)
                preview = Command.Q;
            view.Step(dt, hover, cursor, preview);
            hud.Step(dt);
        }

        // The arena shader keeps a vertical line directly above its foot in X.
        // Project a capsule with that same correction instead of adding colliders
        // to a layer that is also used by the movement ray.
        private CombatTarget Pick(Vector2 pixel)
        {
            CombatTarget result = null;
            float best = float.PositiveInfinity;
            for (int i = 0; i < State.Targets.Count; i++)
            {
                var target = State.Targets[i];
                if (!target.Targetable) continue;
                var foot = ArenaProjection.ToWorld(view.DisplayPosition(target), 0);
                var bottom = camera.WorldToScreenPoint(foot);
                if (bottom.z <= 0) continue;
                float top = camera.WorldToScreenPoint(foot + Vector3.up * FighterView.DummyHeight).y;
                float r = camera.WorldToScreenPoint(foot + camera.transform.right * Arena.MarkerRadius).x - bottom.x;
                float x = pixel.x - bottom.x, y = pixel.y - Mathf.Clamp(pixel.y, bottom.y, top);
                float d = x * x + y * y;
                if (d > r * r || d >= best) continue;
                result = target;
                best = d;
            }
            return result;
        }

        public void Draw() => hud.Draw(view.ThrowTip, controls.Aim, input.MenuOpen, input.Cursor);

        public void Dispose()
        {
            if (input != null) input.OverTrainingHud = null;
            controls.Dispose();
            hud.Dispose();
            view.Dispose();
        }
    }
}
