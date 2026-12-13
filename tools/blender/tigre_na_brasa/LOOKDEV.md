# Tigre na Brasa · Lookdev 05

[Revisão interativa](LOOKDEV.html) · [Modelo GLB](../../../assets/characters/tigre_na_brasa/tigre_na_brasa.glb) · [Fonte Blender](tigre_na_brasa.blend) · [Vídeo de 8 s](evidence/lookdev_iter_05/C6_tigre_na_brasa.mp4) · [Manifesto de reimportação](evidence/lookdev_iter_05/reimport_manifest_lookdev.json)

A quinta rodada, autorizada para equilibrar os tigres nas duas poses, preservou o rig e as três animações. O [comparativo de dois GLBs reimportados](evidence/lookdev_iter_05/C9_emblemas_glb.png) mostra a rodada 04 à esquerda e a 05 à direita. O código do jogo permaneceu intacto.

| Largura ÷ altura da estampa por lado do rig | Rodada 04 L / R | Rodada 05 L / R | Diferença entre lados na 05 |
|---|---:|---:|---:|
| Frente, A-pose | 0,569 / 1,300 | 0,930 / 0,933 | 0,003 |
| Guarda em 3/4 | 0,921 / 0,908 | 0,927 / 0,921 | 0,006 |

O [teste das estampas no GLB](evidence/lookdev_iter_05/C9_emblemas_glb.json) usou os triângulos da roupa e o canal metálico embutido. Os 12.352 pontos amostrados na versão final têm cobertura única. A razão entre largura e altura ficou parecida nas duas pernas. A roupa continua se dobrando e as estampas encurtam em vista oblíqua, especialmente na corrida com o joelho levantado.

## Portões e evidências

Os links abaixo são relativos à pasta `tools/blender/tigre_na_brasa/` na raiz do repositório. A pasta desta entrega é `evidence/lookdev_iter_05/`. Os 21 PNGs da rodada 05 incluem 16 pranchas ou renders e os cinco mapas. Abri as imagens para a inspeção visual antes de fechar cada portão.

| Portão | Resultado | Evidências |
|---|---|---|
| A · Escultura e UV | [PASS](evidence/lookdev_iter_05/portao_A.md) | [A1 · rosto e mãos](evidence/lookdev_iter_05/A1_closeup_face_hands_clay.png) · [A2 · corpo](evidence/lookdev_iter_05/A2_fullbody_clay_compare.png) · [A3 · grade e estampa](evidence/lookdev_iter_05/A3_shorts_uv_check.png) · [malha](evidence/lookdev_iter_05/A_medidas.json) · [UV em duas poses](evidence/lookdev_iter_05/A_projecoes.json) |
| B · Materiais e brasa | [PASS](evidence/lookdev_iter_05/portao_B.md) | [B1 · frio e quente](evidence/lookdev_iter_05/B1_hero_34_cold_vs_hot.png) · [B2 · 56°](evidence/lookdev_iter_05/B2_moba56_cold_vs_hot.png) · [B3 · v0 e atual](evidence/lookdev_iter_05/B3_before_vs_after.png) · [B4 · mapas](evidence/lookdev_iter_05/B4_maps_sheet.png) · [controle de emissão](evidence/lookdev_iter_05/B_pixels.json) |
| C · Exportação e retorno | [PASS](evidence/lookdev_iter_05/portao_C.md) | [C1 · GLB nas duas câmeras](evidence/lookdev_iter_05/C1_reimport_proof_34_and_56.png) · [manifesto](evidence/lookdev_iter_05/reimport_manifest_lookdev.json) · [Khronos](evidence/lookdev_iter_05/C_khronos.json) · [registro do Bridge](evidence/lookdev_iter_05/bridge_final.txt) |
| C · Movimento | PASS | [C2 · picos](evidence/lookdev_iter_05/C2_reimport_clips.png) · [C3 · guarda](evidence/lookdev_iter_05/C3_idle.png) · [C4 · corrida](evidence/lookdev_iter_05/C4_run.png) · [C5 · ataque](evidence/lookdev_iter_05/C5_jab_cross.png) · [C6 · vídeo](evidence/lookdev_iter_05/C6_tigre_na_brasa.mp4) · [decodificação](evidence/lookdev_iter_05/C6_decode.json) |
| C · Verificações adicionais | PASS nas vistas testadas | [C7 · juntas](evidence/lookdev_iter_05/C7_joint_detail.png) · [C8 · turnaround](evidence/lookdev_iter_05/C8_blend_turnaround.png) · [C9 · emblemas](evidence/lookdev_iter_05/C9_emblemas_glb.png) · [C10 · barra](evidence/lookdev_iter_05/C10_run_weights.png) · [contatos em 240 amostras](evidence/lookdev_iter_05/C_contato_glb.json) |

