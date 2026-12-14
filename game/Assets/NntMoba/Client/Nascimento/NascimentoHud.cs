using NntMoba.Simulation;
using UnityEngine;
using Mark = NntMoba.Client.FighterGlyphs.Mark;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.Client
{
    internal sealed partial class FighterHud
    {
        private static readonly string[] HumanKit = { "Perfurante", "Brecha", "Avanço", "Arrasto" };
        private static readonly string[] WolfKit = { "Jugular", "Frenesi", "Recuo", "Arrasto" };
        private static readonly Mark[] WolfIcons = { Mark.Claws, Mark.Spin, Mark.Roll, Mark.Hunt };
        private static readonly string[] NascimentoGuide =
        {
            "Botão direito   ·   Mover ou atacar",
            "A   ·   Mover e atacar       S   ·   Parar",
            "Q   ·   Segure para carregar enquanto anda",
            "W + Q   ·   Detone a zona e exponha os alvos",
            "E   ·   Entre como Worgen ou recue como humano",
            "Worgen   ·   W e ataques para cruzar o alvo",
            "Q   ·   Consuma a marca e reduza a cura",
            "R   ·   Arraste os alvos e finalize em grupo",
            "F3   ·   Sofrer dano de 40% da vida máxima",
            "F4   ·   Curar os alvos para testar Feridas",
            "F5   ·   Liberar as habilidades das duas formas",
            "F6   ·   Ligar ou desligar o atirador mais próximo",
            "F8   ·   Ocultar o alvo 01 e revelá-lo com W"
        };

        private string[] Instructions => fighter.IsNascimento ? NascimentoGuide : Guide;
        private string[] SlotNames => fighter.IsWorgen ? WolfKit : fighter.IsNascimento ? HumanKit : Names;
        private Mark SlotIcon(int i) => fighter.IsWorgen ? WolfIcons[i] :
            (Mark)((int)(fighter.IsNascimento ? Mark.Pierce : Mark.Foot) + i);
        private Rect SwitchButton => new Rect(GuideRect.x+264, GuideRect.y, 134, 30);
        public bool ClickedSwitch(Vector2 pixel) => SwitchButton.Contains(ToHud(pixel));

        private void DrawSwitch(bool hover)
        {
            var r = SwitchButton;
            Box(r.x, r.y+8, 1, 14, Edge);
            if (hover) Box(r.x+4, r.y+3, r.width-8, 24, Slate, 5);
            Label(r.x+6, r.y+3, 29, 24, "F7", 13, Gold);
            Label(r.x+34, r.y+3, 97, 24, fighter.IsNascimento ? "TIGRE" : "NASCIMENTO", 12, Snow);
        }

        private void DrawNascimentoBars(float x, float y, float w, float h, bool large)
        {
            string title, amount;
            if (fighter.IsWorgen)
            {
                float gap = large ? 5 : 3;
                float piece = (w - gap * (N.MaxCharges-1)) / N.MaxCharges;
                for (int i = 0; i < N.MaxCharges; ++i)
                {
                    float left = x + i * (piece + gap);
                    Box(left, y, piece, h, i < fighter.FlashCharges ? Coral : Slate, 2);
                    if (i < fighter.FlashCharges)
                        Box(left, y+h-2, piece*fighter.FlashLeft/N.ChargeLifetime, 2, Snow);
                }
                if (!large) return;
                title = "LAMPEJOS";
                amount = fighter.FlashCharges == 0 ? "0 / 3" :
                    $"{fighter.FlashCharges} / {N.MaxCharges}    ·    {Seconds(fighter.FlashLeft)} s";
            }
            else
            {
                bool zone = !fighter.IsCharging && fighter.BreachLeft > 0;
                float ratio = zone ? fighter.BreachLeft / N.BreachDuration : fighter.Charge;
                Bar(x, y, w, h, ratio, Coral);
                if (!large) return;
                float remaining = fighter.Cooldown(Skill.Q);
                title = zone ? "BRECHA" : fighter.IsCharging ? "CARGA" :
                    remaining > 0 ? "PERFURANTE" : "Q   ·   SEGURE PARA CARREGAR";
                amount = zone ? Seconds(fighter.BreachLeft) + " s" :
                    fighter.IsCharging ? Mathf.RoundToInt(fighter.Charge * 100) + "%" :
                    remaining > 0 ? Seconds(remaining) + " s" : "";
            }
            Shadow(x+6, y-1, w-12, h+2, title, 11, Snow, TextAnchor.MiddleLeft);
            Shadow(x+6, y-1, w-12, h+2, amount, 12, Snow, TextAnchor.MiddleRight);
        }

        private float DamageSide(CombatTarget target, float preferred)
        {
            if (!ScreenPoint(presentation.DisplayPosition(target), 0, out var here)) return preferred;
            float closest = 148 * 148;
            foreach (var other in fighter.Targets)
            {
                if (other == target || !other.Visible ||
                    !ScreenPoint(presentation.DisplayPosition(other), 0, out var there)) continue;
                float squared = (there-here).sqrMagnitude;
                if (squared >= closest) continue;
                preferred = here.x < there.x ? -1 : 1;
                closest = squared;
            }
            return preferred;
        }

        private static string NascimentoTag(CombatTarget target)
        {
            if (target.Dragged) return "ARRASTO";
            if (target.RootLeft > 0) return "RAIZ  " + Seconds(target.RootLeft);
            if (target.WoundsLeft > 0) return "FERIDAS  " + Seconds(target.WoundsLeft);
            if (target.ExposedLeft > 0) return "EXPOSTO  " + Seconds(target.ExposedLeft);
            if (target.InBreach) return "SLOW  30%";
            return null;
        }
    }
}
