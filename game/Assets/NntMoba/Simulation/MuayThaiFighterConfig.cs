namespace NntMoba.Simulation
{
    // Combat tuning. Distances are world units, durations are seconds, rates are
    // per second and percentages (except Lombra points) are fractions of one.
    public static class MuayThaiFighterConfig
    {
        public const float MaxHealth = 1200, MoveSpeed = MarkerState.MovementSpeed;
        public const float MaxLombra = 100, Hot = 50, EnhancedCost = 25, KneeCost = 15;
        public const float MinionEfficiency = .5f, OutOfCombat = 3.5f, DrainRate = 30;
        public const float HealPerPoint = 1.6f, MissingHealthHealPerPoint = .006f;

        public const float BasicRange = 4.2f * Arena.Scale, AttackInterval = .75f, ComboReset = 2.2f;
        public const float JabDamage = 32, StraightDamage = 44, JabGap = .16f, PairGain = 10;
        public const float LowDamage = 78, LowGain = 10, LowSlow = .1f, SlowDuration = 1;
        public const float KneeDamage = 122, MiniStun = .4f, MiniLock = 2.5f;

        public const float TeepCooldown = 4, TeepRange = 15 * Arena.Scale, TeepHalfWidth = 1.15f * Arena.Scale;
        public const float TeepDamage = 115, TeepGain = 12, TeepPush = 8 * Arena.Scale;
        public const float PushSpeed = 28 * Arena.Scale, WallStun = 1.2f, ClashStun = .9f;

        public const float DragCooldown = 8, SpeedBoost = .35f, SpeedDuration = 1.75f;
        public const float DragGain = 30, DragDuration = .5f, RegenDuration = 2.5f;
        public const float RegenPerPoint = 4.5f, DamageReduction = .28f;

        public const float ElbowCooldown = 5, ElbowRange = 7.5f * Arena.Scale, ElbowHalfWidth = 4.8f * Arena.Scale;
        public const float ElbowDamage = 140, HotElbowDamage = 215, ElbowGain = 12, ElbowSlow = .99f;
        public const float CritChance = .25f, CritMultiplier = 1.75f;

        public const float TigerCooldown = 16, DashRange = 17 * Arena.Scale, DashSpeed = 38 * Arena.Scale;
        public const float TigerDamage = 155, TigerMaxHealthRatio = .14f, ClinchDuration = 1.5f;
        public const float ThrowRange = 8 * Arena.Scale, ThrowSpeed = 32 * Arena.Scale, ThrowStun = .9f;
        public const float NeutralPush = 2.4f * Arena.Scale;
        public const float PressureDamage = 64, PressureGap = .16f, PressureGain = 55;
        public const float ShieldDuration = 2, ShieldValue = 200;
        public const float FinishDamage = 235, FinishMissingRatio = .45f;

        public const float DummyHealth = 1800, DummyReset = 5, TestDamageRatio = .4f;
        public const float ShotDamage = 100, ShotInterval = 1.1f, ShotSpeed = 26 * Arena.Scale;

        public static CombatTarget[] TrainingTargets(float armor = 0) => new[]
        {
            // The first push cuts across the inner corner of the upper jungle.
            Dummy(9.5f, 10.5f, armor), Dummy(4.5f, -8.5f, armor), Dummy(6.5f, -12.25f, armor)
        };

        private static CombatTarget Dummy(float x, float z, float armor) =>
            new CombatTarget(new ArenaPoint(-Arena.SpawnOffset + x * Arena.Scale, z * Arena.Scale), armor: armor);
    }
}
