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
