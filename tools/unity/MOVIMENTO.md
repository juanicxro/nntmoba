# Tigre na Brasa • Movimento no treino

O [conversor](export_tigre.py) abre o GLB de origem em uma cena vazia do Blender e usa [tigre_motion.py](tigre_motion.py) para animar os 59 ossos existentes. O resultado usado pela Unity é [Tigre.fbx](../../game/Assets/NntMoba/Client/Tigre/Tigre.fbx). Os números de quadro desta página começam em zero, a 60 Hz.

## Referências e decisões

O personagem tem proporções estilizadas. As referências orientaram a ordem dos movimentos, as articulações envolvidas e a diferença entre golpes. As poses, amplitudes e durações são decisões de animação para este esqueleto e para os tempos do jogo.

- **Jab e direto.** Na [comparação de golpes retos com 17 boxeadores](https://link.springer.com/article/10.1186/s13102-026-01738-1), a mão da frente terminou o golpe mais cedo. O golpe de trás apresentou maior amplitude e velocidade de rotação do tronco. No Tigre, o jab sai com uma transferência curta de peso. No direto, o calcanhar de trás sobe, a pelve gira, o ombro avança e o cotovelo completa a extensão. O punho fica próximo ao eixo do antebraço.
- **Chute baixo.** O [estudo tridimensional de Gavagan e Sayers](https://pmc.ncbi.nlm.nih.gov/articles/PMC5571909/) descreve a rotação axial da pelve, os movimentos do quadril e a extensão do joelho no chute circular. [Riansoi e colaboradores](https://he01.tci-thaijo.org/index.php/jsst/article/view/215734) estudaram a perna de apoio em iniciantes de Muay Thai. Adaptei os princípios para um golpe mais baixo, com o pé esquerdo girando pelo antepé e o braço direito equilibrando o arco da canela. Os estudos não prescrevem o ângulo de pivô desta animação.
- **Teep e cotoveladas.** Usei dois guias técnicos como referência visual. O [guia de teep](https://muaythaiatlas.com/guides/techniques/teep-push-kick/) separa a subida do joelho, a projeção da pelve, o contato pelo pé e o recolhimento. O [guia de cotoveladas](https://www.muaythailand.co.uk/blogs/muay-thai-techniques/muay-thai-elbows) distingue o arco horizontal da trajetória diagonal. No jogo, E conduz o cotovelo no plano horizontal e R+E desce em diagonal. A outra mão permanece junto ao rosto.
- **Joelhadas e clinche.** O [estudo de William Trial](https://ojs.ub.uni-konstanz.de/cpa/article/view/5733) analisou o movimento do quadril em duas pegadas de clinche com dez atletas amadores de MMA. O Tigre usa uma base mais curta depois de pousar, mantém a tensão da pegada e recolhe o joelho entre os dois contatos do R+W. O salto, a projeção e o gesto de W foram coreografados para o personagem.

## Como os apoios funcionam

O antepé tem um ponto de apoio na sola. Durante um pivô, o tornozelo descreve um arco em torno desse ponto e o calcanhar pode subir. O solucionador de duas articulações determina a direção do joelho, limita o alcance da perna e ajusta a altura contra vértices da sola. A perna que golpeia tem uma trajetória própria. O cotovelo dobrado usa um eixo levado pelo braço e a torção do antebraço se distribui por dois ossos antes do punho.

O arquivo contém 15 clipes. O [prefab](../../game/Assets/NntMoba/Client/Tigre/Tigre.prefab) mantém as referências por identificador. Se alterar a duração de um clipe, atualize também `lastFrame` em `Tigre.fbx.meta` e os marcos correspondentes em [TigreAvatar.cs](../../game/Assets/NntMoba/Client/Tigre/TigreAvatar.cs).

| Ação | Clipes | Reprodução |
|---|---|---|
| Guarda parada | `Idle_Combat` | Ciclo de 60 quadros. A máscara do tronco também permite fechar a guarda andando. |
| Deslocamento | `Run`, `GuardMove`, `Rush` | Três ciclos de 48 quadros. Um único relógio mantém os pés em fase durante as trocas. |
| Autoataque | `AA1_JabCross`, `LowKick`, `Knee` | O quadro 10 liga os socos. O direto depende da confirmação do segundo evento. O próximo ataque usa chute ou joelhada conforme a simulação. |
| Q, W e E | `Teep`, `Drag`, `Elbow` | O W movimenta o tronco, a cabeça e os braços durante a caminhada. |
| R | `FlyingKnee`, `Clinch` | A duração do salto considera a distância livre. Os primeiros 11 quadros fazem a pegada. A transferência de peso continua até o quadro 90. |
| R+Q, R+W e R+E | `Throw`, `ClinchKnees`, `Finish` | As três saídas partem da pegada. O segundo evento de R+W continua o clipe sem reiniciá-lo. |

O movimento permanece no lugar, com a raiz fixa. A simulação determina deslocamento, alvos, dano e recargas. No treino, o som, os números de dano e o recuo do saco seguem o contato animado. No Q quente e no R+Q, a posição exibida pelo saco pode ficar temporariamente atrás da posição calculada enquanto ele aguarda o impacto. A seleção, o anel e a barra acompanham a posição exibida. Em distâncias maiores que o alcance físico do modelo, o jogo mantém o efeito de alcance do autoataque. O combate continua exclusivo do treino local.

## Deslocamento

Abra o [comparativo da passada](evidence/estudo_passada/Estudo.html) em um navegador com o [vídeo](evidence/estudo_passada/Tigre-na-Brasa-Estudo-de-Passada.mp4) na mesma pasta. A gravação compara a versão anterior à proposta incorporada ao jogo. Os [dados do estudo](evidence/estudo_passada/estudo.json) registram o percurso, o apoio e as alturas dos punhos na Unity.

Na caminhada livre (`Run`), o Tigre anda de peito aberto. A mão esquerda volta às costelas e a direita passa pelo quadril, com os dedos mais soltos. O quadril inicia a transferência de peso. Os ombros giram em sentido oposto e mudam de direção antes dos punhos. O olhar se mantém à frente e a ponta do rabo de cavalo acompanha o tronco.

A [aproximação](https://lol.dyn.riotcdn.net/x/videos/champion-abilities/0875/ability_0875_P1.mp4) e a [aceleração do Q](https://lol.dyn.riotcdn.net/x/videos/champion-abilities/0875/ability_0875_Q1.mp4) de Sett serviram de referência para a alternância dos braços e a inclinação do tronco. As curvas do Tigre são próprias. Em um [estudo em esteira](https://grants.hhp.uh.edu/arellano/docs/J%20Exp%20Biol%202014%20Arellano.pdf), restringir o movimento dos braços aumentou a rotação dos ombros e da pelve. A escolha da altura da guarda veio dos testes visuais no jogo.

O quadro 48 de cada ciclo repete o primeiro. O calcanhar esquerdo toca o chão no quadro 0, o direito no 24. Na caminhada livre e na guarda móvel, há dois quadros de apoio duplo a cada troca de pé. Na velocidade base de 4,8 unidades/s, cada passo cobre 1,92 unidade. São 150 passos por minuto. Se mudar a escala ou o comprimento do passo, confira `MotionRig.stride`, `RunClipSpeed` e a importação em `Tigre.fbx.meta` juntos.

| Tempo andando em duelo, sem impulso de W | Postura |
|---|---|
| 0 a 0,2 s | As duas mãos protegem o rosto durante o primeiro apoio. |
| 0,2 a 0,5 s | A máscara `UpperBody` reduz a contribuição da guarda fechada. O braço direito ganha espaço para acompanhar o passo. |
| 0,5 a 1,5 s | Em `GuardMove`, a mão esquerda continua alta e o tronco permanece de lado. |
| 1,5 a 2 s | O peso de `GuardMove` passa gradualmente para `Run`. |

O impulso de W usa `Rush`. O tronco se inclina, os braços alternam livremente após o gesto do W e o pé de trás deixa o chão antes do próximo apoio. O peso da corrida acompanha o bônus de velocidade entre 2% e 18% acima da base. A cadência continua acompanhando a velocidade real mesmo acima desse intervalo.

Mudar de direção ou repetir a ordem de movimento sem parar mantém a contagem. Parar e voltar a andar em combate reinicia o intervalo. Um novo golpe acertado ou recebido também renova a guarda, que sobe em até 0,2 s (`GuardRaise`). Fora de combate, a passada normal começa de imediato.

No treino, ao iniciar uma perseguição a partir da guarda, o cliente escolhe a fase inicial pela distância até o alcance do alvo. Nos últimos 0,2 s da aproximação direta, a máscara `UpperBody` traz os braços de volta à guarda. O ciclo para de avançar assim que o deslocamento cessa. A transição para a guarda leva 0,15 s. Durante a mistura de poses, `SupportLeg` flexiona o joelho quando algum ponto da sola cruza o piso. Os 11 pontos de cada tênis estão no espaço local dos ossos do FBX. Se trocar o calçado ou o rig, revise esses pontos e os pesos das duas extremidades do antepé.

Os [testes de reprodução](../../game/Assets/NntMoba/Tests/PlayMode/TigreTests.cs) verificam os apoios, a altura das mãos antes do jab, a abertura da guarda e a retomada após uma parada a 30 e 60 Hz. A comparação dos quadros 57, 105 e 153 usa a mesma fase do passo para distinguir a descida da guarda do balanço natural dos braços. O teste de W mede a inclinação do tronco, a elevação dos pés e o retorno à caminhada.

## Q • Teep

A perna sobe dobrada e só começa a empurrar depois de alcançar a altura de contato. A trajetória no [rig](tigre_motion.py) usa o antepé do tênis direito como ponto de controle. A posição do tornozelo é calculada a partir da sola. Isso permite que o pé fique quase vertical enquanto o quadril avança.

| Quadros do clipe a 60 Hz | Movimento |
|---|---|
| 0 a 12 | O peso passa para a esquerda. A cabeça recua e o joelho direito sobe. |
| 13 a 16 | A sola vira para a frente, com os dedos para cima. |
| 16 a 23 | O quadril avança e a perna se estende em linha reta. A mão esquerda continua na guarda. |
| 23 a 26 | A extensão se sustenta por mais três quadros. |
| 27 a 46 | O joelho volta a dobrar antes de o pé descer. O tronco retorna à guarda. |

Em uma captura lateral da Unity a 120 Hz, a inclinação máxima para trás da linha entre `Hips` e `Neck` passou de 9,7° para 33,9°. A cabeça recuou 30,7 cm e a pelve avançou 24,2 cm entre os quadros 12 e 23. Nos últimos 36 cm de avanço, a variação de altura do antepé caiu de 66,1 cm para 1,5 cm. Para comparar o mesmo trecho nas duas versões, a medição começa 36 cm antes do alcance máximo de cada uma, com interpolação linear da amostra inicial.

No treino, [FighterView](../../game/Assets/NntMoba/Client/FighterView.cs) calcula o contato visível entre os quadros 15 e 20 conforme a distância até o saco. A três unidades de distância, o contato acontece no quadro 18. O saco absorve a pressão até o quadro 23. O Q frio inclina o saco com a base fixa. O Q quente primeiro acompanha o pé e depois segue o deslocamento calculado pela simulação. Em alvos distantes, a área da habilidade continua além do alcance físico da perna.

Se o jogador apertar Q entre o jab e o direto, o segundo soco ainda pode ser confirmado pela simulação. Nesse caso, a camada de animação do tronco termina o direto abreviado enquanto a perna sobe. A animação do Q continua no mesmo quadro.

## Medidas de revisão

A tabela compara as animações anteriores ao passe anatômico com as atuais, usando as mesmas ordens e o mesmo enquadramento na arena. As capturas de comparação amostram a cena a 120 Hz. O giro é a amplitude da orientação horizontal do osso do antepé. O deslocamento é a maior distância horizontal desde a posição inicial do centro de quatro vértices da sola junto à articulação dos dedos. A elevação usa a variação da altura da região traseira da sola. As distâncias estão na escala local do modelo de 1,90 m.

| Movimento e apoio | Giro anterior → atual | Elevação do calcanhar anterior → atual | Giro da pelve anterior → atual |
|---|---:|---:|---:|
| Direto, direito | 39° → 49° | 6,6 → 13,1 cm | 40° → 54° |
| Chute baixo, esquerdo | 0° → 91° | 0,1 → 14,2 cm | 35° → 88° |
| Joelhada, esquerdo | 0° → 31° | 0,1 → 13,1 cm | 34° → 58° |
| Teep, esquerdo | 0° → 12° | 0,1 → 7,3 cm | 34° → 32° |
| Cotovelada, direito | 13° → 58° | 3,6 → 15,9 cm | 41° → 69° |

No direto, o centro dos vértices de apoio se deslocou **182,2 mm antes e 5,9 mm depois**. Na cotovelada, passou de **69,8 para 9,5 mm**. Na tomada de autoataque frio, os picos de velocidade da rotação da pelve, da linha dos ombros e do avanço do punho ocorreram nas amostras 79, 86 e 88, respectivamente.

Os [testes de Play Mode](../../game/Assets/NntMoba/Tests/PlayMode/TigreTests.cs) cobrem o pivô, o avanço da pelve antes dos ombros, a diferença entre os chutes, a trajetória da sola no Teep, o tempo de recuo do saco em diferentes distâncias e taxas de quadros, o Q entre os socos, a aterrissagem, a movimentação no clinche e as duas joelhadas. Os controles de regressão usam os ossos e, na saída do R+W, também a malha deformada do tênis.
