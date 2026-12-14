# nntmoba

**O foco atual é o cliente Windows.** Abra o jogo sem parâmetros para
[treinar com o Tigre na Brasa](#treinar-com-o-tigre-na-brasa) ou use **F7** para
[assumir o Nascimento](#treinar-com-o-nascimento). Em rede, o
protótipo conecta dois jogadores a um servidor dedicado Linux. O servidor
valida o destino e envia as posições aos dois clientes.

## Estado do projeto

O projeto em `game/` usa Unity 6.3 LTS com URP. A cena inicial contém uma
arena horizontal de 144 × 88 unidades. A câmera acompanha o personagem em
perspectiva, com inclinação de 56°, rotação horizontal de 8° e campo de visão
vertical de 27°. O corpo ocupa cerca de 9,2% da altura da tela no zoom padrão.
Para testar o jogo, siga o [roteiro para Windows com o servidor Linux](#validar-windows-com-o-servidor-linux).
O cliente Linux também foi testado em partida com Windows. macOS, iOS e
Android estão no [backlog](PLANO.md#backlog-de-plataformas).

## Preparar uma cópia local

Com Git e Git LFS instalados, execute em um terminal:

```sh
git clone https://github.com/juanicxro/nntmoba.git
cd nntmoba
git lfs install --local
git lfs pull
git status --short
```

Em uma cópia limpa, o último comando não exibe arquivos.

## Abrir a cena inicial

1. Instale o [Unity 6000.3.30f1](https://unity.com/releases/editor/whats-new/6000.3.30f1)
   e ative uma licença no computador. A revisão exata fica em
   [ProjectVersion.txt](game/ProjectSettings/ProjectVersion.txt).
2. No Unity Hub, abra a pasta `game/` e aguarde a importação dos pacotes.
3. Abra `Assets/Scenes/SampleScene.unity` e entre em Play Mode. Na janela Game,
   alterne entre 1920 × 1080 e 2400 × 1080. Confira o Tigre na Brasa na base azul.
   Pressione **F2** para conferir os quatro cantos do piso,
   as bases azul e vermelha, as duas rotas claras e o centro roxo.
   Verifique se não há erros no Console.
4. Clique com o botão direito no piso. Saia da base azul, passe pela rota
   superior e clique no centro roxo. O marcador deve contornar as paredes.
   Se o raio atingir um colisor ou terminar fora do mapa, o destino anterior
   é mantido. O topo visual de torres e paredes ultrapassa o colisor original.
   Um clique nessa parte pode selecionar o chão caminhável atrás da estrutura.
5. Saia do Play Mode, feche o editor e execute `git status --short` na raiz.
   O resultado esperado é uma cópia limpa.

Para preparar os builds Linux no Windows, inclua os módulos **Linux Build
Support (Mono)** e **Linux Dedicated Server Build Support** no editor.

## Treinar com o Nascimento

No treino local, **F7** ou o nome do outro campeão no canto superior esquerdo
troca de personagem e reinicia os três alvos. Para entrar direto com o
Nascimento no Windows, a partir da raiz do repositório, execute

```powershell
.\game\Builds\Windows\nntmoba.exe -champion nascimento
```

Mire no chão aos pés do boneco **02**. Lance **W**, segure **Q** por um
segundo e solte. O feixe detona a zona, enraíza os alvos por 1,1 s e os
expõe por 4 s. O anel vermelho indica armadura reduzida em 15%.

| Tecla | Humano | Worgen |
|---|---|---|
| Botão direito ou A | Ataca à distância. | Causa 30% a mais de dano base em corpo a corpo. Com lampejos, cruza o alvo, cura e recupera 1 s da recarga do W por acerto. |
| Q | Carrega por até 1 s. Durante a carga, o botão direito move a 80% da velocidade. O disparo atravessa tropas e para no primeiro campeão ou obstáculo. | Avança e corta em arco. Consome a marca para causar dano extra e reduzir a cura por 3 s. |
| W | Posiciona uma brecha por 3,5 s. Revela os alvos e reduz em 30% a velocidade na área. | Gira imediatamente. Recebe dois lampejos por campeão ou boneco e um por tropa ou monstro, até três por 4 s. |
| E | Avança como Worgen. O contato com um alvo exposto concede um lampejo. | Rola de volta à forma humana e ganha 25% de velocidade por 1 s ao sair. |
| R | Anuncia o avanço com um rugido de 0,45 s e vira Worgen. | Avança de imediato. Em ambas as formas, arrasta o grupo e finaliza com dano baseado na vida perdida. |

Depois de **W + Q**, use **E → W** e ataque o alvo com o botão direito.
Observe o zigue-zague. Use **S** para parar, mire o **R** e finalize com
**Q**. O Worgen corre mais ao perseguir um inimigo exposto ou abaixo de 45%
de vida. **Q e W** têm recargas próprias por forma. O **E** compartilha 5 s
e o **R** também tem recarga única.

Os [controles do PC](#controles-no-pc) valem para as duas formas. O Q humano
dispara ao soltar ou clicar com o botão esquerdo em Quick Cast e On Release.
No modo Normal, soltar fixa a potência até confirmar com o botão esquerdo.
**Esc** ou **S** cancela sem gastar a habilidade. O W do Worgen sempre é instantâneo.

**F1** mostra a ajuda. **F3** tira vida do jogador, **F4** tenta curar
250 de vida de cada alvo para conferir Feridas, **F5** libera todas as
recargas e **F6** alterna o atirador. **F8** simula a ocultação do alvo
01 para testar a revelação do W. A arena ainda não contém moitas funcionais.

A [demonstração do combo](tools/unity/evidence/nascimento/Nascimento.mp4)
mostra o treino no cliente Windows em 1440 × 810 a 60 quadros por segundo.
A gravação é silenciosa e usa entradas simuladas de mouse e teclado.

O [ajuste do kit](game/Assets/NntMoba/Simulation/NascimentoConfig.cs) inclui
os valores provisórios de dano, alcance e recarga e a armadura dos alvos.
Os [modelos de origem](assets/characters/nascimento/) usam um rig por forma.
Para atualizar os FBX e os mapas de material, execute
`blender -b --factory-startup --python-exit-code 1 -P tools/unity/export_nascimento.py`
com o editor fechado. No Unity, use **NNT MOBA → Nascimento → Rebuild avatar**.
Esse passo só é necessário ao alterar os modelos.

## Treinar com o Tigre na Brasa

Inicie o cliente Windows sem parâmetros de rede ou use Play na cena inicial.
No treino local, o Tigre alterna entre guarda, caminhada e golpes. A partir
de 50 de Lombra, as listras e a brasa acendem. Em rede, os clientes exibem
o mesmo modelo em guarda ou andando, conforme os dados de movimento do
servidor. O combate e a Lombra continuam exclusivos do treino.

### Controles no PC

| Controle | Ação no treino |
|---|---|
| Botão direito (RMB) | Clique no piso para andar ou em um alvo para persegui-lo e atacar. Segure a partir do piso para seguir o cursor. |
| A + botão esquerdo (LMB) | Mostra o alcance do ataque e confirma o A-Move. Em modo instantâneo, basta apertar A. |
| S | Interrompe movimento, busca de alvo, ataque básico e mira. |
| RMB ou Esc durante uma mira | Cancela a mira. Soltar a tecla depois disso é seguro. |
| Esc sem mira | Abre ou fecha **Controles**. Também é possível clicar em **Controles** no canto superior esquerdo. A simulação continua com o painel aberto. |

O marcador ciano indica movimento. Uma ordem de ataque aparece em vermelho.
O A-Move sobre um dummy persegue aquele alvo. No piso, considera os inimigos
visíveis dentro do alcance básico. Prioriza o mais próximo do clique até um
alcance básico ao redor dele. Se todos estiverem longe do clique, prefere o
mais próximo do lutador. Sem candidatos, anda até o destino e para no primeiro
inimigo que entrar no alcance.

Em **Controles**, a linha global aplica a escolha aos quatro slots e substitui
as escolhas individuais. Para misturar modos, ajuste cada linha em seguida.
As letras sob os ícones do HUD identificam o modo efetivo de cada golpe.

| Letra | Modo | Como lançar |
|---|---|---|
| N | Normal | Pressione a tecla, mire e confirme com o botão esquerdo. |
| Q | Quick Cast (padrão) | Pressione a tecla com o cursor na direção desejada. |
| R | On Release | Segure para mirar e solte a tecla para lançar. |

**W** sempre dispara ao pressionar. No clínche, **E** também é instantâneo
e **Q** segue o modo do slot, com a seta partindo do alvo. Trocar de habilidade
substitui a mira. A perda de foco, o atordoamento e a troca de kit desarmam
confirmações pendentes. Uma habilidade confirmada nos últimos 100 ms da
recarga guarda o ponto escolhido até ficar disponível.

As preferências ficam em `PlayerPrefs` na chave `NntMoba.Controls.v1`.
O modo de A-Move inicial é **A + clique esquerdo**. Para testar, mire no chão
à esquerda do **02**. Em seguida, dê uma ordem direta no **03** para trocar o
alvo e clique com o botão direito no piso para interromper a sequência.

### Ataques e habilidades

Os dois socos contam como uma ação. A próxima ação é um
Low Kick. Com pelo menos 50 de Lombra ela passa a ser uma joelhada que
consome 15 pontos. O mini-stun dura 0,4 s e tem imunidade de 2,5 s por alvo.

| Tecla | Abaixo de 50 | Com 50 ou mais |
|---|---|---|
| Q · Teep | Acerta o primeiro alvo na faixa e gera 12. | Empurra até o primeiro contato. Parede atordoa por 1,2 s. Colisão entre alvos atordoa ambos por 0,9 s. |
| W · Trago | Gera 30 em 0,5 s. | Gasta toda a barra, cura 4,5 de vida por ponto em 2,5 s e reduz o dano em 28% durante a cura. |
| E · Cotovelada | Atinge o triângulo e gera 12 por ação. | Aumenta o dano e aplica lentidão de 99% que decai em 1 s. Ambas as versões podem causar crítico. |
| R · Tiger Knee | Avança até o primeiro alvo ou obstáculo. | Acrescenta 14% da vida máxima do lutador ao dano de entrada. |

Mire no chão com o mouse. Q, E e R aprimorados
gastam 25 na ativação, inclusive se errarem. Ambas as versões de W concedem
35% de velocidade extra que decai em 1,75 s. Após 3,5 s sem combate, o lutador
converte 30 pontos de Lombra por segundo em cura, com bônus pela vida perdida.

Ao acertar R, o lutador e o alvo ficam intangíveis. Escolha **um** golpe
em até **1,5 s**, mesmo que a tecla esteja em recarga no kit normal.

- **Q · Projeção** arremessa o alvo na direção da seta. O impacto atordoa por 0,9 s.
- **W · Joelhadas** aplica dois impactos, recupera 55 de Lombra e concede 200 de escudo por 2 s.
- **E · Misericórdia** acrescenta 45% da vida perdida pelo alvo ao dano do finalizador.

Sem escolha ocorre um empurrão curto. Os alvos voltam à posição inicial com
vida cheia após 5 s de recuperação. O lutador conserva pelo menos 1 de vida
durante o treino.

### Atalhos e roteiro de teste

| Tecla | Ação |
|---|---|
| F1 | Abre ou recolhe a ajuda do treino. |
| F3 | Aplica dano equivalente a 40% da vida máxima, sujeito ao escudo, à defesa e à imunidade. |
| F4 | Alterna a Lombra entre 0, 50 e 100. |
| F5 | Zera as quatro recargas. A imunidade do alvo à joelhada permanece. |
| F6 | Liga ou desliga os disparos periódicos do alvo mais próximo. Enquanto ligado, o atirador fica com a recuperação suspensa. |

1. Da base azul, pressione **F4** e depois **Q** mirando nos pés do alvo **01**. Ele deve bater no barranco. Repita com o alvo **02** para empurrá-lo contra o **03**.
2. Ande para o lado esquerdo da dupla na rota inferior. Mire entre **02** e **03** com **E**. Os dois podem receber críticos independentes.
3. Use **F3**, **F4** até ficar dourado e **W**. Compare os disparos de **F6** antes e durante a defesa. Desligue F6 para testar a cura passiva.
4. Mire no **01** e use **R**. Experimente cada saída e a expiração. Use **F5** entre as tentativas.

Para ajustar o campeão, edite [MuayThaiFighterConfig.cs](game/Assets/NntMoba/Simulation/MuayThaiFighterConfig.cs).
O arquivo reúne atributos, alcances, custos, tempos, danos, ganhos e posições de treino.
Os deslocamentos testam o segmento inteiro contra as mesmas formas de
`MapObstacle` usadas pelo caminho de movimento. Os dummies usam círculos no
plano do chão para contato com outros alvos e não alteram os 58 sólidos do mapa.

## Câmera no Windows

| Controle | Ação |
|---|---|
| Clique direito | Move o personagem até o ponto escolhido no chão. |
| Y | Alterna entre o acompanhamento suave e a câmera livre. |
| Espaço | Volta ao personagem imediatamente. Segure para acompanhá-lo mesmo em modo livre. |
| Bordas da janela | Na câmera livre, posicione o mouse a até 16 pixels da borda para deslocar a visão. |
| Botão do meio | Na câmera livre, segure e arraste o chão. |
| Roda do mouse | Aproxima ou afasta a câmera entre as distâncias 60 e 88. |
| `[` e `]` | Diminuem ou aumentam a inclinação em passos de 1° entre 55° e 58°. |
| F2 | Mostra a arena inteira em projeção ortográfica a 60°. Pressione novamente para recuperar a visão anterior. |

O canto superior direito mostra o modo, o zoom e a inclinação real da câmera.
O foco permanece dentro da arena. Perto das bordas, a faixa escura além
da mureta é apenas um fundo visual e rejeita cliques. Uma silhueta da cor do
time destaca a parte do personagem local coberta por uma torre ou parede.
O Espaço também sai do panorama. Os ajustes de teste duram até fechar o jogo.

Para mudar os padrões, edite [ArenaFraming.cs](game/Assets/NntMoba/Client/ArenaFraming.cs).
`Zoom` é a distância até o centro do personagem ao longo do eixo da câmera, em unidades do
mapa antes de aplicar `Arena.Scale`. O padrão é 74. Valores menores aproximam
a visão. `Fov` controla o campo vertical em graus. Ajuste `Pitch`, `Yaw`,
`FollowSmoothness` (segundos) e `PanSpeed` (unidades por segundo) no mesmo arquivo.

A câmera conserva o eixo horizontal do mapa no panorama. Durante o jogo,
`ArenaProjection.hlsl` alinha cada coluna vertical à projeção de seu pé em
X. A correção visual vale acima do piso e mantém as coordenadas do solo.
O clique continua usando `ScreenPointToRay` e os colisores originais.
Para inspecionar uma torre elevada, use a imagem renderizada. A projeção
bruta via `WorldToScreenPoint` independe da correção aplicada pelo shader.

## Ajustar o mapa

Edite [Arena.cs](game/Assets/NntMoba/Simulation/Arena.cs) e entre novamente
em Play Mode. O componente `ArenaFloor` monta o mapa na `SampleScene` ao
iniciar. Para testar em rede, compile cliente e servidor com o mesmo mapa.

| Ajuste | Onde editar |
|---|---|
| Escala e dimensões | `Scale` multiplica o desenho em XZ. `Width` e `Depth` definem os limites. |
| Bases e torres | `SpawnX`, `CoreX`, `InnerX`, `OuterX` e `TowerZ`. As torres internas têm seis aletas de metal e as externas têm três. |
| Rotas | `LaneWidth`, `LaneZ`, `BendX` e os nós em `Lane()`. O piso usa os mesmos pontos que as futuras ondas poderão percorrer em ambos os sentidos. |
| Objetivos | `ResourceX`, `ResourceZ` e `ResourceRadius` definem as quatro zonas âmbar. `Neutral` e `NeutralRadius` definem a reserva central. |
| Corredores | Em `BuildBlocks()`, cada chamada a `Wall(x0, z0, x1, z1)` descreve um retângulo no quadrante superior direito e gera os espelhos nos demais. |

O treino e o servidor usam a velocidade base de **4,8 unidades/s**, definida em
[MarkerState.MovementSpeed](game/Assets/NntMoba/Simulation/MarkerState.cs).
Sem o bônus do W, o percurso da linha central da rota ao centro do recurso
mais próximo leva cerca de 4,2 s. Da base até o ponto da rota em frente à
torre externa são cerca de 12 s seguindo os nós. Para medir o tempo de
rota, clique primeiro na curva. Um clique direto pode cortar pela selva.

Paredes, limites, torres e núcleos usam `BoxCollider` sólido na camada
`MapObstacle`. Use `ArenaFloor.ObstacleMask` nas consultas de física. A
simulação usa os mesmos retângulos, com folga para o raio do marcador.
Após qualquer mudança, rode `ArenaLayoutTests` e `ArenaSceneTests` para
validar tempos, simetria, passagens e colisores. Torres, núcleos e objetivos
são apenas referências espaciais.

## Ajustar o visual da arena

Em `ArenaGreybox.cs`, `PlayerHeight` vale 4 unidades antes de `Arena.Scale`.
O modelo de 1,90 m usa essa altura de referência e flexiona os joelhos na guarda. `TowerHeight` e
`WallHeight` valem respectivamente 1,92 e 0,76 vezes a altura do personagem.
Cada torre tem 7,68 unidades de altura e base octogonal de 4 unidades
entre faces opostas. Essas medidas afetam as malhas. As posições e os volumes de
colisão continuam vindo de `Arena.Blocks`, inclusive a altura usada pelos raios.

| Elemento | Onde ajustar |
|---|---|
| Terra e grama | `ArenaTerrain.hlsl` suaviza a borda pela distância aos segmentos das rotas. O limite atual é de 32 segmentos nas duas rotas somadas. |
| Paredes | `ArenaRuins.cs` define o talude e os cortes dos cantos. `ArenaFloor.cs` calcula a sombra de contato das estruturas ao carregar. |
| Estruturas e objetivos | `ArenaMonuments.cs` modela as peças. `ArenaGlow.shader` limita o brilho volumétrico à parte visível de cada cristal. |
| Lutador e seleção | [Tigre.prefab](game/Assets/NntMoba/Client/Tigre/Tigre.prefab) reúne o modelo, os clipes e a máscara do tronco. `LocalMarker.cs` posiciona o corpo e o anel com o mesmo pivô da simulação. |
| Luz e atmosfera | `SampleScene.unity` define o sol a 68°, a luz ambiente e a névoa. Em `Assets/Settings/`, `PC_RPAsset` controla o alcance das sombras, `PC_Renderer` controla o SSAO e `SampleSceneProfile` controla o Bloom. |

Para verificar no Windows, caminhe da base até uma torre e observe a sombra
acompanhar os pés para baixo e à direita. Use **Y** para conferir os cantos
das ruínas e as quatro plataformas douradas. Com **F2**, confira se as
sombras continuam visíveis no extremo oposto da arena.

### Atualizar o modelo do Tigre

A Unity importa o FBX e os quatro mapas de [Client/Tigre](game/Assets/NntMoba/Client/Tigre/)
diretamente. Para regenerá-los depois de editar o [GLB](assets/characters/tigre_na_brasa/tigre_na_brasa.glb),
execute na raiz do repositório com o Blender 5.3.1 e os scripts de rig disponíveis.

```sh
blender -b --factory-startup --python-exit-code 1 --python tools/unity/export_tigre.py
```

Conserve os arquivos `.meta` para manter os vínculos do prefab. O conversor
reutiliza a malha, os pesos e os mapas do GLB. Na cópia de jogo, gera 15
clipes a 60 Hz com as poses e os apoios de [tigre_motion.py](tools/unity/tigre_motion.py).
As [notas de animação](tools/unity/MOVIMENTO.md) descrevem as referências
de movimento, os pontos de contato e os testes.

Para conferir o modelo e as provas de produção, rode
`python -B tools/blender/tigre_na_brasa/look_verify.py --decode` com NumPy,
Pillow e PyAV. O [relatório da versão atual](tools/blender/tigre_na_brasa/LOOKDEV.md)
inclui o histórico da v0. Os inventários SHA-256 dependem dos bytes originais
das capturas, scripts e registros do Blender, preservados pelo Git.

No [TigreAvatar.cs](game/Assets/NntMoba/Client/Tigre/TigreAvatar.cs), o Tigre
parte da guarda alta de `Idle_Combat`. Ao se mover em duelo, solta o braço
de trás e mantém a mão da frente alta em `GuardMove`. Entre 1,5 e 2 s de
movimento contínuo, passa para a caminhada livre de `Run`. Novos cliques
mantêm a contagem. Parar e voltar a andar em combate ou trocar outro golpe
reinicia o intervalo. O impulso de W usa a corrida `Rush` e deixa os braços
livres. Os três ciclos compartilham a fase dos passos.

Na aproximação de um alvo, o Tigre levanta a guarda antes do ataque.
O quadro 10 de `AA1_JabCross` liga o jab ao direto se
a simulação confirmar o segundo golpe. O R usa `FlyingKnee` antes do clinche.
O R+W usa uma sequência contínua em `ClinchKnees`. A máscara `UpperBody`
permite usar W em movimento. O anel, a câmera e as colisões do lutador
continuam na posição calculada pela simulação.

## Assemblies e testes

O código em `game/Assets/NntMoba/` separa a simulação em C# puro das
responsabilidades do servidor e do cliente. O servidor associa cada conexão
a um marcador. O cliente converte as coordenadas XZ da arena em posições 3D.
Ambos dependem de `NntMoba.Simulation` e podem ser compilados separadamente.

No editor, abra **Window → General → Test Runner** e execute **EditMode → Run All**.
Os testes em `Tests/EditMode/` não precisam de uma cena aberta nem de conexão de rede.
Em **PlayMode → Run All**, os testes simulam mouse, teclado e os eventos de
toque existentes, com e sem interface sobre o piso. Eles também exercitam
o painel, as três formas de conjuração, o A-Move e as transições do clínche.

## Testar conexão direta

O projeto usa [FishNet 4.7.5](https://github.com/FirstGearGames/FishNet/tree/feab0ac48b503dda6db6b9bdebf5161f46850825)
via Git. Deixe o Git no PATH durante a primeira importação no Unity.
No Windows, feche o editor e execute `./scripts/build.ps1 -Target Windows`
na raiz do repositório. Para testar uma conexão local, abra dois terminais:

```powershell
# Terminal 1
./game/Builds/Windows/nntmoba.exe -batchmode -nographics -mobaServer -mobaPort 7777 -logFile server.log

# Terminal 2
./game/Builds/Windows/nntmoba.exe -mobaConnect 127.0.0.1 -mobaPort 7777 -logFile client.log
```

Confirme `Servidor: Started` no log e `Conectado` no cliente. Encerre o
servidor e aguarde `Desconectado`. Inicie outro cliente sem o servidor
para conferir `Falha de conexão` após o tempo limite do transporte.

O cliente sem argumentos abre em modo local. O servidor dedicado escuta por
padrão em `127.0.0.1:7777` (UDP). Para testar em uma rede local, use
`-mobaBind` com o IPv4 da interface do servidor e passe esse mesmo endereço
em `-mobaConnect` no cliente. Use a mesma porta nos dois processos.

### Conferir os dois jogadores

Abra duas instâncias do cliente com o mesmo endereço e arquivos de log
diferentes. A câmera do primeiro jogador acompanha o marcador da base azul
e a do segundo acompanha o da base vermelha. Pressione **F2** em cada janela
para conferir os dois marcadores juntos. Um terceiro cliente é recusado
enquanto a arena estiver cheia. Feche o primeiro cliente, espere o servidor
registrar a saída e abra-o novamente. Pressione **F2** na janela reaberta.
Apenas o marcador turquesa deve desaparecer e voltar. O marcador coral permanece na arena.

Clique em pontos diferentes nos dois clientes. Cada cliente envia apenas X e Z.
O servidor determina o jogador pela conexão, verifica os limites e avança
os marcadores a cada tick. Após a parada, compare a última linha
`[NntMoba] Repouso` nos três logs. Os IDs e as coordenadas devem coincidir
até a terceira casa decimal. O ID `-1` representa uma vaga vazia.

## Servidor dedicado Linux

No Windows, feche o editor e execute na raiz com o módulo **Linux Dedicated
Server Build Support** instalado. O script procura a versão fixada usando
a Unity CLI. Se preferir, passe o caminho de `Unity.exe` em `-Editor`.

```powershell
./scripts/build.ps1 -Target LinuxServer
```

O Unity pode regravar as configurações do player e dos perfis URP durante o build.
Confira o diff depois de compilar para separar mudanças de configuração do projeto
de valores que o editor gera para cada plataforma.

Cada execução informa o caminho do log em `game/Logs/`. Copie a pasta
`game/Builds/LinuxServer/` inteira para Linux x86_64. Dentro dela, execute:

```sh
chmod +x nntmoba.x86_64
./nntmoba.x86_64 -batchmode -nographics -mobaPort 7777 -logFile -
```

Para testar a partir do Windows com Docker Desktop em modo Linux, execute
na raiz do projeto em PowerShell:

```powershell
docker run --rm --init --publish 127.0.0.1:7777:7777/udp `
  --mount "type=bind,source=$PWD/game/Builds/LinuxServer,target=/server,readonly" `
  --workdir /server debian:bookworm-slim `
  ./nntmoba.x86_64 -batchmode -nographics -mobaBind 0.0.0.0 -mobaPort 7777 -logFile -
```

Confirme a mensagem `Servidor: Started` e inicie o cliente em outro terminal
com `-mobaConnect 127.0.0.1`. O mapeamento Docker acima limita a publicação ao
computador local. Encerre com Ctrl+C e confira o log de desligamento.

## Validar o cliente gráfico Linux

No Windows com o módulo **Linux Build Support (Mono)**, execute
`./scripts/build.ps1 -Target Linux`. Copie a pasta `game/Builds/Linux/`
completa para o Linux x86_64. Em uma sessão gráfica, entre na pasta e
execute os comandos abaixo. Ajuste o endereço se o servidor estiver em
outra máquina.

```sh
chmod +x nntmoba.x86_64
./nntmoba.x86_64 -mobaConnect 127.0.0.1 -mobaPort 7777 -logFile "$PWD/client-linux.log"
```

Confira a arena na janela e execute o [roteiro de dois jogadores](#conferir-os-dois-jogadores).
Registre o commit do build, a distribuição (`cat /etc/os-release`),
a arquitetura (`uname -m`) e o renderizador indicado no log. Após reconectar,
confira se há um único marcador para cada conexão.

## Validar Windows com o servidor Linux

1. Gere os builds `Windows` e `LinuxServer` a partir do mesmo commit. Registre a saída de
   `git rev-parse HEAD`, `[Environment]::OSVersion.Version` e `docker version`.
2. Feche os servidores de teste que já estejam usando a porta 7777.
   Inicie o servidor Linux no Docker e aguarde `Servidor: Started`.
3. Em outro terminal, abra duas janelas em sequência. Aguarde a mensagem
   `Conectado` da primeira antes de abrir a segunda.

```powershell
./game/Builds/Windows/nntmoba.exe -screen-fullscreen 0 -screen-width 960 -screen-height 540 -mobaConnect 127.0.0.1 -logFile "$PWD/game/Logs/player1.log"
./game/Builds/Windows/nntmoba.exe -screen-fullscreen 0 -screen-width 960 -screen-height 540 -mobaConnect 127.0.0.1 -logFile "$PWD/game/Logs/player2.log"
```

4. Siga [Conferir os dois jogadores](#conferir-os-dois-jogadores). Antes de
   desconectar um cliente, compare as posições finais com o terminal Linux.

```powershell
Select-String -Path game/Logs/player*.log -SimpleMatch '[NntMoba] Repouso'
```

5. Encerre os clientes e depois o servidor. Registre o resultado, incluindo
   quaisquer erros do Console. Não publique logs completos com dados locais.

## Versionar alterações do Unity

- Inclua os arquivos de `game/Assets/` e seus `.meta` na mesma alteração.
  Ao mover um asset, preserve o arquivo `.meta` para manter as referências.
- Versione `game/ProjectSettings/`, `game/Packages/manifest.json` e
  `game/Packages/packages-lock.json` para reproduzir o projeto em outra máquina.
- Salve builds em `game/Builds/`. Caches, logs e preferências locais ficam
  fora do Git.
- Use `git lfs ls-files` para conferir os binários gerenciados pelo LFS.
  Os formatos estão definidos em [.gitattributes](.gitattributes).

## Contribuir

Crie uma branch por item do [plano](PLANO.md), use Conventional Commits e
abra uma PR para `main`. Descreva como reproduzir os testes, os resultados
obtidos e as plataformas ainda pendentes.
