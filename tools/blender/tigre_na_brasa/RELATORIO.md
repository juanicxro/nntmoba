# Tigre na Brasa · v0

[GLB para integração](../../../assets/characters/tigre_na_brasa/tigre_na_brasa.glb) · [Cena editável](tigre_na_brasa.blend) · [Albedo](../../../assets/characters/tigre_na_brasa/T_Tigre_Albedo.png) · [Máscara emissiva](../../../assets/characters/tigre_na_brasa/T_Tigre_EmissiveMask.png) · [Manifesto de reimportação](evidence/iter_04/reimport_manifest.json)

![Guarda após reabrir o .blend. À esquerda, 49% de Lombra. À direita, 50%.](evidence/iter_04/11c_idle_lombra.png)

[Assistir à prévia do GLB em movimento](evidence/iter_04/12_movimento_glb.mp4) · 7,5 s a 24 fps. Guarda, corrida e ataque em velocidade normal, com uma repetição do ataque em câmera lenta. Os 62 quadros de origem foram conferidos nas duas pranchas de amostras. As células verdes ao fim das pranchas auxiliares são espaços vazios da grade e não aparecem no vídeo.

## Resultado

Os quatro portões passaram após quatro rodadas. O Blender Bridge construiu a malha em uma nova cena e gravou a [biblioteca geométrica](evidence/iter_02/Versions/geometria_iter_02.blend). Usei o mesmo Blender 5.3.1 em segundo plano para os renders Cycles, o rig, a exportação e o teste em cena vazia. A [cena final voltou ao Bridge](evidence/iter_04/bridge_final.txt) sem substituir o arquivo que estava aberto. O cliente Unity e o código do jogo ficaram intactos.

| Portão | Decisão e auditoria | Evidências inspecionadas | Medições |
|---|---|---|---|
| 1 · Forma | [PASS · iter_02](evidence/iter_02/portao_1.md) | [01 frente](evidence/iter_02/01_front_apose.png) · [02 perfil](evidence/iter_02/02_side_apose.png) · [03 costas](evidence/iter_02/03_back_apose.png) · [04 wireframe](evidence/iter_02/04_wireframe_joints.png) | [Geometria](evidence/iter_02/geometria.json) |
| 2 · Cor e UV | [PASS · iter_02](evidence/iter_02/portao_2.md) | [05 frio](evidence/iter_02/05_moba56_cold.png) · [06 quente](evidence/iter_02/06_moba56_hot.png) · [07 mapas](evidence/iter_02/07_textures_sheet.png) · [05c frio final](evidence/iter_02/05c_moba.png) · [06c quente final](evidence/iter_02/06c_moba.png) · [06d detalhe](evidence/iter_02/06d_detalhe.png) | [UV e máscara](evidence/iter_02/uv.json) · [Cor](evidence/iter_02/cor.json) |
| 3 · Deformação | [PASS · iter_04](evidence/iter_04/portao_3.md) | [08 estresse](evidence/iter_04/08_stress_poses.png) · [09 guarda e corrida](evidence/iter_04/09_anim_idle_run.png) · [10 jab e direto](evidence/iter_04/10_anim_jab_cross.png) · [10b sequência](evidence/iter_04/10b_movimento.png) | [Rig](evidence/iter_04/rig.json) · [Interseções](evidence/iter_04/intersecoes.json) |
| 4 · GLB | [PASS · iter_04](evidence/iter_04/portao_4.md) | [11 reimportação a 56°](evidence/iter_04/11_reimport_proof_moba56.png) · [11b clipes do GLB](evidence/iter_04/11b_reimport_clips.png) · [11c estado no .blend](evidence/iter_04/11c_idle_lombra.png) | [Manifesto](evidence/iter_04/reimport_manifest.json) · [62 quadros](evidence/iter_04/reimport_frames.json) · [Binário](evidence/iter_04/glb.json) · [Khronos](evidence/iter_04/khronos.json) |

## Histórico de correções

1. [iter_01](evidence/iter_01/portao_1.md) · O perfil mostrou um ressalto atrás do shorts. A vista frontal mostrou deltoides planos e uma fresta acima da sola. Corrigi o anel traseiro, o V, os ombros, a axila e a junção do cabedal. O primeiro estudo tinha 13.082 triângulos.
2. [iter_02](evidence/iter_02/portao_3.md) · A silhueta e os mapas foram aprovados. Em close, a intensidade 5,2 clareava demais o âmbar. A potência 2,25 com transformação Standard preservou a cor. No primeiro rig, a pele cortava o emblema, a faixa estreitava no golpe e a corrida inclinava só 8,2° a 10,6°.
3. [iter_03](evidence/iter_03/portao_3.md) · A torção distribuída pelos antebraços e os ajustes internos das coxas recuperaram punhos e emblemas. A verificação quadro a quadro ainda detectou contato do shorts em oito quadros da corrida e no teste de quadril. O pé direito levantava 6,9 mm no direto.
4. [iter_04](evidence/iter_04/portao_3.md) · Limitei a flexão durante a recuperação da passada, ajustei o tecido no quadril e calculei o apoio com os vértices do solado. A coxa direita chegou a 106,51° em relação à vertical para baixo. O tronco inclinou entre 14,0° e 15,6° na corrida. As duas poses e os 62 quadros ficaram sem interseções entre cada perna e seu painel do shorts. As provas 1 e 2 permanecem válidas porque essa etapa alterou apenas pesos e movimento.

