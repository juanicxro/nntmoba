# nntmoba

MOBA em desenvolvimento para Windows, Linux, macOS, Android e iOS. O primeiro
protótipo vai conectar dois jogadores em rede local a um servidor dedicado
Linux. Cada jogador controlará um marcador na mesma arena usando mouse ou toque.

## Estado do projeto

O projeto em `game/` usa Unity 6.3 LTS com URP. A cena inicial contém câmera,
iluminação e perfis gráficos para desktop e mobile. A arena e a conexão entre
jogadores estão previstas no [plano de desenvolvimento](PLANO.md).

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
3. Abra `Assets/Scenes/SampleScene.unity`, entre em Play Mode e confira se
   a câmera exibe o céu sem erros no Console.
4. Saia do Play Mode, feche o editor e execute `git status --short` na raiz.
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

## Integração contínua

O [workflow de testes](.github/workflows/tests.yml) verifica PRs para `main`.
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
