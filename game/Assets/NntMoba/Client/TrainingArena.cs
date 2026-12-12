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

        private readonly ArenaInput input;
        private readonly Camera camera;
        private readonly FighterHud hud;
        private readonly FighterView view;

        public TrainingArena(LocalMarker player, MarkerState body, ArenaInput input, Mesh traveller)
        {
            this.input = input;
            camera = input.GetComponent<Camera>();
            State = new FighterState(body, TrainingTargets());
            hud = new FighterHud(State, camera);
            view = new FighterView(player, traveller, State);
            input.OverTrainingHud = hud.Contains;
        }

        public void Step(float dt)
        {
            // Advance the elapsed interval before consuming this frame's
            // commands. A fresh cast gets its full duration on the first render.
            State.Step(dt);
            bool aiming = input.TryAim(out var cursor, out var pixel);
            var hover = aiming ? Pick(pixel) : null;
            if (input.TryReadPress(out var ray))
            {
                // Use the press, not the mouse's possibly newer position.
                var picked = Pick(camera.WorldToScreenPoint(ray.origin));
                if (picked != null) State.Attack(picked);
                else if (ArenaInput.TryProject(ray, out var destination)) State.Move(destination);
            }

            var keys = Keyboard.current;
            if (keys != null && input.isActiveAndEnabled)
            {
                if (keys.f1Key.wasPressedThisFrame) hud.Help = !hud.Help;
                if (keys.f3Key.wasPressedThisFrame) State.ReceiveDamage(MaxHealth * TestDamageRatio);
                if (keys.f4Key.wasPressedThisFrame) State.CycleLombra();
                if (keys.f5Key.wasPressedThisFrame) State.ResetCooldowns();
                if (keys.f6Key.wasPressedThisFrame) State.ToggleShooter();
                if (keys.sKey.wasPressedThisFrame) State.Stop();

                // Dispatch at most one choice per frame. A second pressed key
                // cannot slip through to the normal kit on clinch exit.
                if (keys.qKey.wasPressedThisFrame && aiming) State.Cast(Skill.Q, cursor);
                else if (keys.wKey.wasPressedThisFrame) State.Cast(Skill.W, cursor);
                else if (keys.eKey.wasPressedThisFrame && (aiming || State.Clinched)) State.Cast(Skill.E, cursor);
                else if (keys.rKey.wasPressedThisFrame && aiming) State.Cast(Skill.R, cursor);
            }

            view.Step(dt, hover, aiming ? cursor : (ArenaPoint?)null);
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
                var foot = ArenaProjection.ToWorld(target.Position, 0);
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

        public void Draw() => hud.Draw(view.ThrowTip);

        public void Dispose()
        {
            if (input != null) input.OverTrainingHud = null;
            hud.Dispose();
            view.Dispose();
        }
    }
}
