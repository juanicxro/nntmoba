using UnityEngine;
using Random = System.Random;

namespace NntMoba.Client
{
    internal static class ArenaFoliage
    {
        private static readonly Color Pine = new Color32(24, 75, 65, 255);
        private static readonly Color Jade = new Color32(29, 152, 103, 255);
        private static readonly Color Lime = new Color32(202, 217, 65, 255);
        private static readonly Color SeaGreen = new Color32(48, 202, 161, 255);
        private static readonly Color Pollen = new Color32(255, 186, 47, 255);

        private static float Sample(Random random) => (float)random.NextDouble();

        // The folded blade gives the two halves of each leaf different light responses.
        private static void Leaf(ArenaMesh mesh, Vector3 root, Vector3 tip, Vector3 normal,
            float width, Color tone)
        {
            Vector3 edge = Vector3.Cross(normal, tip - root).normalized * width;
            Vector3 middle = Vector3.Lerp(root, tip, .48f) + normal * (width * .74f);
            Vector3 ridge = middle + normal * (width * .47f);
            Color dark = Color.Lerp(tone, Pine, .47f);
            Color light = Color.Lerp(tone, Lime, .18f);
            mesh.Tri(root, middle - edge, ridge, dark);
            mesh.Tri(root, ridge, middle + edge, tone);
            mesh.Tri(ridge, middle - edge, tip, tone);
            mesh.Tri(ridge, tip, middle + edge, light);
        }

        public static void Rosette(ArenaMesh mesh, Random random, Vector3 p, float size)
        {
            float phase = Sample(random) * 2 * Mathf.PI;
            Color shade = Color.Lerp(Pine, Jade, Sample(random));
            Color tipTint = random.Next(3) == 0 ? SeaGreen : Lime;
            for (int i = 0; i < 11; i++)
            {
                // Golden angle, with the shorter inner whorl standing more upright.
                float a = phase + i * 2.39996f;
                var radial = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                float t = i * .1f;
                float height = (.12f + .37f * t + .15f * Sample(random)) * size;
                Vector3 tip = p + radial * ((.43f - .29f * t + .15f * Sample(random)) * size)
                    + Vector3.up * height;
                var tone = Color.Lerp(shade, tipTint, t * .71f + .26f * Sample(random));
                Leaf(mesh, p, tip, Vector3.up, (.053f + .107f * Sample(random)) * size, tone);
            }
            if (size > .9f && random.Next(12) == 0)
            {
                // Small flower spikes on the larger, sheltered plants.
                for (int i = 0; i < 3; i++)
                {
                    var bud = p + new Vector3(Sample(random) * .42f - .21f, .49f + Sample(random) * .17f,
                        Sample(random) * .26f - .13f) * size;
                    var offset = Vector3.right * (.026f * size);
                    mesh.Quad(p - offset, bud - offset, bud + offset, p + offset, Jade);
                    Leaf(mesh, bud, bud + new Vector3(.04f, .09f, .15f) * size,
                        Vector3.up, .075f * size, Pollen);
                }
            }
        }

        public static void Fern(ArenaMesh mesh, Random random, Vector3 p, float size)
        {
            float phase = Sample(random) * 2 * Mathf.PI;
            for (int i = 0; i < 4; i++)
            {
                float a = phase + i * Mathf.PI / 2;
                var axis = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                var side = Vector3.Cross(Vector3.up, axis);
                float reach = size * (.55f + .25f * Sample(random));
                Vector3 last = p;
                for (int j = 1; j <= 6; j++)
                {
                    float t = j / 6f;
                    Vector3 next = p + (axis * (t * t) + Vector3.up * (t * (1.75f - t))) * reach;
                    Vector3 rib = side * (reach * .017f);
                    mesh.Quad(last - rib, next - rib, next + rib, last + rib, Jade);
                    if (j > 1)
                    {
                        var tone = Color.Lerp(Jade, Lime, t * .6f);
                        float length = (.32f - t * .23f) * reach;
                        Leaf(mesh, last, next - side * length, Vector3.up, length * .28f, tone);
                        Leaf(mesh, last, next + side * length, Vector3.up, length * .28f, tone);
                    }
                    last = next;
                }
            }
        }

        public static void Vine(ArenaMesh mesh, Random random, Vector3 p, float length, float size)
        {
            int count = Mathf.Max(3, Mathf.RoundToInt(length / (size * .25f)));
            Vector3 width = Vector3.right * (size * .027f);
            var tint = random.Next(3) == 0 ? SeaGreen : Lime;
            Vector3 last = p;
            for (int i = 1; i <= count; i++)
            {
                float t = (float)i / count;
                var next = p + new Vector3(Mathf.Sin(t * 7) * size * .15f, -length * t, -.026f * size);
                mesh.Quad(last - width, last + width, next + width, next - width, Pine);
                float scale = size * (1 - .55f * t);
                float spread = (i % 2 == 0 ? 1 : -1) * (.23f + .17f * Sample(random));
                Vector3 tip = next + new Vector3(spread, -.16f, -.24f) * scale;
                Leaf(mesh, last, tip, Vector3.back, .21f * scale, Color.Lerp(Jade, tint, Sample(random) * .8f));
                last = next;
            }
        }
    }
}