## Dados para integração

- O [GLB](../../../assets/characters/tigre_na_brasa/tigre_na_brasa.glb) usa metros e +Y para cima. A frente −Y do Blender corresponde a +Z no glTF. As malhas são `Tigre_Body` e `Cigarro`. Há um skin, 59 ossos, 13.242 triângulos, 9.829 vértices após separar UVs e normais e até três influências por vértice. O arquivo editável conserva as 109 partes e 7.004 vértices.
- A caixa reimportada em A-pose mede 1,457344 × 0,603915 × 1,900001 m nos eixos X, Y e Z do Blender. Z mínimo de −0,000001066 m e máximo de 1,899999976 m. O [atributo POSITION original](evidence/iter_04/posicoes_glb.json) tem 36 vértices no chão exato. Em guarda, a altura do primeiro quadro é 1,808388 m.
- `Cam_MOBA_56` tem pitch medido de 56,000°, azimute de 8° e lente de 78 mm. A ocupação vertical é 13,70% na A-pose e 14,04% na guarda reimportada. O GLB leva só o personagem, o rig e os sockets. O estúdio de auditoria está no .blend.
- Materiais exatos do GLB e do arquivo reimportado incluem `Tigre_Lombra`, `Tigre_Ouro`, `Tigre_Pele` e `Tigre_Tecido`. Os dois PNGs de 2048 × 2048 foram embutidos sem alteração de bytes. A máscara contém apenas preto e branco.

### Clipes a 24 fps

| Action e trilha NLA | .blend | GLB e reimportação | Duração | Uso |
|---|---:|---:|---:|---|
| `Idle_Combat` | 1–25 | 0–24 | 1,000 s | Loop de guarda |
| `Run` | 1–17 | 0–16 | 0,667 s | Loop de corrida |
| `AA1_JabCross` | 1–20 | 0–19 | 0,792 s | Um ataque, retorno à guarda |

A origem de tempo do GLB é zero. O jab esquerdo mantém contato nas amostras 5–6 e o direto direito nas amostras 12–14. Os extremos dos três clipes coincidem e a translação de `Root` foi zero em todas as amostras. No editor NLA, a trilha de guarda começa ativa. Para assistir às outras, isole a trilha desejada e use seu intervalo.

### Sockets

Deslocamento em metros entre o quadro inicial de `AA1_JabCross` e os dois picos, medido no mundo após a reimportação.

| Empty | Osso | Até o jab | Até o direto |
|---|---|---:|---:|
| `Socket_Cigarette` | `Head` | 0,0767 | 0,2457 |
| `Socket_HandL` | `Hand.L` | 0,5130 | 0,1889 |
| `Socket_HandR` | `Hand.R` | 0,0923 | 0,6649 |
| `Socket_ElbowR` | `Forearm.R` | 0,1038 | 0,5646 |
| `Socket_KneeR` | `Shin.R` | 0,0270 | 0,0951 |
| `Socket_FootR` | `Foot.R` | 0,0236 | 0,1606 |

### Lombra

No .blend, selecione `Tigre_Rig` e altere a propriedade personalizada `Lombra` no intervalo de 0 a 1. Confira em modo renderizado. O driver passou de 0,0 a 2,25 em [49% e 50%](evidence/iter_04/guarda.json).

O GLB abre frio. A engine deverá escolher o fator emissivo de `Tigre_Lombra` pelo limiar de 0,5. Os extras do material guardam `ColdEmissiveFactor = [0,0,0]`, `HotEmissiveFactor = [1,0.315,0.016]` e `HotStrength = 2.25`. Se o importador já aplicar `KHR_materials_emissive_strength`, evite multiplicar a potência de novo. O GLB não executa o driver do Blender. A integração do medidor e qualquer efeito de bloom ficam fora desta entrega.

### Limites da verificação

A [reimportação](evidence/iter_04/reimport_manifest.json) começou com zero objetos, malhas, armatures e ações. A maior distância de um vértice reimportado ao original mais próximo foi 0,0058 mm. O maior erro entre sockets correspondentes foi 0,0051 mm. O [validador Khronos](evidence/iter_04/khronos.json) encontrou zero erros e três avisos. Um sinaliza a emissão inicial zerada, os outros dois sinalizam as duas malhas com skin sob um contêiner identidade. A transformação animada vem dos ossos. Também há seis informes sobre os nós de socket vazios e três vínculos redundantes ao mesmo albedo.

As lapelas, as pontas do cabelo e os dedos têm acabamento simplificado em close. As roupas e seus apliques são superfícies sobrepostas. O Bridge sinalizou interseções genéricas no conjunto editável. O teste geométrico específico cobriu as pernas contra os respectivos painéis do shorts. A revisão visual cobriu as poses documentadas. A v0 não foi testada no Unity.

[Scripts e reprodução](README.md) · [Inventário SHA-256](SHA256SUMS)

