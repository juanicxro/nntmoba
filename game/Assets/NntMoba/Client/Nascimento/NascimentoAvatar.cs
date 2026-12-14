using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace NntMoba.Client
{
    // Two in-place skeletons under the same selection ring. Simulation owns the feet.
    internal sealed class NascimentoAvatar : MonoBehaviour
    {
        [SerializeField] internal Animator human, worgen;
        [SerializeField] internal AnimationClip[] humanClips, worgenClips;
        [SerializeField] internal AvatarMask upperBody;
        [SerializeField] internal GameObject cylinder;

        private const float ReferenceHeight = 1.9f;
        internal const float RangedContact = .135f;
        private static readonly int Silhouette = Shader.PropertyToID("_ShowSilhouette");
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        private MaterialPropertyBlock properties;
        private LocalMarker marker;
        private FighterState fighter;
        private Pose humanPose, wolfPose;
        private SkinnedMeshRenderer[] skins;
        private Renderer canister, wolfCanister;
        private float enterTime;
        internal Transform Muzzle { get; private set; }
        internal Transform LeftClaw { get; private set; }
        internal Transform RightClaw { get; private set; }
        internal Transform Chest { get; private set; }
        internal bool ShowingWolf => worgen.gameObject.activeSelf;

        private void Awake()
        {
            properties = new MaterialPropertyBlock();
            marker = GetComponentInParent<LocalMarker>();
            transform.localScale = Vector3.one * (ArenaGreybox.PlayerHeight / (Arena.Scale * ReferenceHeight));
            transform.localPosition = Vector3.down * (.35f / Arena.Scale);
            skins = GetComponentsInChildren<SkinnedMeshRenderer>(true);
            foreach (var skin in skins)
            {
                if (skin.name == "Humano_Canister") canister = skin;
                if (skin.name == "Worgen_Canister") wolfCanister = skin;
            }
            foreach (var node in GetComponentsInChildren<Transform>(true))
            {
                switch (node.name)
                {
                    case "Socket_Muzzle": Muzzle = node; break;
                    case "Socket_Claw_L": LeftClaw = node; break;
                    case "Socket_Claw_R": RightClaw = node; break;
                    case "Socket_Chest": Chest = node; break;
                }
            }
            humanPose = new Pose(human, humanClips, "Idle", "Run", upperBody);
            wolfPose = new Pose(worgen, worgenClips, "Idle_Combat", "Run_Predator", null);
        }

        internal void Bind(FighterState state)
        {
            fighter = state;
            enterTime = 0;
            humanPose.Reset();
            wolfPose.Reset();
            Appearance();
            Sample(0);
        }

        internal void Appearance()
        {
            if (skins == null || marker == null) return;
            properties.SetFloat(Silhouette, marker.Tracked ? 1 : 0);
            properties.SetColor(BaseColor, marker.GetComponent<MeshRenderer>().sharedMaterial.GetColor(BaseColor));
            foreach (var skin in skins) skin.SetPropertyBlock(properties);
        }

        internal float Perform(FighterMove move)
        {
            switch (move)
            {
                case FighterMove.RangedBasic:
                    humanPose.Play("AA_Shoot", .44f, upper: true);
                    return RangedContact;
                case FighterMove.Charge:
                    humanPose.Play("Q_Charge_Loop", NascimentoConfig.ChargeTime, upper: true, loop: true);
                    break;
                case FighterMove.Pierce:
                    humanPose.Play("Q_Fire", .36f, upper: true, start: .25f);
                    break;
                case FighterMove.Breach:
                    humanPose.Play("W_Throw", .43f, upper: true);
                    break;
                case FighterMove.Advance:
                    enterTime = Mathf.Min(.09f, fighter.RemainingDashTime * .34f);
                    humanPose.Play("E_GroundDash", enterTime * 2);
                    wolfPose.Clear();
                    break;
                case FighterMove.SlashLeft:
                    wolfPose.Play("AA_Slash_L", .42f);
                    return .18f;
                case FighterMove.SlashRight:
                    wolfPose.Play("AA_Slash_R", .42f);
                    return .18f;
                case FighterMove.Flash:
                    wolfPose.Play("AA_FlashZigZag", .30f, start: .19f);
                    return .065f;
                case FighterMove.Frenzy:
                    wolfPose.Play("W_Spin360", .41f);
                    break;
                case FighterMove.Jugular:
                    wolfPose.Play("Q_Jugular", .38f);
                    break;
                case FighterMove.Retreat:
                    wolfPose.Play("E_RollRevert", fighter.RemainingDashTime);
                    humanPose.Clear();
                    break;
                case FighterMove.Roar:
                    humanPose.Play("R_RoarTransform", NascimentoConfig.RoarTime);
                    break;
                case FighterMove.DragRush:
                    wolfPose.Play("R_DragLoop", .38f, loop: true);
                    break;
                case FighterMove.Slam:
                    wolfPose.Play("R_Slam", .45f, start: .31f);
                    break;
            }
            return 0;
        }

        internal void Sample(float dt)
        {
            enterTime = Mathf.Max(0, enterTime - dt);
            bool entering = fighter.GroundDash == FighterMove.Advance;
            bool wolf = fighter.GroundDash == FighterMove.Retreat ||
                (fighter.IsWorgen && (!entering || enterTime <= 0));
            if (wolf != ShowingWolf || human.gameObject.activeSelf == wolf)
            {
                human.gameObject.SetActive(!wolf);
                worgen.gameObject.SetActive(wolf);
            }
            transform.rotation = Quaternion.LookRotation(ArenaProjection.ToWorld(fighter.Facing, 0));
            canister.enabled = wolfCanister.enabled = fighter.BreachLeft <= 0;
            var pose = wolf ? wolfPose : humanPose;
            if (fighter.StunLeft > 0 || (pose.Looping && !(fighter.IsCharging ||
                fighter.GroundDash == FighterMove.DragRush))) pose.Clear();
            bool walking = !fighter.Body.AtDestination || (wolf && entering);
            pose.Sample(dt, walking, fighter.Speed / ((wolf ? 6.2f : 4.55f) * Arena.Scale));
        }

        private void OnDestroy()
        {
            humanPose?.Dispose();
            wolfPose?.Dispose();
        }

        // A manual graph like the Tigre rig. Aiming, firing and throwing share
        // a spine mask so the lower body continues its stride during movement.
        private sealed class Pose : IDisposable
        {
            private readonly PlayableGraph graph;
            private readonly AnimationMixerPlayable baseMotion;
            private readonly AnimationLayerMixerPlayable layers;
            private readonly Dictionary<string, AnimationClip> clips = new Dictionary<string, AnimationClip>();
            private readonly AnimationClipPlayable idle, run;
            private AnimationClipPlayable action;
            private float idleTime, runTime, weight, elapsed, span, startAt, length;
            private int port;
            public bool Looping { get; private set; }

            internal Pose(Animator actor, AnimationClip[] library, string standing, string running, AvatarMask mask)
            {
                foreach (var clip in library) clips.Add(clip.name, clip);
                actor.applyRootMotion = false;
                actor.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                graph = PlayableGraph.Create(actor.name);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                baseMotion = AnimationMixerPlayable.Create(graph, 2);
                idle = MakeClip(clips[standing]);
                run = MakeClip(clips[running]);
                baseMotion.ConnectInput(0, idle, 0, 1);
                baseMotion.ConnectInput(1, run, 0, 0);
                layers = AnimationLayerMixerPlayable.Create(graph, 3);
                layers.ConnectInput(0, baseMotion, 0, 1);
                if (mask != null) layers.SetLayerMaskFromAvatarMask(2, mask);
                AnimationPlayableOutput.Create(graph, actor.name, actor).SetSourcePlayable(layers);
                graph.Play();
            }

            private AnimationClipPlayable MakeClip(AnimationClip clip)
            {
                var playing = AnimationClipPlayable.Create(graph, clip);
                playing.SetApplyFootIK(false);
                return playing;
            }

            internal void Reset()
            {
                Clear();
                idleTime = runTime = weight = 0;
            }

            internal void Clear()
            {
                Looping = false;
                if (!action.IsValid()) return;
                layers.SetInputWeight(port, 0);
                layers.DisconnectInput(port);
                action.Destroy();
            }

            internal void Play(string name, float duration, bool upper = false, bool loop = false, float start = 0)
            {
                Clear();
                var clip = clips[name];
                length = clip.length;
                span = Mathf.Max(.01f, duration);
                startAt = start;
                elapsed = 0;
                Looping = loop;
                action = MakeClip(clip);
                port = upper ? 2 : 1;
                layers.ConnectInput(port, action, 0, 0);
            }

            internal void Sample(float dt, bool walking, float speed)
            {
                idleTime += dt;
                runTime += walking ? dt * speed : 0;
                weight = Mathf.MoveTowards(weight, walking ? 1 : 0, dt * 9);
                idle.SetTime(idleTime);
                run.SetTime(runTime);
                baseMotion.SetInputWeight(0, 1 - weight);
                baseMotion.SetInputWeight(1, weight);
                if (action.IsValid())
                {
                    elapsed += dt;
                    float t = elapsed / span;
                    if (!Looping && t >= 1) Clear();
                    else
                    {
                        action.SetTime(length * Mathf.Lerp(startAt, 1, Looping ? t % 1 : t));
                        float blendIn = startAt > 0 ? 1 : Mathf.Clamp01(elapsed / .065f);
                        float blendOut = Looping ? 1 : Mathf.Clamp01((span - elapsed) / .09f);
                        layers.SetInputWeight(port, Mathf.Min(blendIn, blendOut));
                    }
                }
                graph.Evaluate(0);
            }

            public void Dispose()
            {
                if (graph.IsValid()) graph.Destroy();
            }
        }
    }
}
