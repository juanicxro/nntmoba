# Portão A · PASS · quinta rodada autorizada

Confrontei os três PNGs do Cycles com a pose e as formas da folha 2, as vistas da folha 1 e o [render da v0](../iter_04/11c_idle_lombra.png). O [turnaround anterior](../lookdev_iter_04/C8_blend_turnaround.png) mostra o defeito que motivou esta rodada.

| Inspeção | Resultado |
|---|---|
| [A1 · Guarda em argila](A1_closeup_face_hands_clay.png) | PASS. A luz lateral recorta a testa, a ponte do nariz, a maçã do rosto e o queixo. Os dedos dobrados têm nós contíguos com o polegar por cima. As faixas atravessam o pulso em diagonal. A borda superior do capuz arredonda sobre o ombro. |
| [A2 · Frente e costas](A2_fullbody_clay_compare.png) | PASS. Deltoide e antebraço têm planos distintos. Os joelhos e as duas massas das panturrilhas continuam legíveis. A ponta das mechas afina. Não há forro aparente atravessando o viés. A malha de jogo ainda mostra alguns segmentos no contorno das mechas e dos calçados. |
| [A3 · Dois enquadramentos dos shorts](A3_shorts_uv_check.png) | PASS para o equilíbrio solicitado. Em cima, a guarda a 11° de azimute e 10° de elevação. Embaixo, a A-pose frontal. À esquerda a grade acompanha as dobras e à direita as duas estampas estão inteiras, com olho, orelha, focinho e mandíbula distinguíveis. As cabeças voltaram a ter proporções semelhantes na vista de frente. |

O [molde aplicado via Bridge](bridge_shape.txt) combina as projeções em repouso e em guarda. Ajustei 52 e 54 dos 220 vértices de cada painel e redistribuí pesos nos mesmos ossos do traje. Usei o [corte 4](UV_estudo/cuts.json) do estudo numérico da rodada 05. A v0 aberta permaneceu ativa.

| Largura dividida pela altura na projeção | Calçao.L | Calçao.R | Diferença absoluta |
|---|---:|---:|---:|
| Frente em A-pose | 0,9223 | 0,9293 | 0,0070 |
| Guarda em 3/4 | 0,9222 | 0,9208 | 0,0014 |

Medi [12.659 centros de texels da estampa](A_projecoes.json) por interpolação nos triângulos da malha avaliada no Blender. Nenhum ficou sem face ou com cobertura dupla. [Cobertura das duas ilhas](A_emblemas.json). As medidas referem-se ao teste bicolor anterior ao bake. O erro médio quadrático da aproximação afim fica entre 1,50 e 2,98 mm. A curvatura e as dobras ainda alteram a escala local. Não se trata de uma garantia de rigidez em qualquer ângulo.

[Geometria](A_medidas.json) · 8.198 vértices, 15.466 triângulos, 59 ossos, até 3 influências e altura de 1,90000010 m. O mínimo avaliado em Z é −0,000000011 m. [Interseções](A_contato.json) · Em repouso e nos 62 quadros, não detectei autointerseção dos shorts, braços, dedos, polegares e bandagens testados nem cruzamentos dos shorts com a perna correspondente. As camadas intencionalmente sobrepostas entre peças diferentes ficam fora desse teste. Os avisos gerais de contato do Bridge provêm da cena ativa anterior, cujo resumo ficou idêntico antes e depois da operação.

[Arquivo de trabalho](Versions/A_escultura_uv.blend) · [Renders de argila](A_render_clay.json) · [Render da grade](A_render_uv.json) · [Atlas com os dois moldes](A_atlas.json).
