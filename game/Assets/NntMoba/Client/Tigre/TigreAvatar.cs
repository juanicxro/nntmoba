using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Client
{
    [RequireComponent(typeof(Animator))]
    internal sealed class TigreAvatar : MonoBehaviour
    {
        [SerializeField] private AnimationClip idle, run, guardMove, rush, jabCross, lowKick, knee, teep, elbow;
        [SerializeField] private AnimationClip clinch, projection, finish, drag, flyingKnee, clinchKnees;
        [SerializeField] private AvatarMask upperBody;

        private const float ModelHeight = 1.9f;
        // Match the heel-to-toe travel baked in MotionRig.stride at 60 Hz.
        private const float RunClipSpeed = 4.8f * Arena.Scale;
        private const float BlendTime = .15f;
        private const float GuardHold = 1.5f, GuardRelease = .5f, GuardRaise = .2f;
        private const float FirstStep = .2f, OpenGuard = .3f;
        private static readonly Vector3 Feet = Vector3.down * (.35f / Arena.Scale);
        private static readonly int Heated = Shader.PropertyToID("_Heated");
        private static readonly int Clinch = Shader.PropertyToID("_Clinch");
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        private static readonly int Silhouette = Shader.PropertyToID("_ShowSilhouette");
        private MaterialPropertyBlock properties;

        private LocalMarker marker;
        private MeshRenderer ring;
        private SkinnedMeshRenderer[] skins;
        private SupportLeg leftLeg, rightLeg;
        private Transform handL, handR, kneeR, footR, spine;
        private Quaternion guardHips;
        internal Transform Contact { get; private set; }
        // The training reactions use the very same contact frames as the clips.
        internal float ContactDelay { get; private set; }
        internal float ContactWeight { get; private set; }
        private PlayableGraph graph;
        private AnimationMixerPlayable motion, gaits;
        private AnimationLayerMixerPlayable layers, walking;
        private AnimationClipPlayable breathing, stride, advance, sprint, guard, strike, inhale, hold, follow;
        private FighterMove move;
        private AnimationClip current;
        private float idleTime, runTime, runWeight, guardWeight, strikeTime, dragTime, grip;
        private float flightTime, flightDuration, movingGuardLeft, advanceWeight, rushWeight;
        private Quaternion throwStart;
        private bool replicaRunning, secondKnee;
        private const float LandingTime = .16f;
        private const float Descent = .139f;
        private const int PunchSplit = 10;
        private const float FollowSpeed = 1.8f;
        private float followFrame;
        private FighterState fighter;

        private void Awake()
        {
            properties = new MaterialPropertyBlock();
            marker = GetComponentInParent<LocalMarker>();
            if (marker != null) ring = marker.GetComponent<MeshRenderer>();
            skins = GetComponentsInChildren<SkinnedMeshRenderer>();
            foreach (var joint in GetComponentsInChildren<Transform>())
                switch (joint.name)
                {
                    case "Spine": spine = joint; break;
                    case "Toe.L": leftLeg = new SupportLeg(joint, 1); break;
                    case "Toe.R": rightLeg = new SupportLeg(joint, -1); break;
                    case "Socket_HandL": handL = joint; break;
                    case "Socket_HandR": handR = joint; break;
                    case "Socket_KneeR": kneeR = joint; break;
                    case "Socket_FootR": footR = joint; break;
                }
            transform.localScale = Vector3.one * (ArenaGreybox.PlayerHeight / (Arena.Scale * ModelHeight));
            var animator = GetComponent<Animator>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            // Evaluate exactly once after orders and simulation. No root motion or
            // animator transition may displace the marker used by the server.
            graph = PlayableGraph.Create("Tigre na Brasa");
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            motion = AnimationMixerPlayable.Create(graph, 4);
            breathing = Clip(idle);
            // The three gaits have the same length, foot order and contact
            // speed. Only the rush unloads the back foot before landing.
            gaits = AnimationMixerPlayable.Create(graph, 3);
            stride = Clip(run);
            advance = Clip(guardMove);
            sprint = Clip(rush);
            gaits.ConnectInput(0, stride, 0, 1);
            gaits.ConnectInput(1, advance, 0, 0);
            gaits.ConnectInput(2, sprint, 0, 0);
            hold = Clip(clinch);
            motion.ConnectInput(0, breathing, 0, 1);
            // Bring the guard up in the last step of a pursuit. Keep the
            // feet on the walking clip until the attack actually begins.
            walking = AnimationLayerMixerPlayable.Create(graph, 2);
            guard = Clip(idle);
            walking.ConnectInput(0, gaits, 0, 1);
            walking.ConnectInput(1, guard, 0, 0);
            walking.SetLayerMaskFromAvatarMask(1, upperBody);
            motion.ConnectInput(1, walking, 0, 0);
            motion.ConnectInput(3, hold, 0, 0);

            // W can be used while running. Only the spine and arms take the gesture.
            layers = AnimationLayerMixerPlayable.Create(graph, 3);
            inhale = Clip(drag);
            layers.ConnectInput(0, motion, 0, 1);
            layers.ConnectInput(1, inhale, 0, 0);
            layers.SetLayerMaskFromAvatarMask(1, upperBody);
            follow = Clip(jabCross);
            layers.ConnectInput(2, follow, 0, 0);
            layers.SetLayerMaskFromAvatarMask(2, upperBody);
            AnimationPlayableOutput.Create(graph, "Tigre", animator).SetSourcePlayable(layers);
            graph.Play();
        }

        private AnimationClipPlayable Clip(AnimationClip clip)
        {
            var playable = AnimationClipPlayable.Create(graph, clip);
            playable.SetApplyFootIK(false);
            return playable;
        }

        private void OnEnable()
        {
            replicaRunning = false;
            idleTime = runTime = runWeight = guardWeight = movingGuardLeft = grip = followFrame = 0;
            advanceWeight = rushWeight = 0;
            dragTime = drag.length;
            flightTime = flightDuration = 0;
            strikeTime = current != null ? current.length + 1 : 0;
            Contact = null;
            transform.SetLocalPositionAndRotation(Feet, Quaternion.LookRotation(Vector3.back));
            Sample(0);
            guardHips = spine.parent.localRotation;
            Appearance();
        }

        private void OnDestroy()
        {
            if (graph.IsValid()) graph.Destroy();
        }

        internal void Bind(FighterState state) => fighter = state;

        internal void Replica(Vector3 delta, bool atDestination)
        {
            replicaRunning = !atDestination;
            delta.y = 0;
            if (delta.sqrMagnitude > .000001f)
                transform.rotation = Quaternion.LookRotation(delta);
        }

        internal void Appearance()
        {
            if (ring == null) return;
            ring.GetPropertyBlock(properties);
            properties.SetFloat(Silhouette, marker.Tracked ? 1 : 0);
            if (!properties.HasColor(BaseColor))
                properties.SetColor(BaseColor, ring.sharedMaterial.GetColor(BaseColor));
            properties.SetFloat(Heated, fighter != null && fighter.Heated ? 1 : 0);
            properties.SetFloat(Clinch, fighter != null && fighter.Clinched ? 1 : 0);
            foreach (var skin in skins) skin.SetPropertyBlock(properties);
        }

        // The Q starts with a folded knee. At frames 15 through 20 the sole
        // travels from .82 m to 1.20 m in model space. A close target meets
        // it earlier, then travels with the last part of the hip extension.
        internal float TeepContact(float surfaceDistance, out float pressTime, out float travel)
        {
            float scale = ArenaGreybox.PlayerHeight / ModelHeight;
            float reach = surfaceDistance / scale;
            float contact = 15 + 3 * Mathf.InverseLerp(.82f, 1.068f, reach)
                + 2 * Mathf.InverseLerp(1.068f, 1.20f, reach);
            pressTime = (23 - contact) / teep.frameRate;
            travel = (1.254f - Mathf.Clamp(reach, .82f, 1.254f)) * scale;
            return contact / teep.frameRate;
        }

        internal void Perform(FighterMove action, bool enhanced)
        {
            ContactDelay = action switch
            {
                FighterMove.Jab => JabGap * 5.5f / PunchSplit,
                FighterMove.Straight => (17.65f - PunchSplit) / jabCross.frameRate,
                FighterMove.Knee => 12 / knee.frameRate,
                FighterMove.LowKick => 12 / lowKick.frameRate,
                FighterMove.Teep => 18 / teep.frameRate,
                FighterMove.Elbow => 11 / elbow.frameRate,
                FighterMove.Throw => 8 / projection.frameRate,
                FighterMove.Pressure => enhanced ? PressureGap / 2 : 5 / clinchKnees.frameRate,
                FighterMove.Finish => 12 / finish.frameRate,
                _ => 0
            };
            // Holding the opponent is a sustained pose. Fade in from the flying
            // knee and release smoothly even if no finisher was selected.
            if (action is FighterMove.Clinch or FighterMove.Release) return;
            if (action == FighterMove.Drag)
            {
                dragTime = 0;
                return;
            }
            // A Q between the two punches cancels the order, but the
            // simulation can still commit the second punch. Finish it on
            // the upper body while the knee is coming up.
            if (action == FighterMove.Straight && current == teep && strikeTime <= JabGap + .001f)
            {
                followFrame = PunchSplit;
                ContactDelay /= FollowSpeed;
                return;
            }
            followFrame = 0;
            // The second pressure hit continues the same double-knee take.
            // A missed/cancelled follow-up never gets its second extension.
            if (action == FighterMove.Pressure && !enhanced && move == action)
            {
                secondKnee = true;
                return;
            }
            if (action == FighterMove.Throw) throwStart = transform.rotation;
            if (action == FighterMove.Dash)
            {
                flightTime = 0;
                flightDuration = fighter.RemainingDashTime;
            }
            if (action is FighterMove.Pressure or FighterMove.Throw or FighterMove.Finish)
                grip = 0; // These takes start in the held clinch pose.
            secondKnee = false;
            var clip = action switch
            {
                FighterMove.Jab or FighterMove.Straight => jabCross,
                FighterMove.Knee => knee,
                FighterMove.Pressure => clinchKnees,
                FighterMove.Dash => flyingKnee,
                FighterMove.LowKick => lowKick,
                FighterMove.Teep => teep,
                FighterMove.Elbow => elbow,
                FighterMove.Throw => projection,
                FighterMove.Finish => finish,
                _ => null
            };
            if (clip != current)
            {
                if (strike.IsValid())
                {
                    motion.DisconnectInput(2);
                    strike.Destroy();
                }
                if (clip != null)
                {
                    strike = Clip(clip);
                    motion.ConnectInput(2, strike, 0, 0);
                }
                current = clip;
            }
            move = action;
            Contact = move switch
            {
                FighterMove.Jab => handL,
                FighterMove.Straight => handR,
                FighterMove.LowKick => footR,
                FighterMove.Knee => kneeR,
                _ => null
            };
            strikeTime = 0;
        }

        // The training view samples before drawing impacts. Replicas have no
        // training loop and keep stepping between movement snapshots.
        private void LateUpdate()
        {
            if (fighter == null) Sample(Time.deltaTime);
        }

        internal void Sample(float dt)
        {
            bool running = replicaRunning;
            float rise = 0;
            if (fighter != null)
            {
                running = !fighter.Body.AtDestination && !fighter.Locked;
                Quaternion facing = Quaternion.LookRotation(ArenaProjection.ToWorld(fighter.Facing, 0));
                transform.rotation = move == FighterMove.Throw && strikeTime < .18f
                    ? Quaternion.Slerp(throwStart, facing, Mathf.SmoothStep(0, 1, (strikeTime + dt) / .18f))
                    : facing;
                // A short approach must not pop back to the ground when the
                // simulation finds the opponent before the end of DashRange.
                if (flightDuration > 0 && flightTime < flightDuration + Descent)
                {
                    flightTime += dt;
                    float apex = 1.5f * Mathf.Clamp01(flightDuration / .26f);
                    float t = Mathf.InverseLerp(.035f, flightDuration + Descent, flightTime);
                    rise = 4 * t * (1 - t) * apex;
                }
            }
            transform.localPosition = Feet + Vector3.up * rise;
            idleTime = (idleTime + dt) % idle.length;
            float walk = SampleStride(dt, running);
            bool holding = fighter != null && fighter.Clinched;
            // Only the opening 11 frames reach for the opponent. Keep
            // playing the load shifts and neck pulls until the grip ends.
            float entry = 11 / clinch.frameRate;
            grip = Mathf.MoveTowards(grip, holding ? 1 : 0, dt / (holding ? entry : .165f));
            float held = holding ? ClinchDuration - fighter.ClinchLeft : 0;
            hold.SetTime(Mathf.Max(grip * entry, held));
            // Land with bent knees before taking the full clinch. On release
            // play the hold backwards before blending with the planted guard.
            float holdWeight = Mathf.SmoothStep(0, 1, holding
                ? Mathf.InverseLerp(.28f, .72f, grip) : grip / .24f);
            float weight = StrikeWeight(dt) * (1 - holdWeight);
            float travel = 1 - holdWeight - weight;
            motion.SetInputWeight(0, (1 - walk) * travel);
            motion.SetInputWeight(1, walk * travel);
            motion.SetInputWeight(2, weight);
            motion.SetInputWeight(3, holdWeight);
            dragTime = Mathf.Min(drag.length, dragTime + dt);
            inhale.SetTime(dragTime);
            layers.SetInputWeight(1, Mathf.Clamp01(Mathf.Min(dragTime, drag.length - dragTime) / .08f) * travel);
            float punch = 0;
            if (followFrame > 0)
            {
                followFrame += dt * jabCross.frameRate * FollowSpeed;
                follow.SetTime(Mathf.Min(followFrame / jabCross.frameRate, jabCross.length));
                punch = Mathf.SmoothStep(0, 1, Window(followFrame, 18.5f, 8.5f));
                if (punch <= 0) followFrame = 0;
            }
            layers.SetInputWeight(2, punch);
            graph.Evaluate(0);
            // The guard is authored over a bladed stance. Keep a little of the
            // walking hip turn under it, without steering the gaze on every step.
            if (walk > 0 && guardWeight > 0 && travel > 0)
            {
                float guarded = walk * travel * walking.GetInputWeight(1) *
                    (1 - layers.GetInputWeight(1)) * (1 - punch);
                var offset = Quaternion.Inverse(spine.parent.localRotation) * guardHips;
                spine.localRotation = Quaternion.Slerp(Quaternion.identity, offset, .8f * guarded) * spine.localRotation;
            }
            if (walk > 0 && (walk < 1 || rushWeight > 0) && travel > 0 && rise == 0)
            {
                leftLeg.ClearFloor(transform.position.y);
                rightLeg.ClearFloor(transform.position.y);
            }
        }

        // A fresh exchange can interrupt a long walk, even if combat never ended.
        internal void RenewGuard() => movingGuardLeft = GuardHold + GuardRelease;

        private float SampleStride(float dt, bool running)
        {
            float pace = (fighter?.Speed ?? MoveSpeed) / RunClipSpeed;
            // Stop advancing the clip when the marker stops. Let the guard
            // settle from the last sampled pose instead of walking in place.
            if (running) runTime = (runTime + dt * pace) % run.length;
            // Time one continuous move, including turns and repeated ground orders.
            // A short reposition in a duel starts with both hands already up.
            if (!running || runWeight == 0)
                movingGuardLeft = fighter?.InCombat == true ? GuardHold + GuardRelease : 0;
            if (running) movingGuardLeft = Mathf.Max(0, movingGuardLeft - dt);
            bool approaching = false;
            if (fighter?.AttackTarget is CombatTarget target)
            {
                float gap = Vector3.Distance(ArenaProjection.ToWorld(target.Position, 0),
                    ArenaProjection.ToWorld(fighter.Position, 0)) - BasicRange;
                approaching = gap <= fighter.Speed * GuardRaise;
                // Start a fresh pursuit on the foot that will bring the left
                // shoe forward at attack range. Never rephase a moving actor.
                if (running && runWeight == 0)
                {
                    const int leftPlant = 6;
                    runTime = Mathf.Repeat(leftPlant / run.frameRate - gap / RunClipSpeed, run.length);
                }
            }
            // Start in the closed stance. Free the rear hand on the first
            // step, then let the lead hand fall on a sustained walk.
            float elapsed = GuardHold + GuardRelease - movingGuardLeft;
            float ready = Mathf.Clamp01(movingGuardLeft / GuardRelease);
            float closed = 1 - Mathf.Clamp01((elapsed - FirstStep) / OpenGuard);
            float boost = Mathf.InverseLerp(1.02f, 1.18f, pace);
            float desired = approaching ? 1 : closed * (1 - boost);
            guardWeight = runWeight == 0 ? desired : Mathf.MoveTowards(guardWeight, desired, dt / GuardRaise);
            advanceWeight = runWeight == 0 ? ready : Mathf.MoveTowards(advanceWeight, ready, dt / GuardRaise);
            rushWeight = Mathf.MoveTowards(rushWeight, boost, dt / BlendTime);
            float rushMix = Mathf.SmoothStep(0, 1, rushWeight);
            float combatMix = (1 - rushMix) * Mathf.SmoothStep(0, 1, advanceWeight);
            gaits.SetInputWeight(0, 1 - rushMix - combatMix);
            gaits.SetInputWeight(1, combatMix);
            gaits.SetInputWeight(2, rushMix);
            runWeight = Mathf.MoveTowards(runWeight, running ? 1 : 0, dt / BlendTime);
            if (runWeight == 0) runTime = 0;
            guard.SetTime(idleTime);
            walking.SetInputWeight(1, Mathf.SmoothStep(0, 1, guardWeight));
            breathing.SetTime(idleTime);
            stride.SetTime(runTime);
            advance.SetTime(runTime);
            sprint.SetTime(runTime);
            return Mathf.SmoothStep(0, 1, runWeight);
        }

        private float StrikeWeight(float dt)
        {
            if (current == null) return 0;
            strikeTime += dt;
            float fps = current.frameRate;
            float frame = strikeTime * fps;
            float end = current.length * fps;
            float enter = Mathf.Clamp01(strikeTime / .048f);
            const float leave = 4;
            ContactWeight = 0;
            switch (move)
            {
                case FighterMove.Jab:
                    frame = strikeTime / JabGap * PunchSplit;
                    strike.SetTime(Mathf.Min(frame, PunchSplit) / fps);
                    ContactWeight = Window(frame, 6, 3);
                    // Stay in the passing pose until the simulation commits the
                    // straight. S can still cancel it during the jab.
                    return enter * Mathf.Clamp01(1 - (strikeTime - JabGap) / .09f);
                case FighterMove.Straight:
                    frame += PunchSplit;
                    enter = 1;
                    ContactWeight = Window(frame, 18.5f, 4);
                    break;
                case FighterMove.LowKick:
                    ContactWeight = Window(frame, 13, 3.5f);
                    break;
                case FighterMove.Knee:
                    ContactWeight = Window(frame, 13, 4);
                    break;
                case FighterMove.Throw:
                case FighterMove.Finish:
                    enter = 1;
                    break;
                case FighterMove.Pressure:
                    enter = 1;
                    if (!secondKnee)
                    {
                        frame = strikeTime * 10 / PressureGap;
                        strike.SetTime(Mathf.Min(frame, 10) / fps);
                        return Mathf.Clamp01(1 - (strikeTime - PressureGap) / .11f);
                    }
                    frame = 10 + (strikeTime - PressureGap) * fps;
                    break;
                case FighterMove.Dash:
                    float jump = Mathf.Max(.12f, flightDuration);
                    frame = strikeTime < jump ? 14 * strikeTime / jump :
                        14 + (end - 14) * (strikeTime - jump) / LandingTime;
                    break;
            }
            strike.SetTime(Mathf.Min(frame, end) / fps);
            return enter * Mathf.Clamp01((end - frame) / leave);
        }

        private static float Window(float frame, float center, float width) =>
            Mathf.Clamp01(1 - Mathf.Abs(frame - center) / width);

        // Rotating from a long stride to the wide fighting stance can put a
        // shoe under the floor, even though both source poses are grounded.
        // Only correct the intermediate frames. Keep the marker and hips fixed.
        private readonly struct SupportLeg
        {
            private readonly Transform toe, ankle, shin, thigh, knee;
            private readonly float side;

            public SupportLeg(Transform toe, float side)
            {
                this.toe = toe;
                ankle = toe.parent;
                shin = ankle.parent;
                thigh = shin.parent;
                knee = thigh.Find(side > 0 ? "Knee.L" : "Knee.R");
                this.side = side;
            }

            // Contacts sampled on the low edge of the FBX sole. Mirror X
            // for the right shoe. Only the two front corners have toe weights.
            private float SoleHeight()
            {
                float mirror = side;
                var foot = ankle.localToWorldMatrix;
                var tip = toe.localToWorldMatrix;
                float Heel(float x, float y, float z) => foot.MultiplyPoint3x4(new Vector3(x * mirror, y, z)).y;
                float Ball(float x, float y) => tip.MultiplyPoint3x4(new Vector3(x * mirror, y, -.04856f)).y;
                float outer = Mathf.Lerp(Heel(-.11533f, .32408f, .02517f), Ball(.11814f, .03457f), .4676f);
                float inner = Mathf.Lerp(Heel(.11352f, .32353f, -.01939f), Ball(-.11501f, .03443f), .80065f);
                float low = Mathf.Min(outer, inner);
                low = Mathf.Min(low, Heel(.05243f, .10429f, .27952f));
                low = Mathf.Min(low, Heel(-.00992f, .11070f, .28348f));
                low = Mathf.Min(low, Heel(.11174f, .11041f, .25979f));
                low = Mathf.Min(low, Heel(-.04244f, .12993f, .26478f));
                low = Mathf.Min(low, Heel(.13496f, .12951f, .23024f));
                low = Mathf.Min(low, Heel(-.06885f, .16420f, .22523f));
                low = Mathf.Min(low, Heel(.14476f, .16369f, .18364f));
                low = Mathf.Min(low, Heel(-.09728f, .24424f, .12628f));
                return Mathf.Min(low, Heel(.13435f, .24368f, .08118f));
            }

            public void ClearFloor(float ground)
            {
                float lift = ground - SoleHeight();
                if (lift < .0001f) return;

                // Bend in the current knee plane. The ankle keeps its roll
                // and the corrective bone shares the change at the knee.
                Vector3 upper = shin.position - thigh.position;
                Vector3 lower = ankle.position - shin.position;
                Vector3 reach = upper + lower + Vector3.up * lift;
                Vector3 axis = reach.normalized;
                float along = (upper.sqrMagnitude - lower.sqrMagnitude + reach.sqrMagnitude) / (2 * reach.magnitude);
                float bend = Mathf.Sqrt(Mathf.Max(0, upper.sqrMagnitude - along * along));
                Vector3 joint = axis * along + Vector3.ProjectOnPlane(upper, axis).normalized * bend;
                Quaternion a = Quaternion.FromToRotation(upper, joint);
                Quaternion b = Quaternion.FromToRotation(lower, reach - joint);
                Quaternion boot = ankle.rotation;
                Quaternion calf = b * shin.rotation;
                Quaternion cap = Quaternion.Slerp(a, b, .5f) * knee.rotation;
                thigh.rotation = a * thigh.rotation;
                shin.rotation = calf;
                knee.rotation = cap;
                ankle.rotation = boot;
            }
        }
    }
}
