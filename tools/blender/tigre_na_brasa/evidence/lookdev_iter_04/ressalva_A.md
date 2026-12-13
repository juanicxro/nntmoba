# Reavaliação de A · emblemas dos shorts

**PASS para a guarda de referência. FAIL para a exigência ampla de proporções uniformes também em repouso.** O achado foi feito ao abrir o [turnaround da fonte final](C8_blend_turnaround.png) depois das provas de reimportação. O parecer anterior sobre a [grade e os tigres na guarda](../lookdev_iter_02/A3_shorts_uv_check.png) fica preservado com seu escopo original.

Nos shorts, o tigre do lado esquerdo anatômico aparece à direita de quem olha o modelo de frente. Na guarda, os desenhos são nítidos e têm tamanhos próximos. Com as pernas retas, o da esquerda anatômica afina e se alonga. O outro é mais largo. Isso já está presente no arquivo editável e independe da exportação.

| Medição na projeção ortográfica | Calçao.L | Calçao.R |
| --- | ---: | ---: |
| Texels metálicos medidos na ilha frontal | 6.987 | 6.998 |
| Texels sem correspondência ou sobrepostos | 0 | 0 |
| Largura e altura em guarda 3/4 | 124,0 × 134,6 mm | 124,0 × 136,5 mm |
| Largura / altura em guarda 3/4 | 0,921 | 0,908 |
| Largura / altura em guarda de frente | 1,126 | 1,077 |
| Largura / altura em A-pose de frente | 0,569 | 1,300 |
| Razão entre escalas principais em A-pose, de frente | 2,178 | 1,258 |

[Dados medidos](C8_emblemas.json) · [Script de análise](../../look_emblem.py) · [Projeção de origem](../lookdev_iter_02/A_medidas.json)

Para cada amostra com canal metálico maior que 0,5, o script determina o triângulo da ilha e interpola a posição usando coordenadas baricêntricas. A razão largura/altura é a da caixa projetada do desenho antes de recortes por outras peças. O ajuste afim do UV à vista de referência tem razão entre escalas principais de aproximadamente 1. A projeção em guarda favorece essa pose. A deformação da perna e a rotação das faces quando ela se estende mudam a proporção percebida. O valor de 0,003% de A3 é local à vista de referência.

A quarta iteração encerra a alçada solicitada. Depende de decisão do autor manter a prioridade na guarda ou autorizar outra rodada para equilibrar a parametrização e os pesos das duas ilhas na superfície entre as poses. Os arquivos da quarta rodada ficam íntegros para comparação.

