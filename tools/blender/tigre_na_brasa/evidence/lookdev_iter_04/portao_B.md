# Portão B · PASS · quarta rodada

Inspeção visual dos quatro PNGs e dos cinco mapas gravados, com a folha 2 como alvo. O anexo desta etapa continha texto. O “antes” é a metade quente do [render preservado da v0](../iter_04/11c_idle_lombra.png).

| Critério | Auditoria |
| --- | --- |
| [B1 · pintura e materiais](B1_hero_34_cold_vs_hot.png) | PASS. Há sombras quentes entre as faixas, sob a gola e nos dedos. O canelado e os tons na pele separam a regata e os planos das articulações. A sola é mais escura. O metal responde à luz de forma diferente do cós. |
| [B3 · aproximação ao alvo](B3_before_vs_after.png) | PASS. O capuz tem contorno arredondado, as faixas atravessam o punho em diagonal, os nós dos dedos formam uma linha articulada e a arcada, a barba e os gomos do cabelo estão definidos. Os tigres agora cabem nas frentes das pernas, longe do centro e da barra. O rosto, as mãos e o calçado continuam mais angulares que na ilustração. A metade antiga tem zero pixels alterados. |
| [B1 · brasa](B1_hero_34_cold_vs_hot.png) | PASS. O recorte escuro dá lugar a bordas laranja, centros amarelo-claros, reflexo local e halo. A ponta do cigarro também acende. A emissão foi separada da luz refletida antes da redução de ruído. Nas medições lineares, nenhum valor não finito ou negativo no par final. O controle com o brilho desconectado mede uma diferença máxima de 0,644 ao religá-lo. |
| [B2 · jogo](B2_moba56_cold_vs_hot.png) | PASS. A 56° e 78 mm, com ocupação vertical de cerca de 14%, distinguem-se a direção da guarda, o cabelo e os braços e pernas acesos. O traço claro está contínuo. Não há pixels com todos os canais saturados. A distância impede avaliar os detalhes dos olhos e do cigarro. |
| [B4 · mapas](B4_maps_sheet.png) | PASS. Albedo e normal acima, rugosidade e máscara abaixo. Os traços com gradação e o ponto da brasa estão isolados em fundo preto. Conferi ainda o [metallic](T_Tigre_Metallic.png) separadamente. Os cinco mapas têm 2048 × 2048. |

Dados de suporte • [bake](../lookdev_iter_03/B_bake.json) · [mapas](B_mapas.json) · [shader](B_shader.json) · [pixels, controle e comparação](B_pixels.json) · [câmera de jogo](B2_prova.json).

