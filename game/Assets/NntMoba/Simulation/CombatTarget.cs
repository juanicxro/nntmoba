using System;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Simulation
{
    public enum TargetKind { Dummy, Champion, LargeMonster, Monster, Minion }

    public sealed class CombatTarget
    {
        public TargetKind Kind { get; }
        public ArenaPoint Home { get; }
        public ArenaPoint Position { get; internal set; }
        public float MaxHealth { get; }
        public float Health { get; private set; }
        public float StunRemaining { get; private set; }
        public float MiniRemaining { get; private set; }
        public float MiniImmunity { get; private set; }
        public float Slow => Math.Max(LowSlow * lowTime, ElbowSlow * elbowTime) / SlowDuration;
        public float Recovery { get; private set; }
        public bool RecoveryLocked { get; set; }
        public bool Clinched { get; internal set; }
        public bool Targetable => !Clinched && Health > 0;
        public bool CanAct => Targetable && StunRemaining <= 0 && MiniRemaining <= 0 && PushLeft <= 0;
        public float MovementMultiplier => CanAct ? 1 - Slow : 0;
        public bool CanClinch => Kind == TargetKind.Dummy || Kind == TargetKind.Champion;
        public bool CanKnee => CanClinch || Kind == TargetKind.LargeMonster;
        public float Efficiency => Kind == TargetKind.Minion ? MinionEfficiency : 1;

        private float lowTime, elbowTime;
        internal ArenaPoint PushAxis;
        internal float PushLeft, PushSpeed, ImpactStun;

        public CombatTarget(ArenaPoint home, TargetKind kind = TargetKind.Dummy, float health = DummyHealth)
        {
            if (!Arena.IsWalkable(home.X, home.Z) || !(health > 0) || float.IsInfinity(health))
                throw new ArgumentOutOfRangeException();
            Position = Home = home;
            Kind = kind;
            Health = MaxHealth = health;
        }

        public float TakeDamage(float damage)
        {
            if (!Targetable || !(damage > 0))
                return 0;
            float applied = Math.Min(Health, damage);
            Health -= applied;
            Recovery = DummyReset;
            return applied;
        }

        public bool TryStun(float duration)
        {
            if (!Targetable || !(duration > 0))
                return false;
            StunRemaining = Math.Max(StunRemaining, duration);
            Recovery = DummyReset;
            return true;
        }

        internal void Knee()
        {
            if (!Targetable || MiniImmunity > 0) return;
            MiniRemaining = MiniStun;
            MiniImmunity = MiniLock;
        }

        internal void ApplySlow(bool elbow)
        {
            if (!Targetable) return;
            if (elbow) elbowTime = SlowDuration;
            else lowTime = SlowDuration;
        }

        internal void Push(ArenaPoint axis, float distance, float speed, float stun)
        {
            PushAxis = axis;
            PushLeft = distance;
            PushSpeed = speed;
            ImpactStun = stun;
            Recovery = DummyReset;
        }

        internal void Step(float seconds)
        {
            StunRemaining = Tick(StunRemaining, seconds);
            MiniRemaining = Tick(MiniRemaining, seconds);
            MiniImmunity = Tick(MiniImmunity, seconds);
            lowTime = Tick(lowTime, seconds);
            elbowTime = Tick(elbowTime, seconds);
            if (Kind != TargetKind.Dummy || Clinched || RecoveryLocked || Recovery <= 0)
                return;
            Recovery = Tick(Recovery, seconds);
            if (Recovery <= 0)
            {
                Health = MaxHealth;
                Position = Home;
                PushLeft = StunRemaining = MiniRemaining = MiniImmunity = lowTime = elbowTime = 0;
            }
        }

        // Absorb float residue at exact timer boundaries, e.g. 150 steps of 10 ms.
        internal static float Tick(float time, float seconds) => time - seconds <= .0005f ? 0 : time - seconds;
    }
}
