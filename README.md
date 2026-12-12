# nntmoba

**O foco atual é o cliente Windows.** O protótipo conecta dois jogadores a um
servidor dedicado Linux. Clique no piso para mover seu personagem. O servidor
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
   alterne entre 1920 × 1080 e 2400 × 1080. Confira o aventureiro na base azul.
   Pressione **F2** para conferir os quatro cantos do piso,
   as bases azul e vermelha, as duas rotas claras e o centro roxo.
   Verifique se não há erros no Console.
4. Clique com o botão esquerdo no piso. Saia da base azul, passe pela rota
   superior e clique no centro roxo. O marcador deve contornar as paredes.
   Se o raio atingir um colisor ou terminar fora do mapa, o destino anterior
   é mantido. O topo visual de torres e paredes ultrapassa o colisor original.
   Um clique nessa parte pode selecionar o chão caminhável atrás da estrutura.
5. Saia do Play Mode, feche o editor e execute `git status --short` na raiz.
   O resultado esperado é uma cópia limpa.

Para preparar os builds Linux no Windows, inclua os módulos **Linux Build
Support (Mono)** e **Linux Dedicated Server Build Support** no editor.

## Câmera no Windows

| Controle | Ação |
|---|---|
| Clique esquerdo | Move o personagem até o ponto escolhido no chão. |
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

Com a velocidade de 4 unidades/s, a linha central da rota fica a 5 s do
centro do recurso mais próximo. Da base até o ponto da rota em frente à
torre externa são cerca de 14,4 s seguindo os nós. Para medir o tempo de
rota, clique primeiro na curva. Um clique direto pode cortar pela selva.

Paredes, limites, torres e núcleos usam `BoxCollider` sólido na camada
`MapObstacle`. Use `ArenaFloor.ObstacleMask` nas consultas de física. A
simulação usa os mesmos retângulos, com folga para o raio do marcador.
Após qualquer mudança, rode `ArenaLayoutTests` e `ArenaSceneTests` para
validar tempos, simetria, passagens e colisores. Torres, núcleos e objetivos
são apenas referências espaciais.

## Ajustar o visual da arena

Em `ArenaGreybox.cs`, `PlayerHeight` vale 4 unidades antes de `Arena.Scale`.
O aventureiro mede 5,2 cabeças, incluindo barba e cabelo. `TowerHeight` e
`WallHeight` valem respectivamente 1,92 e 0,76 vezes a altura do personagem.
Cada torre tem 7,68 unidades de altura e base octogonal de 4 unidades
entre faces opostas. Essas medidas afetam as malhas. As posições e os volumes de
colisão continuam vindo de `Arena.Blocks`, inclusive a altura usada pelos raios.

| Elemento | Onde ajustar |
|---|---|
| Terra e grama | `ArenaTerrain.hlsl` suaviza a borda pela distância aos segmentos das rotas. O limite atual é de 32 segmentos nas duas rotas somadas. |
| Paredes | `ArenaRuins.cs` define o talude e os cortes dos cantos. `ArenaFloor.cs` calcula a sombra de contato das estruturas ao carregar. |
| Estruturas e objetivos | `ArenaMonuments.cs` modela as peças. `ArenaGlow.shader` limita o brilho volumétrico à parte visível de cada cristal. |
| Aventureiro e seleção | `ArenaTraveller.cs` modela o personagem. `LocalMarker.cs` posiciona o anel sem alterar o ponto de referência da simulação. |
| Luz e atmosfera | `SampleScene.unity` define o sol a 68°, a luz ambiente e a névoa. Em `Assets/Settings/`, `PC_RPAsset` controla o alcance das sombras, `PC_Renderer` controla o SSAO e `SampleSceneProfile` controla o Bloom. |

Para verificar no Windows, caminhe da base até uma torre e observe a sombra
acompanhar os pés para baixo e à direita. Use **Y** para conferir os cantos
das ruínas e as quatro plataformas douradas. Com **F2**, confira se as
sombras continuam visíveis no extremo oposto da arena.

## Assemblies e testes

O código em `game/Assets/NntMoba/` separa a simulação em C# puro das
responsabilidades do servidor e do cliente. O servidor associa cada conexão
a um marcador. O cliente converte as coordenadas XZ da arena em posições 3D.
Ambos dependem de `NntMoba.Simulation` e podem ser compilados separadamente.

No editor, abra **Window → General → Test Runner** e execute **EditMode → Run All**.
Os testes em `Tests/EditMode/` não precisam de uma cena aberta nem de conexão de rede.
Em **PlayMode → Run All**, os testes de ponteiro simulam mouse e touchscreen
com e sem uma interface sobre o piso.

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
