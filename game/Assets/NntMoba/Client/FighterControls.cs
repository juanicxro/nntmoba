using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    // One owner for a pending confirmation. Only the exact key that armed
    // an On Release aim may commit it. Clearing Aim also disarms that key.
    internal sealed class FighterControls : IDisposable
    {
        private const float RepeatInterval = .085f, CastWindow = .1f;
        private readonly ArenaInput input;
        private readonly FighterState fighter;
        private readonly FighterHud hud;
        private readonly FighterView view;
        private readonly Func<Vector2, CombatTarget> pick;
        private readonly List<CommandEvent> events = new List<CommandEvent>(8);
        private (Skill skill, ArenaPoint cursor)? buffered;
        private float nextMove;
        private bool repeating, clinched;
        public Command? Aim { get; private set; }
        public bool SwitchRequested { get; private set; }
        private bool Human => fighter.IsNascimento && !fighter.IsWorgen;

        public FighterControls(ArenaInput input, FighterState fighter, FighterHud hud,
            FighterView view, Func<Vector2, CombatTarget> pick)
        {
            this.input = input;
            this.fighter = fighter;
            this.hud = hud;
            this.view = view;
            this.pick = pick;
            input.CommandReceived += events.Add;
            input.InputReset += Reset;
        }

        private void Cancel(bool keepMoving = false)
        {
            Aim = null;
            fighter.CancelCharge();
            buffered = null;
            if (!keepMoving) repeating = false;
        }

        private void Reset()
        {
            Cancel();
            events.Clear();
        }

        private bool Pressed(Command button)
        {
            for (int i = 0; i < events.Count; i++)
                if (events[i].Button == button && !events[i].Released) return true;
            return false;
        }

        private bool StartingAim()
        {
            // Check intent, not availability. Stun and cooldown timers can
            // cross their thresholds between BeforeStep and AfterStep.
            foreach (var e in events)
            {
                if (e.Released) continue;
                if (e.Button == Command.AttackMove && !hud.Settings.InstantAttackMove)
                    return true;
                if (e.Button > Command.R) continue;
                var slot = (Skill)e.Button;
                if (Human && slot == Skill.Q) return true;
                if (!ControlSettings.IsInstant(slot, fighter) && hud.Settings[slot] != CastMode.QuickCast)
                    return true;
            }
            return false;
        }

        private bool Available(Skill skill) => fighter.Clinched ? skill != Skill.R :
            !fighter.Locked && fighter.Cooldown(skill) <= CastWindow;

        private bool HandleMenu()
        {
            if (Pressed(Command.Menu))
            {
                if (input.MenuOpen || (!Aim.HasValue && !buffered.HasValue && !StartingAim()))
                    input.MenuOpen = !input.MenuOpen;
                return true;
            }
            foreach (var e in events)
            {
                if (e.Button != Command.Confirm) continue;
                if (input.MenuOpen)
                {
                    if (!hud.ClickPanel(e.Pixel)) continue;
                    input.MenuOpen = false;
                    return true;
                }
                if (hud.ClickedSwitch(e.Pixel))
                {
                    SwitchRequested = true;
                    return true;
                }
                if (hud.ClickedMenu(e.Pixel))
                {
                    input.MenuOpen = true;
                    return true;
                }
            }
            return input.MenuOpen;
        }

        // Run interruptions before the next attack tick. A cancel wins even
        // if the mouse and key-up arrived in reverse order in the same frame.
        public void BeforeStep()
        {
            if (fighter.StunLeft > 0 || fighter.Dashing || fighter.Clinched != clinched) Cancel();
            if (events.Count == 0) return;
            if (Pressed(Command.Stop))
            {
                fighter.Stop();
                Reset();
            }
            else if (HandleMenu()) Reset();
            else if (Pressed(Command.Order))
            {
                // A live Q channel permits right-click movement, including a
                // direction change on the frame the key goes up.
                bool walkAndAim = Human && !fighter.ChargeFrozen &&
                    (fighter.IsCharging || Pressed(Command.Q));
                if (!walkAndAim && (Aim.HasValue || StartingAim()))
                {
                    Reset();
                    return;
                }
                if (!walkAndAim) Cancel();
                if (fighter.Locked) return;
                foreach (var e in events)
                    if (e.Button == Command.Order) Order(e, false);
            }
            else if (Aim.HasValue && (Pressed(Command.Q) || Pressed(Command.W) ||
                Pressed(Command.E) || Pressed(Command.R) || Pressed(Command.AttackMove)))
                Cancel();
        }

        public void AfterStep(float dt)
        {
            if (fighter.Clinched != clinched || fighter.Dashing || fighter.StunLeft > 0)
            {
                clinched = fighter.Clinched;
                Reset();
                return;
            }
            if (!input.isActiveAndEnabled || input.MenuOpen) return;
            // Keep the previous priority of simultaneous clinch choices.
            bool pressure = clinched && Pressed(Command.W);
            foreach (var e in events)
            {
                if (e.Button == Command.Order) continue;
                if (pressure && e.Button == Command.E) continue;
                if (Handle(e)) break;
            }
            events.Clear();

            if (buffered.HasValue && fighter.Cooldown(buffered.Value.skill) <= 0)
            {
                var ready = buffered.Value;
                buffered = null;
                fighter.Cast(ready.skill, ready.cursor);
            }
            if (repeating) FollowCursor(dt);
            if (fighter.IsCharging && input.CursorRay is Ray cursor &&
                ArenaInput.TryGround(cursor, out var aim, out _))
                fighter.AimCharge(ArenaProjection.FromWorld(aim));
            clinched = fighter.Clinched;
        }

        // True ends this frame's dispatch. No second key can escape a clinch
        // into the normal kit after the first finisher.
        private bool Handle(CommandEvent e)
        {
            if (e.Button == Command.Confirm)
            {
                if (!Aim.HasValue || !e.Ray.HasValue) return false;
                if (Aim == Command.AttackMove)
                {
                    Cancel();
                    Order(e, true);
                    return true;
                }
                var skill = (Skill)Aim.Value;
                if (!fighter.IsCharging && hud.Settings[skill] != CastMode.Normal) return false;
                return Commit(skill, e.Ray);
            }

            if (e.Button == Command.AttackMove)
            {
                Cancel();
                if (fighter.Locked) return false;
                if (hud.Settings.InstantAttackMove) Order(e, true);
                else Aim = Command.AttackMove;
                return false;
            }

            var slot = (Skill)e.Button;
            if (e.Released)
            {
                if (Aim != e.Button) return false;
                if (slot == Skill.Q && fighter.IsCharging)
                {
                    if (hud.Settings[slot] != CastMode.Normal) return Commit(slot, e.Ray);
                    fighter.FreezeCharge();
                    return false;
                }
                if (hud.Settings[slot] != CastMode.QuickCastOnRelease) return false;
                return Commit(slot, e.Ray);
            }

            Cancel(keepMoving: slot == Skill.W || (Human && slot == Skill.Q));
            if (!Available(slot)) return false;
            if (Human && slot == Skill.Q)
            {
                if (e.Ray is Ray ray && ArenaInput.TryGround(ray, out var point, out _) &&
                    fighter.BeginCharge(ArenaProjection.FromWorld(point))) Aim = Command.Q;
                return false;
            }
            if (ControlSettings.IsInstant(slot, fighter))
                return Cast(slot, default);
            if (hud.Settings[slot] == CastMode.QuickCast)
                return Commit(slot, e.Ray);
            Aim = e.Button;
            return false;
        }

        private bool Commit(Skill slot, Ray? ray)
        {
            Aim = null;
            // A skill can aim into a wall. Only path orders require walkability.
            if (ray.HasValue && ArenaInput.TryGround(ray.Value, out var world, out _))
                return Cast(slot, ArenaProjection.FromWorld(world));
            fighter.CancelCharge();
            return false;
        }

        private bool Cast(Skill slot, ArenaPoint cursor)
        {
            // Basics do not lock casting. Only queue a confirmed action when
            // the slot itself is about to become available. The sub-kit bypasses it.
            if (clinched || fighter.Cooldown(slot) <= 0) return fighter.Cast(slot, cursor);
            if (fighter.Cooldown(slot) <= CastWindow) buffered = (slot, cursor);
            return true;
        }

        private void Order(CommandEvent e, bool attackMove)
        {
            repeating = false;
            if (!e.Ray.HasValue) return;
            var target = pick(e.Pixel);
            if (target != null)
            {
                if (fighter.Attack(target)) view.Order(target.Position, true, target);
                return;
            }
            // An order that starts on a wall can still drag onto walkable
            // ground. UI presses and direct targets never enter this path.
            repeating = !attackMove && input.HoldingOrder;
            nextMove = RepeatInterval;
            if (!ArenaInput.TryProject(e.Ray.Value, out var goal)) return;
            if (!(attackMove ? fighter.AttackMove(goal) : fighter.Move(goal))) return;
            view.Order(goal, attackMove, null);
        }

        private void FollowCursor(float dt)
        {
            if (!input.HoldingOrder) { repeating = false; return; }
            nextMove -= dt;
            if (nextMove > 0) return;
            nextMove = RepeatInterval;
            var ray = input.CursorRay;
            if (!ray.HasValue || !ArenaInput.TryProject(ray.Value, out var goal)) return;
            var last = fighter.Body.Destination;
            const float tolerance = .08f * Arena.Scale;
            if (fighter.AttackTarget == null && !fighter.IsAttackMoving &&
                Mathf.Abs(goal.X - last.X) < tolerance && Mathf.Abs(goal.Z - last.Z) < tolerance) return;
            if (fighter.Move(goal)) view.Order(goal, false, null);
        }

        public void Dispose()
        {
            if (input == null) return;
            input.CommandReceived -= events.Add;
            input.InputReset -= Reset;
            input.MenuOpen = false;
        }
    }
}
