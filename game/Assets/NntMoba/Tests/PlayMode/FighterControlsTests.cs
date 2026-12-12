using System.Collections;
using NntMoba.Client;
using NntMoba.Simulation;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.PlayMode.Tests
{
    public partial class TrainingArenaTests
    {
        private static readonly Key[] Directional = { Key.Q, Key.E, Key.R };
        private static readonly Skill[] Slots = { Skill.Q, Skill.E, Skill.R };

        private IEnumerator Keys(params Key[] keys)
        {
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(keys));
            yield return null;
        }

        private void Pointer(Vector2 pixel, MouseButton? button = null)
        {
            var state = new MouseState { position = pixel };
            InputSystem.QueueStateEvent(mouse, button.HasValue ? state.WithButton(button.Value) : state);
        }

        private static IEnumerator Frames(int count)
        {
            for (int i = 0; i < count; i++) yield return null;
        }

        private static Vector2 PanelPixel(float x, float y)
        {
            float scale = Mathf.Min(Screen.width / 890f, Screen.height / 778f, 2);
            return new Vector2(Screen.width / 2f + (x - 372) * scale, Screen.height / 2f - (y - 298) * scale);
        }

        private IEnumerator SelectMode(int column, int slot = -1)
        {
            yield return Click(PanelPixel(300 + 167 * column, slot < 0 ? 147 : 209 + 47 * slot), MouseButton.Left);
        }

        [UnityTest]
        public IEnumerator FooterBlocksConfirmationAndTheMenuShortcutDoesNotIssueOrders()
        {
            yield return EnterTraining();
            var footer = new Vector2(.56f * Screen.width, .069f * Screen.height);
            var lane = Pixel(new ArenaPoint(-60.5f, -10.5f));
            yield return Tap(Key.A);
            yield return Click(footer, MouseButton.Left);
            Assert.That(fighter.Body.AtDestination, Is.True);
            Assert.That(fighter.IsAttackMoving, Is.False);
            yield return Click(lane, MouseButton.Left);
            Assert.That(fighter.IsAttackMoving, Is.True);
            yield return Tap(Key.S);
            float scale = Mathf.Clamp(Mathf.Min(Screen.height / 970f, Screen.width / 1480f), .5f, 1.55f);
            yield return Click(new Vector2(198 * scale, Screen.height - 29 * scale), MouseButton.Left);
            yield return SelectMode(0);
            Assert.That(ControlSettings.Load().Global, Is.EqualTo(CastMode.Normal));
            Assert.That(fighter.Body.AtDestination, Is.True);
            yield return Tap(Key.Escape);
            yield return Tap(Key.Q);
            yield return Click(footer, MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Click(lane, MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Positive);
        }

        [UnityTest]
        public IEnumerator ARightClickCancelsANewHoldInTheSameFrameButDoesNotEatAnInstantBuff()
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode(2);
            yield return Tap(Key.Escape);
            var dest = Pixel(new ArenaPoint(-58, 4));
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(Key.Q));
            Pointer(dest, MouseButton.Right);
            yield return Frames(9);
            yield return Keys();
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            Assert.That(fighter.Body.AtDestination, Is.True);
            Pointer(dest);
            yield return null;
            Pointer(dest, MouseButton.Right);
            yield return Keys(Key.W);
            Assert.That(fighter.Cooldown(Skill.W), Is.Positive);
            Assert.That(fighter.Body.AtDestination, Is.False);
            Pointer(Pixel(new ArenaPoint(-61, -3)), MouseButton.Right);
            yield return Frames(7);
            Assert.That(fighter.Body.Destination.Z, Is.Negative);
        }

        [UnityTest]
        public IEnumerator RightDragCanStartOnAnObstacleButNeverOnTheHud()
        {
            yield return EnterTraining();
            var wall = Pixel(new ArenaPoint(-46, 5.5f));
            var floor = Pixel(new ArenaPoint(-56, 2));
            Assert.That(ArenaInput.TryProject(view.ScreenPointToRay(wall), out _), Is.False);
            Pointer(new Vector2(.5f * Screen.width, .065f * Screen.height), MouseButton.Right);
            yield return null;
            Pointer(floor, MouseButton.Right);
            yield return Frames(12);
            Assert.That(fighter.Body.AtDestination, Is.True);
            Pointer(wall);
            yield return null;
            Pointer(wall, MouseButton.Right);
            yield return Frames(7);
            Assert.That(fighter.Body.AtDestination, Is.True);
            Pointer(floor, MouseButton.Right);
            yield return Frames(7);
            Assert.That(fighter.Body.AtDestination, Is.False);
            Assert.That(fighter.Body.Destination.X, Is.EqualTo(-56).Within(.4f));
        }

        [UnityTest]
        public IEnumerator RightCancelWinsWhenTheCooldownEntersTheBufferMidFrame()
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode(2);
            yield return Tap(Key.Escape);
            var target = fighter.Targets[0];
            var start = fighter.Position;
            fighter.Cast(Skill.Q, target.Home);
            fighter.Step(TeepCooldown - .109f);
            Assert.That(fighter.Cooldown(Skill.Q), Is.GreaterThan(.1f));

            InputSystem.QueueStateEvent(keyboard, new KeyboardState(Key.Q));
            Pointer(Pixel(new ArenaPoint(-56, 2)), MouseButton.Right);
            yield return null;
            Assert.That(fighter.Cooldown(Skill.Q), Is.LessThan(.1f));
            Pointer(Pixel(target.Home));
            yield return Keys();
            yield return Frames(12);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            Assert.That(target.Health, Is.EqualTo(DummyHealth - TeepDamage));
            Assert.That(fighter.Position, Is.EqualTo(start));
        }

        [UnityTest]
        public IEnumerator GroundOrdersUseThePressRayAndThrottleFollowUntilStop()
        {
            yield return EnterTraining();
            var origin = fighter.Position;
            var first = new ArenaPoint(-57, 2);
            var second = new ArenaPoint(-60, -5);
            yield return Click(Pixel(first), MouseButton.Left);
            Assert.That(fighter.Body.AtDestination, Is.True);
            Pointer(Pixel(first), MouseButton.Right);
            Pointer(Pixel(second), MouseButton.Right);
            yield return null;
            Assert.That(fighter.Body.Destination.X, Is.EqualTo(first.X).Within(.005f));
            Assert.That(fighter.Body.Destination.Z, Is.EqualTo(first.Z).Within(.005f));
            yield return Frames(2);
            Assert.That(fighter.Body.Destination.X, Is.EqualTo(first.X).Within(.005f));
            yield return Frames(4);
            Assert.That(fighter.Body.Destination.Z, Is.EqualTo(second.Z).Within(.5f));
            yield return Tap(Key.S);
            var stopped = fighter.Position;
            Assert.That(stopped, Is.Not.EqualTo(origin));
            Pointer(Pixel(first), MouseButton.Right);
            yield return Frames(12);
            Assert.That(fighter.Position, Is.EqualTo(stopped));
            Pointer(Pixel(first));
            yield return null;
            yield return Click(Pixel(first));
            var final = fighter.Body.Destination;
            Pointer(Pixel(second));
            yield return Frames(10);
            Assert.That(fighter.Body.Destination, Is.EqualTo(final));
        }

        [UnityTest]
        public IEnumerator AttackMoveHasBothModesAndExplicitTargetsOverrideNearbyEnemies()
        {
            yield return EnterTraining();
            // Aim on the lane above the footer, to the left of dummy 02.
            var p = Pixel(new ArenaPoint(-60.5f, -10.5f));
            Assert.That(p.y, Is.GreaterThan(.17f * Screen.height));
            yield return Tap(Key.A);
            yield return Click(p);
            yield return Click(p, MouseButton.Left);
            Assert.That(fighter.Body.AtDestination, Is.True);
            yield return Tap(Key.A);
            yield return Tap(Key.Escape);
            yield return Click(p, MouseButton.Left);
            Assert.That(fighter.Body.AtDestination, Is.True);
            yield return Tap(Key.A);
            yield return Click(p, MouseButton.Left);
            Assert.That(fighter.IsAttackMoving, Is.True);
            for (int i = 0; i < 150 && fighter.AttackTarget == null; i++) yield return null;
            Assert.That(fighter.AttackTarget, Is.SameAs(fighter.Targets[1]));
            Assert.That(fighter.Body.AtDestination, Is.True);
            yield return Tap(Key.A);
            yield return Click(Pixel(fighter.Targets[2].Position, 1), MouseButton.Left);
            Assert.That(fighter.AttackTarget, Is.SameAs(fighter.Targets[2]));
            yield return Click(Pixel(new ArenaPoint(-62, 0)));
            Assert.That(fighter.AttackTarget, Is.Null);
            yield return Tap(Key.S);
            yield return Tap(Key.Escape);
            yield return Click(PanelPixel(537, 480), MouseButton.Left);
            Assert.That(ControlSettings.Load().InstantAttackMove, Is.True);
            yield return Tap(Key.Escape);
            yield return Tap(Key.A, fighter.Targets[0].Home);
            Assert.That(fighter.AttackTarget, Is.SameAs(fighter.Targets[0]));
        }

        [UnityTest]
        public IEnumerator MenuConsumesWorldCommandsSavesOverridesAndReappliesGlobal()
        {
            yield return EnterTraining();
            var origin = fighter.Position;
            yield return Tap(Key.Escape);
            yield return Click(Pixel(fighter.Targets[0].Home));
            yield return Tap(Key.W);
            yield return SelectMode(0);
            yield return SelectMode(2, 1);
            yield return SelectMode(1, 2);
            yield return SelectMode(2, 3);
            Assert.That(fighter.Position, Is.EqualTo(origin));
            Assert.That(fighter.AttackTarget, Is.Null);
            Assert.That(fighter.Cooldown(Skill.W), Is.Zero);
            var saved = ControlSettings.Load();
            Assert.That(saved.Global, Is.EqualTo(CastMode.Normal));
            Assert.That(saved[Skill.Q], Is.EqualTo(CastMode.Normal));
            Assert.That(saved[Skill.W], Is.EqualTo(CastMode.QuickCastOnRelease));
            Assert.That(saved[Skill.E], Is.EqualTo(CastMode.QuickCast));
            Assert.That(saved[Skill.R], Is.EqualTo(CastMode.QuickCastOnRelease));
            yield return UnloadArena();
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            yield return null;
            view = Camera.main;
            fighter = Object.FindFirstObjectByType<LocalMarker>().Fighter;
            yield return Tap(Key.Q, fighter.Targets[0].Home);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Click(Pixel(fighter.Targets[0].Home), MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Positive);
            yield return Keys(Key.E);
            Assert.That(fighter.Cooldown(Skill.E), Is.Positive);
            yield return Keys(Key.R);
            Assert.That(fighter.Cooldown(Skill.R), Is.Zero);
            yield return Keys(Key.W);
            Assert.That(fighter.Cooldown(Skill.W), Is.Positive);
            Assert.That(fighter.Cooldown(Skill.R), Is.Zero);
            yield return Tap(Key.Escape);
            yield return SelectMode(0);
            yield return Click(PanelPixel(676, 36), MouseButton.Left);
            foreach (Skill skill in System.Enum.GetValues(typeof(Skill)))
                Assert.That(ControlSettings.Load()[skill], Is.EqualTo(CastMode.Normal));
            yield return Tap(Key.F5);
            Assert.That(fighter.Cooldown(Skill.W), Is.Zero);
        }

        [UnityTest] public IEnumerator NormalConfirmsOnLeftClick() => CastTiming(CastMode.Normal);
        [UnityTest] public IEnumerator QuickCommitsOnKeyDown() => CastTiming(CastMode.QuickCast);
        [UnityTest] public IEnumerator OnReleaseCommitsOnlyOnKeyUp() => CastTiming(CastMode.QuickCastOnRelease);

        private IEnumerator CastTiming(CastMode mode)
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode((int)mode);
            yield return Tap(Key.Escape);
            var target = fighter.Targets[0];
            var start = Pixel(target.Home);
            var end = Pixel(fighter.Targets[1].Home);
            Pointer(start);
            yield return Keys(Key.W);
            Assert.That(fighter.Cooldown(Skill.W), Is.Positive);
            yield return Keys();
            for (int i = 0; i < Slots.Length; i++)
            {
                var slot = Slots[i];
                Pointer(start);
                yield return Keys(Directional[i]);
                Assert.That(fighter.Cooldown(slot) > 0, Is.EqualTo(mode == CastMode.QuickCast));
                Pointer(end);
                if (mode == CastMode.Normal)
                {
                    yield return Keys();
                    Assert.That(fighter.Cooldown(slot), Is.Zero);
                    yield return Click(end, MouseButton.Left);
                }
                else
                {
                    if (mode == CastMode.QuickCastOnRelease)
                    {
                        yield return Click(end, MouseButton.Left);
                        Assert.That(fighter.Cooldown(slot), Is.Zero);
                    }
                    yield return Keys();
                }
                Assert.That(fighter.Cooldown(slot), Is.Positive);
                if (slot == Skill.Q)
                {
                    var victim = mode == CastMode.QuickCast ? target : fighter.Targets[1];
                    Assert.That(victim.Health, Is.EqualTo(DummyHealth - TeepDamage));
                }
            }
        }

        [UnityTest]
        public IEnumerator EveryDirectionalHoldCanBeCancelledEvenWithASimultaneousRelease()
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode(2);
            yield return Tap(Key.Escape);
            yield return Tap(Key.F4);
            var p = Pixel(fighter.Targets[0].Home);
            var start = fighter.Position;
            foreach (var key in Directional)
            {
                Pointer(p);
                yield return Keys(key);
                Pointer(p, MouseButton.Right);
                yield return Frames(8);
                yield return Keys();
                Pointer(p);
                yield return Keys(key);
                yield return Keys(key, Key.Escape);
                yield return Keys(key);
                yield return Keys();
                yield return Keys(key);
                yield return Keys(key, Key.S);
                yield return Keys();

                // Up and right click both land before the next Update.
                yield return Keys(key);
                InputSystem.QueueStateEvent(keyboard, new KeyboardState());
                Pointer(p, MouseButton.Right);
                yield return null;
                Pointer(p);
                yield return null;
                foreach (var slot in Slots) Assert.That(fighter.Cooldown(slot), Is.Zero);
                Assert.That(fighter.Position, Is.EqualTo(start));
                Assert.That(fighter.AttackTarget, Is.Null);
                Assert.That(fighter.Lombra, Is.EqualTo(Hot));
            }
            yield return Tap(Key.Q, fighter.Targets[0].Home);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Positive);
        }

        [UnityTest]
        public IEnumerator ChangingAimReplacesThePreviousSlotAndInvalidReleaseNeverLeaks()
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode(0);
            yield return SelectMode(2, 3);
            yield return Tap(Key.Escape);
            var p = Pixel(fighter.Targets[0].Home);
            Pointer(p);
            yield return Tap(Key.Q);
            yield return Tap(Key.E);
            yield return Click(p, MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            Assert.That(fighter.Cooldown(Skill.E), Is.Positive);
            yield return Keys(Key.R);
            yield return Keys(Key.R, Key.Q);
            yield return Keys();
            Assert.That(fighter.Cooldown(Skill.R), Is.Zero);
            yield return Click(p, MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Positive);
            yield return Keys(Key.R);
            Pointer(new Vector2(Screen.width * .5f, Screen.height * .065f));
            yield return Keys();
            Pointer(p);
            yield return Click(p, MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.R), Is.Zero);
            Assert.That(fighter.AttackTarget, Is.Null);
        }

        [UnityTest]
        public IEnumerator DeviceResetFocusLossAndStunDisarmHeldSkills()
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode(2);
            yield return Tap(Key.Escape);
            Pointer(Pixel(fighter.Targets[0].Home));
            yield return Keys(Key.Q);
            InputSystem.ResetDevice(keyboard);
            yield return null;
            yield return Keys();
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Keys(Key.R);
            view.GetComponent<ArenaInput>().SendMessage("OnApplicationFocus", false);
            yield return Keys();
            view.GetComponent<ArenaInput>().SendMessage("OnApplicationFocus", true);
            Assert.That(fighter.Cooldown(Skill.R), Is.Zero);
            yield return Keys(Key.E);
            fighter.TryStun(.1f);
            yield return Frames(12);
            yield return Keys();
            Assert.That(fighter.Cooldown(Skill.E), Is.Zero);
            yield return Tap(Key.E);
            Assert.That(fighter.Cooldown(Skill.E), Is.Positive);
        }

        [UnityTest]
        public IEnumerator BufferKeepsConfirmedPointAndIsDiscardedByStop()
        {
            yield return EnterTraining();
            var one = fighter.Targets[0];
            fighter.Cast(Skill.Q, one.Home);
            fighter.Step(TeepCooldown - .09f);
            yield return Tap(Key.Q, one.Home);
            Pointer(Pixel(fighter.Targets[1].Home));
            yield return Frames(6);
            Assert.That(one.Health, Is.EqualTo(DummyHealth - 2 * TeepDamage));
            fighter.Step(fighter.Cooldown(Skill.Q) - .09f);
            Assert.That(fighter.Cooldown(Skill.Q), Is.InRange(.04f, .12f));
            yield return Keys(Key.Q);
            yield return Keys(Key.S);
            yield return Keys();
            yield return Frames(7);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            Assert.That(fighter.Targets[1].Health, Is.EqualTo(DummyHealth));
        }

        private IEnumerator ClinchWith(CastMode mode)
        {
            yield return EnterTraining();
            yield return Tap(Key.Escape);
            yield return SelectMode((int)mode);
            yield return SelectMode(1, 3);
            yield return Tap(Key.Escape);
            yield return Tap(Key.R, fighter.Targets[0].Home);
            for (int i = 0; i < 36 && !fighter.Clinched; i++) yield return null;
            Assert.That(fighter.Clinched, Is.True);
        }

        [UnityTest]
        public IEnumerator ClinchQCanBeCancelledAndWIsAlwaysImmediate()
        {
            yield return ClinchWith(CastMode.QuickCastOnRelease);
            yield return Keys(Key.Q);
            yield return Click(Pixel(fighter.Targets[0].Home));
            yield return Keys();
            Assert.That(fighter.Clinched, Is.True);
            yield return Keys(Key.W);
            Assert.That(fighter.Clinched, Is.False);
            Assert.That(fighter.Shield, Is.EqualTo(ShieldValue));
            Assert.That(fighter.Cooldown(Skill.W), Is.Zero);
        }

        [UnityTest]
        public IEnumerator ClinchNormalEReplacesPendingThrowWithoutASecondConfirmation()
        {
            yield return ClinchWith(CastMode.Normal);
            yield return Tap(Key.Q);
            Assert.That(fighter.Clinched, Is.True);
            yield return Keys(Key.E);
            Assert.That(fighter.Clinched, Is.False);
            Assert.That(fighter.Targets[0].Health, Is.LessThan(DummyHealth - TigerDamage - FinishDamage));
            yield return Click(Pixel(fighter.Targets[0].Home), MouseButton.Left);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
        }

        [UnityTest] public IEnumerator ClinchQNormalFollowsTheSlot() => Throw(CastMode.Normal);
        [UnityTest] public IEnumerator ClinchQReleaseFollowsTheSlot() => Throw(CastMode.QuickCastOnRelease);
        [UnityTest] public IEnumerator ClinchQQuickFollowsTheSlot() => Throw(CastMode.QuickCast);

        private IEnumerator Throw(CastMode mode)
        {
            yield return ClinchWith(mode);
            var p = Pixel(new ArenaPoint(-45, 18));
            Pointer(p);
            yield return Keys(Key.Q);
            Assert.That(fighter.Clinched, Is.EqualTo(mode != CastMode.QuickCast));
            yield return Keys();
            if (mode == CastMode.Normal)
            {
                Assert.That(fighter.Clinched, Is.True);
                yield return Click(p, MouseButton.Left);
            }
            Assert.That(fighter.Clinched, Is.False);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Frames(14);
            Assert.That(fighter.Targets[0].StunRemaining, Is.Positive);
        }

        [UnityTest]
        public IEnumerator ExpiredClinchNeverTurnsReleaseIntoTeep()
        {
            yield return ClinchWith(CastMode.QuickCastOnRelease);
            yield return Keys(Key.Q);
            yield return Frames(94);
            Assert.That(fighter.Clinched, Is.False);
            yield return Keys();
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            Assert.That(fighter.Targets[0].Health, Is.EqualTo(DummyHealth - TigerDamage));
        }
    }
}
