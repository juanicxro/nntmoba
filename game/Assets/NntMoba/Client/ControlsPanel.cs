using NntMoba.Simulation;
using UnityEngine;
using Mark = NntMoba.Client.FighterGlyphs.Mark;

namespace NntMoba.Client
{
    internal sealed partial class FighterHud
    {
        private const float PanelWidth = 744, PanelHeight = 596;
        private static readonly string[] Letters = { "N", "Q", "R" };
        private static readonly string[] ModeNames = { "Normal", "Quick Cast", "On Release" };
        private static readonly string[] ModeActions = { "Clique esquerdo", "Ao pressionar", "Ao soltar" };
        private static readonly Color Surface = new Color32(20, 32, 45, 255);
        private static readonly Color Steel = new Color32(51, 71, 87, 255);

        private static Color ModeColor(CastMode mode) => mode == CastMode.Normal ? Quiet :
            mode == CastMode.QuickCast ? Gold : new Color32(103, 212, 235, 255);

        // Use the same rectangles for Input System events and IMGUI repaint.
        private static float PanelScale => Mathf.Min(Mathf.Min(Screen.width / 890f, Screen.height / 778f), 2f);
        private static Vector2 PanelOrigin => new Vector2(
            (Screen.width - PanelWidth * PanelScale) / 2, (Screen.height - PanelHeight * PanelScale) / 2);

        private static Vector2 LocalPixel(Vector2 pixel) =>
            (new Vector2(pixel.x, Screen.height - pixel.y) - PanelOrigin) / PanelScale;

        private static Rect CloseButton => new Rect(PanelWidth - 94, 22, 64, 30);
        private static Rect ModeButton(int column, int slot) => slot < 0
            ? new Rect(220 + column * 167, 119, 159, 58)
            : new Rect(220 + column * 167, 189 + slot * 47, 159, 40);
        private static Rect AttackButton(int i) => new Rect(30 + i * 347, 457, 337, 56);

        // Return true only for an explicit close. The entire overlay consumes
        // input, including the dimmed area outside the card.
        public bool ClickPanel(Vector2 pixel)
        {
            var p = LocalPixel(pixel);
            if (CloseButton.Contains(p)) return true;
            for (int slot = -1; slot < 4; slot++)
            for (int column = 0; column < 3; column++)
            {
                if (!ModeButton(column, slot).Contains(p)) continue;
                Settings.Apply((CastMode)column, slot < 0 ? null : (Skill?)slot);
                return false;
            }
            for (int i = 0; i < 2; i++)
                if (AttackButton(i).Contains(p)) Settings.SetAttackMove(i == 1);
            return false;
        }

