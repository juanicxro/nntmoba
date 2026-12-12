# Plano do boilerplate do MOBA

**O cliente Windows é a prioridade atual.** O primeiro marco é conectar dois clientes
Windows ao servidor dedicado Linux, mover um marcador por jogador com o mouse
e observar a mesma partida nas duas telas. O cliente Linux continua disponível
para testes de compatibilidade.

## Preparação

- [x] **Antes da PR 01** — plano publicado no primeiro commit da `main` e remoto `origin` configurado.
- [x] **Antes da PR 02** — [Unity 6.3 LTS 6000.3.30f1](https://unity.com/releases/editor/whats-new/6000.3.30f1). O [manifesto do FishNet 4.7.5](https://github.com/FirstGearGames/FishNet/blob/4.7.5/Assets/FishNet/package.json) exige Unity 2021.3 ou superior. A [PR 08](https://github.com/juanicxro/nntmoba/pull/8) confirmou a compatibilidade em execução.

## Entregas do boilerplate

Os números identificam os itens do plano e podem diferir dos números das PRs no GitHub. Cada PR deve incluir os testes pertinentes e registrar no corpo os comandos executados, resultados e plataformas ainda sem validação.

| Item | Entrega | Depende de | Critério de aceite |
|---|---|---|---|
| 01 | Preparar Git e README | Base | Ignorar caches, builds e arquivos locais do Unity. Confirmar que arquivos .meta, configurações e manifesto de pacotes são rastreados. |
| 02 | Criar projeto Unity 6 LTS com URP em game/ | 01 | Abrir uma cópia limpa na versão fixada, executar a cena inicial sem erros e fechar sem alterações rastreadas. Incluir packages-lock.json. |
| 03 | Separar simulação, cliente e servidor em assemblies C# | 02 | Compilar os três assemblies. Executar um teste EditMode de inicialização da simulação sem depender de câmera, entrada ou rede. |
| 04 | Automatizar testes EditMode no GitHub Actions | 03 | Rodar a suíte em uma PR, publicar o resultado e verificar que uma falha quebra a execução. Documentar a ativação do Unity sem versionar credenciais. |
| 05 | Criar arena de teste e câmera superior | 03 | Abrir a cena com piso, limites e dois pontos de entrada visíveis em 16:9 e 20:9 na horizontal. |
| 06 | Implementar movimento por destino em C# | 03 | Testar velocidade por passo de simulação, parada no destino e rejeição de coordenadas inválidas ou fora da arena. |
| 07 | Ligar mouse e toque ao movimento local | 05, 06 | Clique e toque no piso produzem o mesmo comando de destino pelo Input System. Validar com um marcador local. Toques na interface são ignorados. |
| 08 | Integrar FishNet e conexão direta | 03 | Fixar a versão do pacote. Iniciar servidor e cliente em processos separados com endereço e porta configuráveis. Exibir conexão, falha e desconexão. |
| 09 | Gerar servidor dedicado Linux | 08 | Documentar e executar o build em modo batch. Iniciar em Linux sem interface gráfica, aceitar um cliente e encerrar sem erros. |
| 10 | Associar um marcador a cada conexão | 05, 08 | Dois clientes veem dois marcadores distintos. Ao sair e voltar, o jogador recebe um único marcador e o anterior desaparece. |
| 11 | Tornar o movimento autoritativo | 07, 10 | O cliente envia apenas o destino. O servidor identifica o jogador pela conexão, valida o comando, simula e replica a posição. Testar que um cliente não move o marcador do outro. |
| 12 | Validar o cliente Windows | 09, 11 | Gerar executável e testar dois clientes independentes contra o servidor Linux. Registrar o roteiro reproduzível no README. |
| 14 | Validar o cliente Linux | 09, 11 | Abrir o cliente gráfico em Linux, conectar, mover e reconectar seguindo o roteiro compartilhado. |

## Estado da validação

Em 12/12/2026, os testes de desktop cobriram dois clientes Windows e uma partida
entre Windows e Linux. As duas execuções usaram um servidor dedicado Linux
x86_64 no Docker Desktop com Debian 12.15 e kernel WSL2 6.18.58.1.

| Entrega | Evidência |
|---|---|
| 01–03 e 05–11 | Projeto, arena, entrada e rede integrados. Na [PR 11](https://github.com/juanicxro/nntmoba/pull/11), 57 testes EditMode e 5 PlayMode passaram. O toque foi simulado no editor. |
| 04 | [CI pendente](https://github.com/juanicxro/nntmoba/pull/4). Falta ativar o Unity no GitHub Actions e demonstrar a falha intencional seguida de sucesso no executor remoto. |
| 12 | [Windows 11 Pro x64, 10.0.26300](https://github.com/juanicxro/nntmoba/pull/12), RTX 5070, `9b10252`. Os dois clientes e o servidor registraram as mesmas posições após movimento simultâneo e reconexão. |
| 14 | [Linux x86_64](https://github.com/juanicxro/nntmoba/pull/14), `81804c6`. Cliente gráfico no Debian 12 com Xvfb, OpenGL 4.5 e Mesa llvmpipe 22.3.6. O clique moveu o jogador e o cliente reconectou sem interromper o Windows. Áudio e GPU física no Linux não foram testados. |

Em um clone novo de `81804c6`, o Unity executou 57 testes EditMode e 5 PlayMode.
A alteração temporária de uma expectativa causou uma falha e código de saída 2.
Depois da restauração, os 57 testes passaram com código 0 e a árvore ficou limpa.
O servidor compilado nesse clone recebeu um cliente Linux em outro contêiner
pela rede privada do Docker, na porta UDP 7777. Os dois registraram a mesma
posição final e encerraram com código 0.

## Roteiro de aceite no Windows

- [x] Partir de um clone limpo, executar os testes e iniciar um servidor dedicado Linux em rede local.
- [x] Conectar dois clientes Windows e confirmar que cada tela mostra os mesmos dois jogadores.
- [x] Mover os dois simultaneamente para destinos diferentes. Após a parada, comparar as posições finais com as do servidor até a terceira casa decimal.
- [x] Enviar um destino fora da arena em teste automatizado e confirmar que o servidor mantém o estado válido.
- [x] Desconectar e reconectar um cliente sem duplicar jogadores nem interromper o outro. A [PR de Windows](https://github.com/juanicxro/nntmoba/pull/12) registra o ambiente, o commit e as posições finais.

## Backlog de plataformas

Estes itens ficam fora do aceite atual. Todos dependem dos itens 09 e 11.

| Item | Cliente | Critério de aceite ao retomar |
|---|---|---|
| 13 | [Android](https://github.com/juanicxro/nntmoba/pull/13) | Instalar o APK em aparelho físico e jogar via toque com um cliente Windows. Conferir enquadramento e áreas seguras. |
| 15 | macOS | Gerar e abrir o aplicativo no Mac, conectar, mover e reconectar. Registrar a arquitetura testada. |
| 16 | iOS | Gerar o projeto Xcode, assinar, instalar no iPhone e repetir o teste com um cliente Windows. Conferir toque e áreas seguras. |

- [ ] Reservar um Android e um iPhone, além de acesso a macOS, Xcode e assinatura.
- [ ] Em cada partida Windows–celular, confirmar os dois jogadores nas duas telas, mover ambos simultaneamente, comparar as posições finais com o servidor e testar a reconexão.
- [ ] Registrar sistema, aparelho ou arquitetura, commit e resultado de cada plataforma. Manter como pendente qualquer plataforma apenas compilada.

## Limites da primeira entrega

O toque para escolher destino serve para validar a entrada mobile. O joystick virtual e a decisão sobre controles definitivos ficam para o protótipo de jogabilidade. Usar conexão direta em rede local, sem contas ou persistência. Combate, tropas, partidas 5v5, matchmaking, PostgreSQL, Redis e AWS entram em marcos posteriores.
