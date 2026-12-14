using System;
using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public enum CastMode { Normal, QuickCast, QuickCastOnRelease }

    [Serializable]
    public sealed class ControlSettings
    {
        public const string PreferenceKey = "NntMoba.Controls.v1";
        [SerializeField] private CastMode global = CastMode.QuickCast;
        [SerializeField] private CastMode[] slots =
            { CastMode.QuickCast, CastMode.QuickCast, CastMode.QuickCast, CastMode.QuickCast };
        [SerializeField] private bool instantAttackMove;

        public CastMode Global => global;
        public bool InstantAttackMove => instantAttackMove;
        public CastMode this[Skill slot] => slots[(int)slot];

        // Keep the preference for every slot, including self-casts.
        public CastMode EffectiveMode(Skill slot, bool clinched) =>
            IsInstant(slot, clinched) ? CastMode.QuickCast : this[slot];

        internal static bool IsInstant(Skill slot, FighterState fighter) =>
            fighter.IsNascimento ? slot == Skill.W && fighter.IsWorgen : IsInstant(slot, fighter.Clinched);

        internal static bool IsInstant(Skill slot, bool clinched) =>
            slot == Skill.W || (clinched && slot == Skill.E);

        public static ControlSettings Load()
        {
            var settings = new ControlSettings();
            var saved = PlayerPrefs.GetString(PreferenceKey, "");
            if (string.IsNullOrEmpty(saved)) return settings;
            try
            {
                JsonUtility.FromJsonOverwrite(saved, settings);
            }
            catch (ArgumentException)
            {
                return new ControlSettings();
            }
            if (settings.slots == null || settings.slots.Length != 4 ||
                !Valid(settings.global) || !Array.TrueForAll(settings.slots, Valid))
                return new ControlSettings();
            return settings;
        }

        private static bool Valid(CastMode mode) => (uint)mode <= (uint)CastMode.QuickCastOnRelease;

        public void Apply(CastMode mode, Skill? slot = null)
        {
            if (!Valid(mode)) throw new ArgumentOutOfRangeException(nameof(mode));
            if (slot.HasValue) slots[(int)slot.Value] = mode;
            else
            {
                global = mode;
                for (int i = 0; i < slots.Length; i++) slots[i] = mode;
            }
            Save();
        }

        public void SetAttackMove(bool instant)
        {
            instantAttackMove = instant;
            Save();
        }

        private void Save()
        {
            PlayerPrefs.SetString(PreferenceKey, JsonUtility.ToJson(this));
            PlayerPrefs.Save();
        }
    }
}