        private void DrawControls(Vector2 pixel)
        {
            Box(0, 0, W, H, new Color(.012f, .035f, .065f, .64f));
            GUI.matrix = Matrix4x4.TRS(PanelOrigin, Quaternion.identity, new Vector3(PanelScale, PanelScale, 1));
            var mouse = LocalPixel(pixel);
            Panel(new Rect(0, 0, PanelWidth, PanelHeight), Edge);
            Icon(28, 20, 35, Mark.Tiger, Gold);
            Label(76, 14, 245, 45, "Controles", 26, Snow, TextAnchor.MiddleLeft);
            Box(424, 34, 7, 7, Green, 4);
            Label(439, 22, 195, 30, "Salvamento automático", 14, Quiet, TextAnchor.MiddleLeft);
            Button(CloseButton, mouse, false, Snow);
            Label(CloseButton.x, CloseButton.y, CloseButton.width, CloseButton.height, "ESC   ×", 14, Snow);
            Box(1, 74, PanelWidth-2, 1, Steel);

            Section(86, "CONJURAÇÃO", 116);
            Label(31, 123, 168, 26, "Modo global", 17, Snow, TextAnchor.MiddleLeft);
            Label(31, 149, 178, 20, "Aplicar a todos os slots", 13, Quiet, TextAnchor.MiddleLeft);

            bool mixed = false;
            for (int slot = 0; slot < 4; slot++)
            {
                float top = ModeButton(0, slot).y;
                var mode = Settings[(Skill)slot];
                mixed |= mode != Settings.Global;
                Icon(31, top+6, 28, SlotIcon(slot), Quiet);
                Label(63, top, 32, 40, Keys[slot], 16, Gold);
                Label(103, top, 108, 40, SlotNames[slot], 15, Snow, TextAnchor.MiddleLeft);
                for (int col = 0; col < 3; col++)
                {
                    var r = ModeButton(col, slot);
                    bool selected = (int)mode == col;
                    var color = ModeColor((CastMode)col);
                    Button(r, mouse, selected, color);
                    Radio(r.center, selected, color);
                }
            }

            for (int col = 0; col < 3; col++)
            {
                var r = ModeButton(col, -1);
                var color = ModeColor((CastMode)col);
                Button(r, mouse, !mixed && (int)Settings.Global == col, color);
                Box(r.x+12, r.y+10, 22, 17, color, 4);
                Label(r.x+12, r.y+9, 22, 18, Letters[col], 12, Ink);
                Label(r.x+43, r.y+5, 115, 26, ModeNames[col], 15, Snow, TextAnchor.MiddleLeft);
                Label(r.x, r.y+30, r.width, 20, ModeActions[col], 13, Quiet);
            }
            Label(31, 378, 680, 24, fighter.IsNascimento ?
                "Segure Q humano para carregar. O W do Worgen é sempre instantâneo." :
                "W sempre dispara ao pressionar. No clínche, isso também vale para E.",
                13, Quiet, TextAnchor.MiddleLeft);

            Section(420, "MOVIMENTO E ATAQUE", 187);
            for (int i = 0; i < 2; i++)
            {
                var r = AttackButton(i);
                bool selected = Settings.InstantAttackMove == (i == 1);
                Button(r, mouse, selected, Gold);
                Radio(new Vector2(r.x+26, r.center.y), selected, Gold);
                Label(r.x+49, r.y+5, 280, 25, i == 0 ? "A + clique esquerdo" : "A instantâneo",
                    16, Snow, TextAnchor.MiddleLeft);
                Label(r.x+49, r.y+28, 280, 21, i == 0 ? "Com indicador de alcance" : "Na posição do cursor",
                    13, Quiet, TextAnchor.MiddleLeft);
            }
            Box(1, 536, PanelWidth-2, 1, Steel);
            KeyHint(31, 53, "RMB", "Mover ou atacar");
            KeyHint(282, 32, "S", "Parar");
            KeyHint(466, 49, "ESC", "Cancelar mira ou fechar");
        }

        private void Section(float y, string title, float offset)
        {
            Label(31, y, 220, 25, title, 14, Gold, TextAnchor.MiddleLeft);
            Box(31+offset, y+12, PanelWidth-62-offset, 1, Steel);
        }

        private void KeyHint(float x, float width, string key, string hint)
        {
            Box(x, 554, width, 24, Slate, 5);
            Label(x, 554, width, 24, key, 13, Snow);
            Label(x+width+10, 554, 192, 24, hint, 13, Quiet, TextAnchor.MiddleLeft);
        }

        private static void Button(Rect r, Vector2 cursor, bool selected, Color accent)
        {
            bool hover = r.Contains(cursor);
            Box(r.x, r.y, r.width, r.height, selected ? accent : hover ? Quiet : Steel, 6);
            Color fill = selected ? Color.Lerp(Surface, accent, hover ? .26f : .13f) : hover ? Slate : Surface;
            Box(r.x+1, r.y+1, r.width-2, r.height-2, fill, 5);
        }

        private static void Radio(Vector2 p, bool selected, Color accent)
        {
            Box(p.x-8, p.y-8, 16, 16, selected ? accent : Edge, 8);
            Box(p.x-6, p.y-6, 12, 12, Surface, 6);
            if (selected) Box(p.x-4, p.y-4, 8, 8, accent, 4);
        }
    }
}
