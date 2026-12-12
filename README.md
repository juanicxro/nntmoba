# nntmoba

MOBA em desenvolvimento para Windows, Linux, macOS, Android e iOS. O primeiro
protótipo vai conectar dois jogadores em rede local a um servidor dedicado
Linux. Cada jogador controlará um marcador na mesma arena usando mouse ou toque.

## Estado do projeto

O projeto em `game/` usa Unity 6.3 LTS com URP. A cena inicial contém uma
arena de 16 × 8 unidades com duas entradas e uma câmera ortográfica a 60°.
O [plano de desenvolvimento](PLANO.md) descreve as próximas entregas.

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
   alterne entre 1920 × 1080 e 2400 × 1080. Confira os quatro cantos do piso,
   o centro e as duas entradas circulares, uma turquesa e outra coral.
   Verifique se não há erros no Console.
4. Clique com o botão esquerdo ou toque no piso. O marcador deve partir
   da entrada turquesa e parar no destino. Um clique fora da arena durante
   o trajeto deve manter o destino anterior.
5. Saia do Play Mode, feche o editor e execute `git status --short` na raiz.
   O resultado esperado é uma cópia limpa.

Para preparar os builds Linux no Windows, inclua os módulos **Linux Build
Support (Mono)** e **Linux Dedicated Server Build Support** no editor.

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
diferentes. O primeiro jogador ocupa o círculo turquesa e o segundo, o coral.
Cada tela deve mostrar os mesmos dois marcadores. Um terceiro cliente é
recusado enquanto a arena estiver cheia. Feche o primeiro cliente, espere
o servidor registrar a saída e abra-o novamente. Apenas o marcador turquesa
deve desaparecer e voltar. O marcador coral permanece na arena.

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

## Validar Windows com o servidor Linux

1. Gere os dois builds acima a partir do mesmo commit. Registre a saída de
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

## Integração contínua

O [workflow de testes](.github/workflows/tests.yml) verifica cada PR.
O job `simulation` usa o SDK .NET 10 para executar os testes da lógica em C#
e publica `simulation.trx`. Para reproduzir na raiz do repositório, execute
`dotnet test tests/Simulation.Tests`.

O job `editmode` executa o projeto completo no Unity e publica o XML do
Test Runner. A imagem do editor está fixada por versão e digest no workflow.
Ao atualizar o editor, atualize também essa referência.

Para ativar o Unity no GitHub, siga a [documentação de ativação do GameCI](https://game.ci/docs/github/activation/).
Em **Settings → Secrets and variables → Actions**, configure `UNITY_EMAIL` e
`UNITY_PASSWORD` da conta de CI, mais **uma** opção de licença compatível:

- `UNITY_LICENSE` com o conteúdo do arquivo de licença Personal.
- `UNITY_SERIAL` com o serial da licença profissional.

Mantenha esses valores fora do Git, dos logs e dos comentários de PR.
Sem os segredos, a etapa de ativação falha antes do download do editor.
Em PRs de forks, apenas `simulation` roda. Para validar o EditMode de uma
contribuição externa, revise o código antes de levá-lo a uma branch interna.

Para verificar a propagação de falhas, crie uma PR de teste com uma asserção
deliberadamente incorreta em `MarkerStateTests.cs`. Confirme a falha de
ambos os jobs e baixe os relatórios em **Actions → Summary → Artifacts**.
Restaure a asserção e confira se os dois jobs passam no commit corrigido.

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