As folhas 1 e 2 fornecidas guiaram as proporções, guarda, cores e leitura de jogo. O texto do passe veio sem a terceira imagem separada. Para B3 usei a metade quente do [render arquivado da v0](evidence/iter_04/11c_idle_lombra.png). O [teste de pixels](evidence/lookdev_iter_05/B_pixels.json) confirmou que a metade antiga foi reproduzida sem alterações. O estúdio do passe atual usa iluminação e fundo diferentes da v0.

## Entrega para integração

| Arquivo | Conteúdo |
|---|---|
| [tigre_na_brasa.glb](../../../assets/characters/tigre_na_brasa/tigre_na_brasa.glb) | glTF 2.0 binário, +Y para cima, 8.076.512 bytes, animações NLA amostradas e todas as imagens embutidas. SHA-256 `14b7a7afece9d09f5f87502380053c34687df47d4b379f5a174f60466416d869`. |
| [tigre_na_brasa.blend](tigre_na_brasa.blend) | Blender 5.3.1, Cycles. 120 peças editáveis, 8.198 vértices antes das divisões de exportação, UV_Tigre. Inicia no primeiro quadro de Idle_Combat, frio, câmera Cam_Hero. Inclui Cam_MOBA_56 e estúdio. |
| [T_Tigre_Albedo.png](../../../assets/characters/tigre_na_brasa/T_Tigre_Albedo.png) | 2048 × 2048, sRGB. Cor, rubor, oclusão tonalizada, curvatura, gradiente de luminosidade e desenhos. |
| [T_Tigre_Normal.png](../../../assets/characters/tigre_na_brasa/T_Tigre_Normal.png) | 2048 × 2048, dados lineares em espaço tangente, Y positivo. O [bake](evidence/lookdev_iter_05/B_bake.json) usa três subdivisões, deslocamento e referência tangente da malha de jogo. [Malha temporária com 961.536 triângulos](evidence/lookdev_iter_05/Versions/B_highpoly.blend). |
| [T_Tigre_Roughness.png](../../../assets/characters/tigre_na_brasa/T_Tigre_Roughness.png) | 2048 × 2048, linear. No GLB ocupa G de T_Tigre_MaskRoughnessMetallic. |
| [T_Tigre_Metallic.png](../../../assets/characters/tigre_na_brasa/T_Tigre_Metallic.png) | 2048 × 2048, linear. Canal B da mesma textura. |
| [T_Tigre_EmissiveMask.png](../../../assets/characters/tigre_na_brasa/T_Tigre_EmissiveMask.png) | 2048 × 2048, escala de cinza linear com 157 níveis. Canal R da mesma textura. Esse canal guarda a máscara térmica. A oclusão já está composta no albedo. |

A pasta de produção é `assets/characters/tigre_na_brasa/`. As cinco imagens publicadas correspondem aos dados [lidos no binário](evidence/lookdev_iter_05/C_glb.json), com zero diferenças de texel. O GLB armazena quatro imagens. T_Tigre_Albedo e T_Tigre_Normal são diretas. T_Tigre_MaskRoughnessMetallic agrupa os três canais de dados. T_Tigre_Emissive traz a rampa térmica aplicada em sRGB para uso direto pelo material.

**Controle da Lombra.** Na fonte, selecione `Tigre_Rig` e use a propriedade `Lombra_Hot`. Abaixo de 0,50, a emissão vale 0. A partir de 0,50, vale 6,65. O [shader](evidence/lookdev_iter_05/B_shader.json) usa preto até 0,15, laranja #FF3B00 de 0,25 a 0,45, âmbar #FF9E00 de 0,60 a 0,80 e branco-dourado #FFF4B8 de 0,90 a 1, com transições entre as faixas.

