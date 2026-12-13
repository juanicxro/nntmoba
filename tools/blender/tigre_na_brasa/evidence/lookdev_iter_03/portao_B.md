# Portão B · FAIL · terceira rodada

Abri os quatro renders e os cinco mapas em disco. Usei a folha 2 como alvo e o [quadro certificado da v0](../iter_04/11c_idle_lombra.png) como antes.

- [B1](B1_hero_34_cold_vs_hot.png) · O contorno é laranja, o núcleo é branco-dourado e a luz alcança pele, faixa e fundo próximos. A sombra roxa das mãos foi neutralizada. Há pontos escuros de um pixel na borda da emissão.
- [B2](B2_moba56_cold_vs_hot.png) · FAIL. As listras aparecem a 56°, mas o serrilhado pontilhado reduz a clareza da brasa. A diferença entre o passe de emissão sem filtragem e a imagem total já filtrada está produzindo números negativos. [Amostras](B_pixels.json).
- [B3](B3_before_vs_after.png) · PASS na fidelidade do antes. A metade esquerda é idêntica, pixel a pixel, à metade quente do render da v0. Os emblemas estreitaram e a silhueta do capuz ficou arredondada.
- [B4](B4_maps_sheet.png) · PASS na leitura dos mapas. A máscara mostra o traço central branco. O mapa metálico foi inspecionado separadamente. [Dados da pintura](B_mapas.json).

Preservar a geometria aprovada em lookdev_iter_02. Na quarta rodada, separar a emissão antes de reduzir ruído na luz refletida e conferir as duas câmeras. O portão C aguarda.
