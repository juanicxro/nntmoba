namespace NntMoba.Simulation
{
    // Kit v1.0. Times in seconds, distances in arena units. Dummies count as champions.
    public static class NascimentoConfig
    {
        public const float Health = 1200, Speed = MarkerState.MovementSpeed;
        public const float RangedReach = 13 * Arena.Scale, MeleeReach = 4.2f * Arena.Scale;
        public const float RangedInterval = .80f, MeleeInterval = .65f, BasicDamage = 92, FangMultiplier = 1.3f;
        public const float QuarryHealth = .45f, ChaseBonus = .20f;
        public const float ExposedDuration = 4, ArmorReduction = .15f, TrainingArmor = 30;
        public const float PierceCooldown = 5, ChargeTime = 1, AimPenalty = .20f;
        public const float TapRange = 14 * Arena.Scale, ChargedRange = 28 * Arena.Scale;
        public const float TapWidth = .72f * Arena.Scale, ChargedWidth = .35f * Arena.Scale;
        public const float TapSpeed = 42 * Arena.Scale, ChargedSpeed = 175 * Arena.Scale;
        public const float TapDamage = 105, ChargedDamage = 250, CreepMultiplier = .6f;
        public const float BreachCooldown = 9, BreachRange = 17 * Arena.Scale, BreachRadius = 4.6f * Arena.Scale;
        public const float BreachDuration = 3.5f, BreachSlow = .3f, RootDuration = 1.1f;
        public const float BreachDamage = 90, FullBreachDamage = 215;
        public const float ShiftCooldown = 5, AdvanceRange = 10 * Arena.Scale, RetreatRange = 8 * Arena.Scale;
        public const float AdvanceSpeed = 32 * Arena.Scale, RetreatSpeed = 22 * Arena.Scale;
        public const float RetreatBonus = .25f, RetreatDuration = 1f;
        public const float JugularCooldown = 5, LungeRange = 6 * Arena.Scale, LungeSpeed = 30 * Arena.Scale;
        public const float SlashReach = 3.6f * Arena.Scale, SlashHalfAngle = 38;
        public const float JugularDamage = 125, MissingHealth = .22f, ExposedBonus = 115;
        public const float WoundDuration = 3, HealingReduction = .4f;
        public const float FrenzyCooldown = 8, SpinRadius = 5.8f * Arena.Scale, SpinDamage = 116;
        public const int MaxCharges = 3;
        public const float ChargeLifetime = 4, FlashReach = 7 * Arena.Scale, FlashOffset = 2.75f * Arena.Scale;
        public const float FlashHeal = 42, FlashRefund = 1;
        public const float HuntCooldown = 19, RoarTime = .45f, HuntRange = 16 * Arena.Scale;
        public const float HuntSpeed = 35 * Arena.Scale, HuntHalfWidth = 1.55f * Arena.Scale;
        public const float SlamDamage = 185, SlamMissingHealth = .2f;
        public const float TestHeal = 250;
    }
}