O GLB abre frio. No material `Tigre_Lombra`, o campo `KHR_materials_emissive_strength.emissiveStrength` começa em 0. Os extras incluem `LombraThreshold`, `ColdStrength`, `HotStrength`, `EmissiveMaskTexture`, `EmissiveMaskChannel` e `ThermalRampLinear`. A integração deve ler o limiar e acionar a intensidade de 6,65, ou reconstruir a rampa pela máscara. O driver, o compositor Fog Glow e as luzes de recorte do Blender ficam na fonte. A engine precisa oferecer seu próprio bloom e respeitar a extensão de intensidade. A prova C1 ajusta apenas essa intensidade nos materiais importados e recria o estúdio para comparar o resultado. Não houve integração na engine neste passe.

### Estado extraído do GLB

- **Malha.** Tigre_Body e Cigarro, cinco primitivas de desenho, 15.466 triângulos e 11.217 vértices após separar normais e UVs. 59 ossos de deformação, 1 a 3 pesos por vértice e Root imóvel. Materiais `Tigre_Lombra`, `Tigre_Ouro`, `Tigre_Pele` e `Tigre_Tecido`.
- **Escala.** Na fonte, métrico 1, frente −Y, centro do rig na origem. Em repouso, a vertical do binário vai de 0 a 1,899999976 m. No Blender reimportado, dimensões X × Y × Z de 1,454074 × 0,604537 × 1,900001 m, Z mínimo −0,000000908 m e máximo 1,900000095 m. Essa diferença é inferior a um micrômetro no contato dos pés.
- **Retorno.** A [cena de prova](evidence/lookdev_iter_05/reimport_manifest_lookdev.json) começou sem objetos, malhas, armatures, materiais, imagens, ações, luzes ou câmeras. O [validador Khronos](evidence/lookdev_iter_05/C_khronos.json) retornou 0 erros, 0 avisos e seis informações NODE_EMPTY, uma por socket. O estúdio de jogo mediu 56,0000°, 78 mm e ocupação vertical de 14,04%.

| Action a 24 fps | NLA no .blend | Quadros reimportados | Observação |
|---|---|---|---|
| Idle_Combat | 1–25 | 0–24 | Guarda alta em loop |
| Run | 1–17 | 0–16 | Corrida em loop |
| AA1_JabCross | 1–20 | 0–19 | Jab 5–6, direto 12–14, retorno à guarda |

O quadro 0 do GLB corresponde ao 1 da NLA. Os [62 quadros do Blender](evidence/lookdev_iter_05/C_frames.json) e a [avaliação independente do binário](evidence/lookdev_iter_05/C_binary_motion.json) mostram o Root em (0, 0, 0) em todas as amostras. Os deslocamentos a seguir são as distâncias, em centímetros, desde o quadro 0 do ataque até os quadros 5 e 12.

| Socket | Osso pai | Jab | Direto |
|---|---|---:|---:|
| Socket_Cigarette | Head | 7,67 | 24,57 |
| Socket_HandL | Hand.L | 51,30 | 18,89 |
| Socket_HandR | Hand.R | 9,23 | 66,49 |
| Socket_ElbowR | Forearm.R | 10,38 | 56,46 |
| Socket_KneeR | Shin.R | 2,70 | 9,51 |
| Socket_FootR | Foot.R | 2,36 | 16,06 |

### Limites observados

Ainda se percebem segmentos no contorno de algumas mechas, nos dedos e nos tênis, além de serrilhas finas nas listras em close. As faces internas mais comprimidas dos ombros ficaram ocultas nas quatro direções medidas em [C7](evidence/lookdev_iter_05/C7_joint_detail.json). O teste de contato é específico das peças e poses examinadas. A sessão com a v0 ativa sinalizou 20 sobreposições gerais no Bridge. O teste isolado do GLB não detectou autointerseção nos shorts nem cruzamento com a perna correspondente nos 240 instantes verificados.

