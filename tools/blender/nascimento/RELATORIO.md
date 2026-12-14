# Nascimento · revisão do modelo 3D

[Comparar as formas](LOOKDEV.html) · [Abrir a cena dupla](nascimento_dupla.blend) · [Assistir ao vídeo](evidence/entrega/Nascimento.mp4) · [Instruções de autoria](README.md)

## Decisões de desenho

Usei as duas pranchas fornecidas e o kit v1.0. O humano tem pele morena, cabelo ondulado grisalho, barba curta, cicatriz facial, farda camuflada, rádio, relógio, joelheiras, coturnos e um acessório de mão estilizado. O cordão vermelho com presas marfim aparece no peito e nas costas. O Worgen conserva a identificação pelo uniforme, mas tem focinho projetado, crina prateada, olhos vermelhos emissivos, cicatrizes claras, garras e pernas digitígradas.

A imagem do Worgen traz uma cauda. A seção 1 do kit exige explicitamente a forma sem cauda. Segui o texto. Modelei a forma humana com a altura de referência do Tigre e apliquei o aumento de 25% à altura de autoria da forma lupina. A flexão dos joelhos e a inclinação do tronco reduzem a diferença aparente em algumas poses.

| Medida | [Humano](nascimento_humano.blend) | [Worgen](nascimento_worgen.blend) |
|---|---:|---:|
| Altura em repouso | 1,90 m | 2,375 m |
| Peças editáveis | 51 | 57 |
| Vértices de autoria | 17.603 | 16.292 |
| Triângulos no GLB | 33.142 | 30.660 |
| Ossos por armação | 35 | 35 |
| Influências máximas por vértice | 2 | 2 |
| Malhas no GLB | 3 | 2 |
| Materiais no GLB | 1 | 1 |
| Ações NLA / amostras | 9 / 219 | 11 / 252 |

## Quatro etapas de revisão

### 1 · Forma

O [Blender Bridge](evidence/iter_05/bridge.txt) construiu duas coleções sem alterar a cena original. As primeiras passagens isolaram [cabeça humana](evidence/rosto/Humano_face.png), [crânio e crina](evidence/cranio/Worgen_face.png) e [corte da roupa](evidence/corte/Humano_front.png). A rodada 05 inclui o suporte do cilindro no cinto. Nas duas formas, a inspeção em repouso encontrou zero bordas abertas, vértices soltos, faces de área nula ou arestas não manifold. A [checagem de contato](evidence/pose_final/contatos.json) encontrou contato de cada peça com pelo menos uma outra peça. O modelo tem partes sobrepostas de roupa e equipamento por construção.

| Forma | Vistas de autoria | Registro |
|---|---|---|
| Humano | [Frente](evidence/iter_05/Humano_Frente.png) · [Perfil](evidence/iter_05/Humano_Perfil.png) · [Dorso](evidence/iter_05/Humano_Costas.png) · [Malha](evidence/iter_05/Humano_Wire.png) | [Medidas](evidence/iter_05/Humano.json) |
| Worgen | [Frente](evidence/iter_05/Worgen_Frente.png) · [Perfil](evidence/iter_05/Worgen_Perfil.png) · [Dorso](evidence/iter_05/Worgen_Costas.png) · [Malha](evidence/iter_05/Worgen_Wire.png) | [Medidas](evidence/iter_05/Worgen.json) |

### 2 · Cor, textura e leitura

Cada forma tem [cinco mapas de 2.048 × 2.048](../../../assets/characters/nascimento/) com albedo, normal tangente, rugosidade, metalicidade e máscara de emissão. O albedo inclui oclusão calculada com 40 raios por vértice. No GLB, a textura combinada guarda máscara em R, rugosidade em G e metalicidade em B. A textura emissiva separada usa vermelho. Os canais de dados são lineares. O mapa normal é derivado do relevo pintado na textura.

O [atlas](evidence/iter_05/atlas.json) cobre 56,1% dos pixels para o humano e 61,3% para o Worgen. Não há triângulos com área UV nula. Algumas pontas, costuras e chanfros projetam menos de meio pixel quadrado em 2K e dependem da filtragem da textura. Os closes de estudo em `cor_01` e `cor_02` registram o desenvolvimento. As vistas abaixo mostram os binários de entrega.

[Retrato humano](evidence/entrega/Humano_Rosto.png) · [Retrato Worgen](evidence/entrega/Worgen_Rosto.png) · [Dorso](evidence/entrega/Costas.png) · [Gesto](evidence/entrega/Combate.png)

![Detalhe a 56°](evidence/entrega/MOBA_56.png)

A vista acima aproxima os modelos para revisão. Para a [simulação de escala em 1080p](evidence/entrega/Arena_Frente.png), reproduzi no Blender as constantes de [ArenaFraming](../../../game/Assets/NntMoba/Client/ArenaFraming.cs), [ArenaCamera](../../../game/Assets/NntMoba/Client/ArenaCamera.cs) e a relação de escala de [TigreAvatar](../../../game/Assets/NntMoba/Client/Tigre/TigreAvatar.cs). O teste usou um piso neutro, FOV vertical de 27°, inclinação de 56°, rotação horizontal de 8° e distância de 74 unidades, equivalentes a 35,15 m no espaço de autoria. As silhuetas em guarda ocupam 83,6 e 101,2 pixels de altura. [Corrida](evidence/entrega/Arena_Corrida.png) · [Costas](evidence/entrega/Arena_Costas.png) · [Ação](evidence/entrega/Arena_Ataque.png) · [Medições](evidence/entrega/projecao.json)

