# Portão B · FAIL · segunda rodada

Examinei B1 a B4 e os cinco mapas gravados. Referências diretas usadas na inspeção foram a folha 2 e [o PNG original da guarda da v0](../iter_04/11c_idle_lombra.png).

- [B1](B1_hero_34_cold_vs_hot.png) · FAIL. A oclusão separa as camadas e o canelado e o trilho têm relevo real. O branco nos nós dos dedos ganha um tom violeta excessivo. As faixas quentes do antebraço estão largas e rosadas. O núcleo é claro, mas a luz dourada se dispersa pouco sobre a pele e as faixas.
- [B2](B2_moba56_cold_vs_hot.png) · A 56° e 78 mm, a guarda ocupa 14,04% da altura. A silhueta continua clara e reconhecível. Falta o tom âmbar no estado quente.
- [B3](B3_before_vs_after.png) · FAIL. A imagem da v0 foi clareada indevidamente pela segunda conversão de sRGB da prancha. A primeira amostra do original é 56, 55, 57. Conferir diretamente o PNG original e refazer o comparativo com conversão única.
- [B4](B4_maps_sheet.png) · As quatro imagens correspondem aos arquivos reais. Verifiquei também o mapa Metallic, em separado. As duas insígnias estão proporcionais. A máscara tem 176 níveis, 4.793 pixels brancos e 66.246 intermediários. Os sinais aparecem nos braços, pernas e ponta do cigarro.

A leitura de criação em B_shader.json ocorreu antes de atualizar as dependências do driver. Na [cena reaberta](B1_prova.json), o valor realmente mudou de 0 para 6,65 em 50%. O quadro linear com Fog Glow afeta 21.673 pixels fora das áreas HDR em comparação à exposição sem o nó. O RGB linear medido em x=606, y=466 do quadro quente passa de (9,09, 3,12, 0,07) para (248, 207, 172) em sRGB após o AgX. A borda da mesma listra chega a (255, 172, 155). A transformada reduz demais a saturação. Próxima rodada deve controlar a exposição da emissão separadamente, suavizar a queda da luz, reduzir a largura de algumas marcas e corrigir a referência na prancha B3. C permanece fechado.
