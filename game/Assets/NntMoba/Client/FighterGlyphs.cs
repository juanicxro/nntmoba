using System;
using UnityEngine;

namespace NntMoba.Client
{
    // Original, monochrome marks. Rasterize once so the HUD can tint an icon
    // for cooldowns and enhanced casts without rebuilding textures every frame.
    internal sealed class FighterGlyphs : IDisposable
    {
        public enum Mark
        {
            Tiger, Foot, Smoke, Elbow, Claws, Throw, Knees, Finish,
            Wolf, Pierce, Breach, Advance, Hunt, Spin, Roll
        }
        private readonly Texture2D[] icons = new Texture2D[(int)Mark.Roll + 1];
        public Texture2D this[Mark mark] => icons[(int)mark];

        public FighterGlyphs()
        {
            for (int i = 0; i < icons.Length; i++)
                icons[i] = Rasterize((Mark)i);
        }

        private static Texture2D Rasterize(Mark mark)
        {
            // Paths are expressed on a 32-unit artboard, top left origin.
            const int size = 96;
            var pixels = new Color32[size * size];
            for (int i = 0; i < pixels.Length; i++) pixels[i] = new Color32(255, 255, 255, 0);
            void Path(float width, params float[] xy)
            {
                for (int i = 2; i < xy.Length; i += 2)
                {
                    var a = new Vector2(xy[i-2], xy[i-1]);
                    var b = new Vector2(xy[i], xy[i+1]);
                    var axis = b - a;
                    for (int y = 0; y < size; y++)
                    for (int x = 0; x < size; x++)
                    {
                        var local = new Vector2((x + .5f) / 3, (y + .5f) / 3) - a;
                        float t = Mathf.Clamp01(Vector2.Dot(local, axis) / axis.sqrMagnitude);
                        float distance = (local - axis * t).magnitude;
                        byte alpha = (byte)(255 * Mathf.Clamp01(.5f + 3 * (.5f * width - distance)));
                        int k = x + (size - y - 1) * size;
                        if (alpha > pixels[k].a) pixels[k].a = alpha;
                    }
                }
            }
            switch (mark)
            {
                case Mark.Wolf:
                    Path(2, 4,3, 12,8, 16,7, 20,8, 28,3, 26,14, 29,18, 23,18, 21,24, 16,29,
                        11,24, 9,18, 3,18, 6,14, 4,3);
                    Path(2.4f, 9,13, 13,16);
                    Path(2.4f, 23,13, 19,16);
                    Path(2.5f, 14,21, 18,21, 16,23, 14,21);
                    break;
                case Mark.Pierce:
                    Path(2.8f, 4,28, 26,6);
                    Path(1.6f, 17,5, 28,4, 27,15);
                    Path(1.7f, 4,19, 14,9);
                    Path(1.7f, 13,28, 22,19);
                    break;
                case Mark.Breach:
                    Path(2.2f, 11,6, 21,6, 21,20, 16,23, 11,20, 11,6);
                    Path(2, 14,3, 18,3);
                    Path(2, 11,12, 21,12);
                    Path(1.8f, 7,17, 3,21, 6,25, 16,28, 26,25, 29,21, 25,17);
                    break;
                case Mark.Advance:
                    Path(3, 16,5, 28,16, 16,27);
                    Path(2.4f, 7,7, 17,16, 7,25);
                    Path(1.6f, 3,13, 6,16, 3,19);
                    break;
                case Mark.Hunt:
                    Path(2.5f, 3,7, 10,13, 14,22, 4,17);
                    Path(2.5f, 29,7, 22,13, 18,22, 28,17);
                    Path(2, 16,4, 16,15);
                    Path(2, 8,24, 16,28, 24,24);
                    break;
                case Mark.Spin:
                    Path(2.6f, 4,18, 6,11, 12,6, 21,5, 27,9, 19,10);
                    Path(2.6f, 28,14, 26,21, 20,26, 11,27, 5,23, 13,22);
                    Path(2, 11,16, 16,13, 21,16, 16,19, 11,16);
                    break;
                case Mark.Roll:
                    Path(2.5f, 3,11, 15,7, 23,9, 28,15, 26,23, 15,26, 9,22, 10,17, 17,15);
                    Path(2.5f, 8,4, 3,11, 10,13);
                    break;
                case Mark.Tiger:
                    Path(1.8f, 3,5, 10,7, 16,5, 22,7, 29,5, 27,13, 29,19, 22,26, 16,29, 10,26, 3,19, 5,13, 3,5);
                    Path(2.6f, 16,7, 16,13);
                    Path(2, 10,8, 12,11);
                    Path(2, 22,8, 20,11);
                    Path(2, 7,14, 12,16, 13,18);
                    Path(2, 25,14, 20,16, 19,18);
                    Path(1.8f, 6,19, 10,20);
                    Path(1.8f, 26,19, 22,20);
                    Path(2, 14,21, 18,21, 16,23, 14,21);
                    Path(1.6f, 11,25, 16,23, 21,25);
                    break;
                case Mark.Foot:
                    Path(3, 4,8, 14,14, 25,12, 27,8);
                    Path(2.2f, 3,15, 12,20, 28,16, 29,10);
                    Path(1.7f, 19,14, 20,18);
                    Path(1.5f, 4,26, 16,23);
                    Path(1.5f, 19,7, 12,8);
                    break;
                case Mark.Smoke:
                    Path(2.8f, 6,26, 14,21, 10,15, 14,10, 13,5);
                    Path(2.4f, 15,27, 22,21, 17,14, 22,8, 20,3);
                    Path(1.5f, 24,26, 28,21, 25,16);
                    Path(1.4f, 5,18, 4,14, 7,10);
                    break;
                case Mark.Elbow:
                    Path(3, 4,21, 13,8, 27,17, 25,22, 12,19);
                    Path(2.1f, 8,25, 13,18, 10,15);
                    Path(1.7f, 19,19, 21,14);
                    Path(1.6f, 19,6, 25,9, 29,13);
                    Path(1.6f, 17,25, 23,27);
                    break;
                case Mark.Claws:
                    for (int j = 0; j < 3; j++)
                    {
                        float offset = j * 6;
                        Path(2.5f, 16+offset,4, 8+offset,14, 4+offset,23);
                        Path(1.15f, 16+offset,4, 10+offset,15, 3+offset,28);
                    }
                    break;
                case Mark.Throw:
                    Path(2.7f, 7,26, 5,19, 8,12, 15,8, 26,8);
                    Path(2.4f, 21,3, 28,8, 21,14);
                    Path(1.7f, 12,25, 13,18, 18,15);
                    break;
                case Mark.Knees:
                    Path(3, 4,17, 12,7, 19,17);
                    Path(3, 13,23, 21,13, 28,23);
                    Path(1.6f, 6,25, 10,19);
                    Path(1.6f, 19,27, 22,22);
                    break;
                case Mark.Finish:
                    Path(2.4f, 16,3, 19,12, 29,16, 19,19, 16,29, 13,19, 3,16, 13,12, 16,3);
                    Path(1.6f, 6,6, 10,10);
                    Path(1.6f, 22,22, 26,26);
                    Path(1.6f, 26,6, 22,10);
                    Path(1.6f, 6,26, 10,22);
                    break;
            }
            var image = new Texture2D(size, size, TextureFormat.RGBA32, true)
                { name = mark.ToString(), wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear };
            image.SetPixels32(pixels);
            image.Apply(true, true);
            return image;
        }

        public void Dispose()
        {
            foreach (var icon in icons) UnityEngine.Object.Destroy(icon);
        }
    }
}
