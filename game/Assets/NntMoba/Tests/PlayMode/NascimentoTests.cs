using System.Collections;
using System.Linq;
using NntMoba.Client;
using NntMoba.Simulation;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.PlayMode.Tests
{
    public partial class TrainingArenaTests
    {
        private IEnumerator EnterNascimento()
        {
            yield return EnterTraining();
            Assert.That(fighter.Kind, Is.EqualTo(FighterKind.Tigre));
            yield return Tap(Key.F7);
            fighter = Object.FindFirstObjectByType<LocalMarker>().Fighter;
            Assert.That(fighter.IsNascimento && !fighter.IsWorgen, Is.True);
        }

        [UnityTest]
        public IEnumerator NascimentoSwitchesRigsAndRestoresTheOriginalChampion()
        {
            yield return EnterNascimento();
            var marker = Object.FindFirstObjectByType<LocalMarker>();
            var sockets = marker.GetComponentsInChildren<Transform>(true)
                .Where(t => t.name.StartsWith("Socket_")).Select(t => t.name);
            CollectionAssert.IsSubsetOf(new[] { "Socket_Weapon_R", "Socket_Muzzle", "Socket_Belt_Canister",
                "Socket_Claw_L", "Socket_Claw_R", "Socket_Chest" }, sockets);
            var human = marker.GetComponentsInChildren<Animator>().Single();
            Assert.That(human.name, Is.EqualTo("Humano"));
            Assert.That(human.applyRootMotion, Is.False);
            var initial = Joint(human, "Socket_Muzzle");
            yield return Frames(17);
            Assert.That(Vector3.Distance(initial, Joint(human, "Socket_Muzzle")), Is.GreaterThan(.001f));
            Pointer(Pixel(fighter.Targets[1].Position));
            yield return Keys(Key.Q);
            yield return Frames(25);
            Assert.That(Vector3.Distance(initial, Joint(human, "Socket_Muzzle")), Is.GreaterThan(.1f));
            yield return Keys(Key.S);
            yield return Keys();
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Tap(Key.E, fighter.Targets[1].Position);
            yield return Frames(24);
            var wolf = marker.GetComponentsInChildren<Animator>().Single();
            Assert.That(wolf.name, Is.EqualTo("Worgen"));
            Assert.That(Joint(wolf, "Socket_Chest").y, Is.Positive);
            Assert.That(wolf.GetComponentsInChildren<Collider>(), Is.Empty);
            float scale = Mathf.Clamp(Mathf.Min(Screen.height / 970f, Screen.width / 1480f), .5f, 1.55f);
            yield return Click(new Vector2(335 * scale, Screen.height - 29 * scale), MouseButton.Left);
            Assert.That(marker.Fighter.IsNascimento, Is.False);
            Assert.That(marker.GetComponentsInChildren<Animator>().Length, Is.EqualTo(1));
            yield return Tap(Key.F4);
            Assert.That(marker.Fighter.Lombra, Is.EqualTo(50));
            yield return Tap(Key.F7);
            Assert.That(marker.Fighter.IsWorgen, Is.False);
            Assert.That(marker.Fighter.Health, Is.EqualTo(N.Health));
            Assert.That(marker.GetComponentsInChildren<Animator>().Single(), Is.SameAs(human));
            Assert.That(Object.FindObjectsByType<AudioSource>(FindObjectsSortMode.None)
                .Count(a => a.gameObject.name == "Treino"), Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator NascimentoDetonatesAdvancesFlashesExecutesAndRollsBack()
        {
            yield return EnterNascimento();
            var target = fighter.Targets[1];
            yield return Tap(Key.W, target.Position);
            Assert.That(target.InBreach);
            Assert.That(target.Slow, Is.EqualTo(.30f));
            var prop = GameObject.Find("Brecha(Clone)");
            Assert.That(prop, Is.Not.Null);
            var size = prop.GetComponentInChildren<Renderer>().bounds;
            Assert.That(size.size.y, Is.InRange(1.6f, 1.8f));
            Assert.That(size.size.z, Is.LessThan(1f), "The canister must stand upright");
            Assert.That(size.min.y, Is.InRange(-.01f, .06f));
            yield return Keys(Key.Q);
            yield return Frames(61);
            Assert.That(fighter.Charge, Is.EqualTo(1));
            yield return Keys();
            yield return Frames(6);
            Assert.That(fighter.BreachLeft, Is.Zero);
            Assert.That(target.RootLeft, Is.Positive);
            Assert.That(target.Armor, Is.LessThan(target.BaseArmor));
            yield return Tap(Key.E, target.Position);
            yield return Frames(23);
            Assert.That(fighter.IsWorgen);
            Assert.That(fighter.FlashCharges, Is.EqualTo(1));
            Assert.That(fighter.Cooldown(Skill.W), Is.Zero);
            yield return Tap(Key.W);
            Assert.That(fighter.FlashCharges, Is.EqualTo(3));
            var start = fighter.Position;
            yield return Click(Pixel(target.Position, 1.5f));
            Assert.That(fighter.AttackTarget, Is.SameAs(target));
            Assert.That(fighter.FlashCharges, Is.EqualTo(2));
            Assert.That(fighter.Position.Z, Is.LessThan(target.Position.Z));
            yield return Tap(Key.S);
            yield return Frames(40);
            yield return Tap(Key.A);
            yield return Click(Pixel(target.Position, 1.5f), MouseButton.Left);
            Assert.That(fighter.FlashCharges, Is.EqualTo(1));
            Assert.That(fighter.Position.Z, Is.GreaterThan(target.Position.Z));
            yield return Tap(Key.S);
            yield return Tap(Key.Q, target.Position);
            yield return Frames(14);
            Assert.That(target.WoundsLeft, Is.Positive);
            Assert.That(target.ExposedLeft, Is.Zero);
            float before = target.Health;
            yield return Tap(Key.F4);
            Assert.That(target.Health - before, Is.EqualTo(N.TestHeal * (1 - N.HealingReduction)).Within(.05));
            yield return Tap(Key.E, start);
            Assert.That(fighter.IsWorgen, Is.True, "E has a shared cooldown");
            yield return Tap(Key.F5);
            yield return Tap(Key.E, new ArenaPoint(start.X-5, start.Z));
            yield return Frames(25);
            Assert.That(fighter.IsWorgen, Is.False);
            Assert.That(fighter.Speed, Is.GreaterThan(N.Speed));
        }

        [UnityTest]
        public IEnumerator NascimentoRespectsChargeAimingMovementAndCancellation()
        {
            yield return EnterNascimento();
            var first = fighter.Targets[0];
            var second = fighter.Targets[1];
            Pointer(Pixel(first.Home));
            yield return Keys(Key.Q);
            var start = fighter.Position;
            yield return Click(Pixel(new ArenaPoint(start.X+3, start.Z-2)));
            yield return Frames(19);
            Assert.That(fighter.Speed, Is.EqualTo(N.Speed * (1 - N.AimPenalty)).Within(.001));
            Assert.That(fighter.Position, Is.Not.EqualTo(start));
            Assert.That(fighter.Charge, Is.InRange(.25f, .6f));
            Pointer(Pixel(second.Home));
            yield return Keys();
            yield return Frames(15);
            Assert.That(second.ExposedLeft, Is.Positive);
            Assert.That(first.ExposedLeft, Is.Zero);
            yield return Tap(Key.F5);
            yield return Keys(Key.Q);
            yield return Keys(Key.Escape);
            yield return Keys();
            Assert.That(fighter.IsCharging, Is.False);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Keys(Key.Q);
            yield return Click(Pixel(second.Home), MouseButton.Left);
            Assert.That(fighter.IsCharging, Is.False);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Positive);
            yield return Keys();
        }

        [UnityTest]
        public IEnumerator NascimentoNormalChargeAndOnReleaseZoneRespectTheSelectedMode()
        {
            yield return EnterNascimento();
            yield return Tap(Key.Escape);
            yield return SelectMode(0);
            yield return SelectMode(2, (int)Skill.W);
            yield return Tap(Key.Escape);
            var first = fighter.Targets[0];
            var second = fighter.Targets[1];
            yield return Tap(Key.F8);
            Assert.That(first.Visible, Is.False);
            Pointer(Pixel(second.Home));
            yield return Keys(Key.W);
            Assert.That(fighter.BreachLeft, Is.Zero);
            Pointer(Pixel(first.Home));
            yield return Keys();
            Assert.That(first.InBreach && first.Visible, Is.True);
            Assert.That(second.InBreach, Is.False);
            yield return Keys(Key.Q);
            yield return Frames(30);
            yield return Keys();
            Assert.That(fighter.ChargeFrozen, Is.True);
            float fraction = fighter.Charge;
            yield return Frames(18);
            Assert.That(fighter.Charge, Is.EqualTo(fraction));
            yield return Click(Pixel(first.Home), MouseButton.Left);
            yield return Frames(13);
            Assert.That(first.RootLeft, Is.Positive);
            Assert.That(fighter.PiercePower, Is.EqualTo(fraction));
            yield return Tap(Key.E, second.Position);
            Assert.That(fighter.IsWorgen, Is.False);
            yield return Click(Pixel(second.Position), MouseButton.Left);
            yield return Frames(22);
            Assert.That(fighter.IsWorgen);
            yield return Keys(Key.W);
            Assert.That(fighter.FlashCharges, Is.Positive);
            yield return Keys();
        }

        [UnityTest]
        public IEnumerator NascimentoInstantAttackMoveAcquiresAtRangeAndCrossesWithFlash()
        {
            yield return EnterNascimento();
            yield return Tap(Key.Escape);
            yield return Click(PanelPixel(537, 480), MouseButton.Left);
            yield return Tap(Key.Escape);
            var target = fighter.Targets[1];
            var floor = new ArenaPoint(target.Home.X-2.7f, target.Home.Z);
            var spawn = fighter.Position;
            yield return Tap(Key.A, floor);
            Assert.That(fighter.AttackTarget, Is.SameAs(target));
            Assert.That(target.Health, Is.LessThan(target.MaxHealth));
            Assert.That(fighter.Position, Is.EqualTo(spawn));
            yield return Tap(Key.S);
            yield return Tap(Key.E, target.Home);
            yield return Frames(51);
            yield return Tap(Key.W);
            int charges = fighter.FlashCharges;
            yield return Tap(Key.A, floor);
            Assert.That(fighter.AttackTarget, Is.SameAs(target));
            Assert.That(fighter.Position.Z, Is.LessThan(target.Home.Z));
            Assert.That(fighter.FlashCharges, Is.EqualTo(charges-1));
        }

        [UnityTest]
        public IEnumerator NascimentoSwitchCancelsHeldActionsAndRestoresTheArena()
        {
            yield return EnterNascimento();
            var victim = fighter.Targets[1];
            yield return Tap(Key.W, victim.Home);
            yield return Tap(Key.F6);
            yield return Keys(Key.Q);
            yield return Frames(9);
            Assert.That(fighter.IsCharging);
            yield return Keys(Key.Q, Key.F7);
            yield return Keys();
            var marker = Object.FindFirstObjectByType<LocalMarker>();
            Assert.That(marker.Fighter.Kind, Is.EqualTo(FighterKind.Tigre));
            Assert.That(marker.Fighter.Shooter, Is.Null);
            Assert.That(marker.Fighter.Cooldown(Skill.Q), Is.Zero);
            Assert.That(GameObject.Find("Brecha(Clone)"), Is.Null);
            Assert.That(marker.GetComponentsInChildren<SkinnedMeshRenderer>().Select(r => r.name),
                Is.EquivalentTo(new[] { "Tigre_Body", "Cigarro" }));
            yield return Tap(Key.F7);
            fighter = marker.Fighter;
            Assert.That(fighter.BreachLeft, Is.Zero);
            Assert.That(fighter.IsCharging, Is.False);
            Assert.That(fighter.Targets.All(t => t.Health == t.MaxHealth && !t.InBreach), Is.True);
            Assert.That(marker.GetComponentsInChildren<SkinnedMeshRenderer>().Single(r =>
                r.name == "Humano_Canister").enabled, Is.True);
        }

        [UnityTest]
        public IEnumerator NascimentoRoarsOnlyOnHumanUltimateAndDragsBothDummies()
        {
            yield return EnterNascimento();
            var second = fighter.Targets[1];
            var third = fighter.Targets[2];
            var start = fighter.Position;
            yield return Tap(Key.R, second.Home);
            Assert.That(fighter.RoarLeft, Is.Positive);
            yield return Frames(20);
            Assert.That(fighter.Position, Is.EqualTo(start));
            yield return Frames(26);
            Assert.That(fighter.IsWorgen && second.Dragged && third.Dragged, Is.True);
            yield return Frames(13);
            Assert.That(second.Dragged || third.Dragged, Is.False);
            Assert.That(second.Health, Is.LessThan(second.MaxHealth));
            Assert.That(third.Health, Is.LessThan(third.MaxHealth));
            yield return Tap(Key.F5);
            yield return Tap(Key.R, start);
            Assert.That(fighter.GroundDash, Is.EqualTo(FighterMove.DragRush));
            Assert.That(fighter.RoarLeft, Is.Zero);
        }
    }
}