### 3 · Deformação e ações

A primeira revisão encontrou o colar atravessando os bolsos. A segunda expôs contato entre o cilindro e a calça. As rodadas seguintes ajustaram o encaixe e o movimento do cilindro em relação ao quadril. No Worgen, os contatos restantes caíram de 138 ocorrências na [terceira rodada](evidence/pose_03/Worgen_rig.json) para 12 na [quarta](evidence/pose_04/Worgen_rig.json) e zero na [quinta](evidence/pose_05/Worgen_rig.json). Repeti a auditoria depois da inclusão do suporte.

Os registros finais do [Humano](evidence/pose_final/Humano_rig.json) e do [Worgen](evidence/pose_final/Worgen_rig.json) cobrem as 471 amostras. Os pares selecionados em [provas.py](provas.py) passaram sem interseção. O teste exclui as uniões intencionais entre roupa e corpo. Na guarda do Worgen, a menor altura das luvas é 73,8 cm. Na corrida é 58,5 cm. O apoio permanece bípede. A raiz ficou na origem em todas as ações. A [prova de portabilidade](evidence/entrega/portabilidade.json) reabriu a montagem usando só os três arquivos Blender e mediu o movimento das duas armações nos 11 trechos.

| Quadro inicial da [cena dupla](evidence/entrega/dupla.json) | Humano | Worgen |
|---:|---|---|
| 1 | Idle | Idle_Combat |
| 50 | Run | Run_Predator |
| 115 | AA_Shoot | AA_Slash_L |
| 137 | AA_Shoot | AA_Slash_R |
| 159 | Q_Charge_Loop | W_Spin360 |
| 188 | Q_Fire | Q_Jugular |
| 212 | W_Throw | AA_FlashZigZag |
| 240 | E_GroundDash | E_RollRevert |
| 269 | R_RoarTransform | R_DragLoop |
| 290 | Idle | R_Slam |
| 339 | Death | Death |

O [estudo de cada ação](evidence/clipes/poses.json) foi renderizado do GLB. O vídeo monta uma seleção dos clipes em 288 quadros a 24 fps. O primeiro enquadramento cortava as garras no giro. A tomada corrigida mantém [margens superiores a 5%](evidence/entrega/quadros.json) entre as caixas projetadas e entre as figuras e os limites da tela.

### 4 · Exportação e retorno

Os GLBs usam metros, eixo vertical +Y e frente +Z. Cada arquivo tem um esqueleto, um material e o cilindro em uma malha própria. O acessório de mão do humano também é uma malha separada. No Blender a frente é −Y com +Z para cima.

| Forma | Encaixes e pais | GLB e validação |
|---|---|---|
| Humano | `Socket_Weapon_R` e `Socket_Muzzle` em `Hand.R`, `Socket_Belt_Canister` em `Canister` | [Modelo](../../../assets/characters/nascimento/nascimento_humano.glb) · [Estrutura](evidence/entrega/Humano_glb.json) · [Khronos](evidence/entrega/humano_khronos.json) · [Retorno](evidence/entrega/Humano_retorno.json) |
| Worgen | `Socket_Claw_L` e `Socket_Claw_R` em `Middle.L` e `Middle.R`, `Socket_Chest` em `Chest` | [Modelo](../../../assets/characters/nascimento/nascimento_worgen.glb) · [Estrutura](evidence/entrega/Worgen_glb.json) · [Khronos](evidence/entrega/worgen_khronos.json) · [Retorno](evidence/entrega/Worgen_retorno.json) |

Khronos glTF Validator 2.0.0-dev.3.10 encontrou zero erros e zero avisos nos dois arquivos. As três mensagens informativas `NODE_EMPTY` por modelo identificam os encaixes. Após reabrir o GLB em cena vazia, comparei os vértices deformados com os da cena de autoria por vizinho mais próximo nos dois sentidos. O maior desvio foi 0,00798 mm no humano e 0,01335 mm no Worgen. A maior variação por componente das matrizes dos encaixes ficou abaixo de 0,000005. A [conferência no Bridge](evidence/entrega/bridge_final.json) também verificou as imagens empacotadas e as ações da cena dupla.

Uma reconstrução em outra pasta reproduziu os dez PNGs e o GLB humano byte a byte. A comparação de todos os acessores do GLB Worgen encontrou quatro componentes de tangente com diferença máxima de 0,00010002. Índices, posições, normais, pesos, UVs, encaixes e curvas ficaram iguais.

## Limites desta etapa

Os clipes são estudos de movimento no lugar. A montagem usa cortes e pausas para inspeção. As poses de entrada e saída não fazem a troca automática de forma. Em `W_Throw` o gesto já existe e o cilindro permanece preso ao cinto. A entrega não adiciona eventos de habilidade, colisores, VFX, ajustes de câmera, importação no cliente Unity ou mudanças na partida. O teste de escala é uma simulação em estúdio. A leitura contra o cenário real e a sincronização do kit dependem da integração.
