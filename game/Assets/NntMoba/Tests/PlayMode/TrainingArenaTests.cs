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
    public partial class TrainingArenaTests : SceneInputTests
    {
        private Mouse mouse;
        private Keyboard keyboard;
        private Camera view;
        private FighterState fighter;
        private float originalDelta;
        private string savedControls;

        private IEnumerator EnterTraining()
        {
            originalDelta = Time.captureDeltaTime;
            savedControls = PlayerPrefs.HasKey(ControlSettings.PreferenceKey)
                ? PlayerPrefs.GetString(ControlSettings.PreferenceKey) : null;
            PlayerPrefs.DeleteKey(ControlSettings.PreferenceKey);
            Time.captureDeltaTime = 1f / 60;
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            yield return null;
            view = Camera.main;
            mouse = InputSystem.AddDevice<Mouse>();
            keyboard = InputSystem.AddDevice<Keyboard>();
            fighter = Object.FindFirstObjectByType<LocalMarker>().Fighter;
            Assert.That(fighter, Is.Not.Null);
            Assert.That(fighter.Targets.Count, Is.EqualTo(3));
        }

        [TearDown]
        public void ReleaseDevices()
        {
            Time.captureDeltaTime = originalDelta;
            if (savedControls == null) PlayerPrefs.DeleteKey(ControlSettings.PreferenceKey);
            else PlayerPrefs.SetString(ControlSettings.PreferenceKey, savedControls);
            PlayerPrefs.Save();
            if (keyboard != null) InputSystem.RemoveDevice(keyboard);
            if (mouse != null) InputSystem.RemoveDevice(mouse);
        }

        private Vector2 Pixel(ArenaPoint point, float y = 0) =>
            view.WorldToScreenPoint(ArenaProjection.ToWorld(point, y));

        private IEnumerator Tap(Key key, ArenaPoint? aim = null)
        {
            if (aim.HasValue)
                InputSystem.QueueStateEvent(mouse, new MouseState { position = Pixel(aim.Value) });
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(key));
            yield return null;
            InputSystem.QueueStateEvent(keyboard, new KeyboardState());
            yield return null;
        }

        private IEnumerator Click(Vector2 pixel, MouseButton button = MouseButton.Right)
        {
            var m = new MouseState { position = pixel };
            InputSystem.QueueStateEvent(mouse, m.WithButton(button));
            yield return null;
            InputSystem.QueueStateEvent(mouse, new MouseState { position = pixel });
            yield return null;
        }

        [UnityTest]
        public IEnumerator GroundHudAndDummyClicksHaveDistinctActions()
        {
            yield return EnterTraining();
            var origin = fighter.Position;
            yield return Click(new Vector2(Screen.width * .5f, Screen.height * .065f));
            Assert.That(fighter.Body.AtDestination, Is.True);
            Assert.That(fighter.Position, Is.EqualTo(origin));
            var target = fighter.Targets[1];
            yield return Click(Pixel(target.Position, 1.6f * Arena.Scale));
            Assert.That(fighter.AttackTarget, Is.SameAs(target));
            for (int i = 0; i < 170 && target.Slow <= 0; i++) yield return null;
            Assert.That(target.Slow, Is.Positive);
            Assert.That(fighter.Lombra, Is.EqualTo(20));
            yield return Tap(Key.S);
            Assert.That(fighter.AttackTarget, Is.Null);
            yield return Tap(Key.W);
            for (int i = 0; i < 32; i++) yield return null;
            Assert.That(fighter.Heated, Is.True);
            yield return Click(Pixel(origin));
            Assert.That(fighter.Body.AtDestination, Is.False);
        }

        [UnityTest]
        public IEnumerator TeepMatchesTheRealMapObstacleFaceAndDebugKeysWork()
        {
            yield return EnterTraining();
            var one = fighter.Targets[0];
            yield return Tap(Key.F3);
            Assert.That(fighter.Health, Is.EqualTo(MaxHealth * (1-TestDamageRatio)).Within(.01));
            yield return Tap(Key.F4);
            Assert.That(fighter.Lombra, Is.EqualTo(50));
            yield return Tap(Key.Q, one.Home);
            Assert.That(fighter.Lombra, Is.EqualTo(25));
            Assert.That(fighter.Cooldown(Skill.Q), Is.Positive);
            for (int i = 0; i < 20 && one.StunRemaining <= 0; i++) yield return null;
            Assert.That(one.StunRemaining, Is.GreaterThan(1));
            var p = ArenaProjection.ToWorld(one.Position, 1);
            Physics.SyncTransforms();
            Assert.That(Physics.Raycast(p, Vector3.right, out var impact,
                Arena.MarkerRadius + .01f, ArenaFloor.ObstacleMask), Is.True);
            Assert.That(impact.collider.name, Is.EqualTo(nameof(BlockKind.Wall)));
            Assert.That(impact.distance, Is.EqualTo(Arena.MarkerRadius).Within(.003f));
            yield return Tap(Key.F5);
            Assert.That(fighter.Cooldown(Skill.Q), Is.Zero);
            yield return Tap(Key.F6);
            Assert.That(fighter.Shooter, Is.SameAs(fighter.Targets[1]));
            for (int i = 0; i < 32; i++) yield return null;
            Assert.That(fighter.Health, Is.LessThan(MaxHealth * (1-TestDamageRatio)));
            yield return Tap(Key.F6);
            Assert.That(fighter.Shooter, Is.Null);
        }

        [UnityTest]
        public IEnumerator LiveClinchRedirectsOneKeyAtATimeAndExitsGhostMaterials()
        {
            yield return EnterTraining();
            var one = fighter.Targets[0];
            var player = Object.FindFirstObjectByType<LocalMarker>().GetComponent<MeshRenderer>();
            var skin = player.GetComponentsInChildren<SkinnedMeshRenderer>()[0];
            var normal = player.sharedMaterial;
            yield return Tap(Key.F4);
            yield return Tap(Key.R, one.Home);
            for (int i = 0; i < 40 && !fighter.Clinched; i++) yield return null;
            Assert.That(fighter.ClinchTarget, Is.SameAs(one));
            Assert.That(fighter.Lombra, Is.EqualTo(25));
            Assert.That(player.sharedMaterial.shader.name, Is.EqualTo("NntMoba/TrainingFeedback"));
            Assert.That(Override(skin, "_Clinch"), Is.EqualTo(1));
            Assert.That(GameObject.Find("Dummy 1").GetComponent<MeshRenderer>().sharedMaterial,
                Is.SameAs(player.sharedMaterial));
            yield return Tap(Key.F3);
            Assert.That(fighter.Health, Is.EqualTo(MaxHealth));
            Assert.That(fighter.ClinchLeft, Is.InRange(1.32f, 1.5f));
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(Key.W, Key.E));
            yield return null;
            InputSystem.QueueStateEvent(keyboard, new KeyboardState());
            yield return null;
            Assert.That(fighter.Clinched, Is.False);
            Assert.That(player.sharedMaterial, Is.SameAs(normal));
            Assert.That(Override(skin, "_Clinch"), Is.Zero);
            Assert.That(Override(skin, "_Heated"), Is.EqualTo(1));
            Assert.That(fighter.Lombra, Is.EqualTo(80));
            Assert.That(fighter.Shield, Is.EqualTo(ShieldValue));
            Assert.That(fighter.Cooldown(Skill.E), Is.Zero);
            Assert.That(fighter.Cooldown(Skill.W), Is.Zero);
            yield return Tap(Key.E, one.Position);
            Assert.That(one.Slow, Is.GreaterThan(.9f));
            Assert.That(fighter.Cooldown(Skill.E), Is.Positive);
        }
    }
}
