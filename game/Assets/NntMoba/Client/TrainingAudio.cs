using System;
using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    internal sealed class TrainingAudio : IDisposable
    {
        private readonly AudioSource source;
        private readonly AudioClip strike, slam, block, rush;

        public TrainingAudio(GameObject root)
        {
            source = root.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.spatialBlend = 0;
            strike = Sound("Golpe", .14f, 109, .25f);
            slam = Sound("Impacto", .37f, 61, .52f);
            block = Sound("Proteção", .22f, 395, .02f);
            rush = Sound("Avanço", .23f, 170, .85f);
        }

        private static AudioClip Sound(string name, float duration, float pitch, float noise)
        {
            const int rate = 24000;
            var data = new float[(int)(rate * duration)];
            var random = new System.Random(58);
            float phase = 0, low = 0;
            for (int i = 0; i < data.Length; i++)
            {
                float t = (float)i / data.Length;
                phase += 2 * Mathf.PI * pitch * (1 + 2.5f * Mathf.Exp(-12 * t)) / rate;
                low = Mathf.Lerp(low, (float)random.NextDouble() * 2 - 1, .33f);
                float tone = Mathf.Sin(phase) + .25f * Mathf.Sin(phase * 2.1f);
                float envelope = Mathf.Min(1, t * 90) * Mathf.Exp(-6 * t) * (1 - t);
                data[i] = Mathf.Lerp(tone, low, noise) * envelope * .75f;
            }
            var clip = AudioClip.Create(name, data.Length, 1, rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        public void Cast(FighterMove move)
        {
            if (move is FighterMove.Dash or FighterMove.Teep or FighterMove.Throw or FighterMove.Advance or
                FighterMove.Retreat or FighterMove.DragRush or FighterMove.Flash or FighterMove.Frenzy or FighterMove.Jugular)
                source.PlayOneShot(rush, .29f);
            if (move is FighterMove.Drag or FighterMove.Clinch or FighterMove.Breach)
                source.PlayOneShot(block, .18f);
            if (move is FighterMove.Pierce or FighterMove.RangedBasic)
                source.PlayOneShot(strike, move == FighterMove.Pierce ? .65f : .38f);
            if (move is FighterMove.Roar or FighterMove.Slam or FighterMove.Detonate)
                source.PlayOneShot(slam, .42f);
        }

        public void Hit(HitKind kind)
        {
            if (kind == HitKind.Clash || kind == HitKind.Wall || kind == HitKind.Burst)
                source.PlayOneShot(slam, .7f);
            else if (kind == HitKind.Immune || kind == HitKind.Protected)
                source.PlayOneShot(block, .28f);
            else
                source.PlayOneShot(strike, kind == HitKind.Critical ? .52f : .3f);
        }

        public void Dispose()
        {
            if (source != null) source.Stop();
            UnityEngine.Object.Destroy(strike);
            UnityEngine.Object.Destroy(slam);
            UnityEngine.Object.Destroy(block);
            UnityEngine.Object.Destroy(rush);
        }
    }
}