O exportador do Blender ignora influências de até 0,0001. O maior desvio posicional bruto entre a malha fonte e a reimportada foi 0,01212 mm no quadro 5 de Run, na barra direita. É uma diferença de 0,0224 pixel no [close](evidence/lookdev_iter_05/C10_run_weights.png). Com o mesmo filtro de pesos aplicado à referência temporária, o [teste de precisão](evidence/lookdev_iter_05/C10_run_weights.json) mediu até 0,00614 mm nas três ações.

## Histórico preservado

| Rodada | Diagnóstico e decisão |
|---|---|
| [01](evidence/lookdev_iter_01/portao_A.md) | A falhou. O forro atravessava a bainha direita e o desenho ficava perto demais da jaqueta. |
| [02](evidence/lookdev_iter_02/portao_A.md) | Encurtei o forro, corrigi os pesos e a barra, assentei os cadarços e reposicionei os emblemas. A passou na guarda. [B falhou](evidence/lookdev_iter_02/portao_B.md) pelo tom rosado da luz e pela dupla conversão sRGB do antes. |
| [03](evidence/lookdev_iter_03/portao_B.md) | Corrigi a cor da brasa e o antes. B falhou com pontos escuros nas bordas da emissão ao combinar dados de etapas diferentes da redução de ruído. |
| [04](evidence/lookdev_iter_04/portao_B.md) | Separei a emissão antes de reduzir o ruído na luz refletida. B e a [transferência para GLB](evidence/lookdev_iter_04/portao_C.md) passaram. A [vista frontal adicional](evidence/lookdev_iter_04/ressalva_A.md) revelou distorção fora da guarda e reabriu A. |
| [05](evidence/lookdev_iter_05/portao_A.md) | Com autorização, ajustei o molde, o UV e a distribuição de pesos nas duas poses, refiz os bakes e repeti A, B e C. A [publicação](evidence/lookdev_iter_05/C_publicacao.json) relaciona cada arquivo com o hash da cópia 04 preservada. |

## Auditoria e reprodução

[Leitura da v0 pelo Bridge](evidence/lookdev_iter_01/bridge_v0.txt) · [backup .blend](tigre_na_brasa_v0_backup.blend) · [backup .glb](backup_v0/tigre_na_brasa.glb) · [índice da v0](backup_v0/SHA256SUMS) · [verificador do passe](look_verify.py) · [scripts desta rodada](evidence/lookdev_iter_05/scripts/).

O [relatório v0](RELATORIO.md) e o verificador antigo descrevem a entrega anterior. Para o lookdev, rode na raiz do repositório, com Python, NumPy, Pillow e PyAV instalados no ambiente.

```powershell
python -B tools/blender/tigre_na_brasa/look_verify.py --decode
```

O verificador lê o índice `tools/blender/tigre_na_brasa/SHA256_LOOKDEV`, reconstrói os canais e as amostras de movimento do GLB, confere as atas e compara o vídeo decodificado. Verifica também os 127 itens históricos da v0 usando os backups para os caminhos publicados. O julgamento visual está documentado nas atas.

A reprodução da modelagem parte de [look_shape.py](look_shape.py). [look_short_scan.py](look_short_scan.py) e [look_solve.py](look_solve.py) usam a rodada 04, NumPy e SciPy para o estudo. [look_tailor.py](look_tailor.py) aplica o corte pelo Bridge sobre a escultura preservada. [look_uv.py](look_uv.py), [look_insignia.py](look_insignia.py) e [look_A.py](look_A.py) produzem a etapa A. [look_paint.py](look_paint.py), [look_bake.py](look_bake.py), [look_finish.py](look_finish.py), [look_shader.py](look_shader.py) e [look_B.py](look_B.py) produzem B. [look_export.py](look_export.py), [look_pack.py](look_pack.py), [look_khronos.cjs](look_khronos.cjs), [look_C.py](look_C.py) e [look_motion.py](look_motion.py) fazem a saída e as provas. O vídeo usa FFmpeg. Os geradores que gravam evidências recusam caminhos já ocupados. Para novos experimentos, use uma cópia de trabalho e mantenha o histórico original.
