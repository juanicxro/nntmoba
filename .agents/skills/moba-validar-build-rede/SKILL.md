---
name: moba-validar-build-rede
description: Use quando o pedido for validar um build do MOBA em rede (clientes Windows e servidor dedicado Linux) quanto a movimento, rejeição de destino inválido, parada, posições iguais e reconexão. Não use para arte, kit de campeão ou mudanças de mapa, nem para presumir CI licenciada ou combate em rede.
---

# Validar build e rede

## Quando usar

- Pertinente: "Valide dois clientes Windows contra o servidor Linux neste commit."
- Fora de escopo: "Refine a animação do Teep." (use `moba-integrar-campeao`)

## Entradas

- Commit alvo e plataformas pedidas.
- O roteiro "Validar Windows com o servidor Linux" do `README.md` e o roteiro de aceite do `PLANO.md`.

## Passos

1. Registre `git rev-parse HEAD`, a versão do sistema e do Docker.
2. Gere `Windows` e `LinuxServer` **do mesmo commit**; marque o que foi só compilado.
3. Siga o roteiro do README: servidor Linux no Docker e, depois, dois clientes em sequência.
4. Movimento simultâneo: compare as posições finais dos clientes e do servidor até a terceira casa decimal.
5. Destino inválido (fora da arena, em obstáculo, NaN ou infinito): rode o teste automatizado existente (`MovementTests.RejectedInputDoesNotChangeAnOngoingMovement`, `AuthoritativeMovementTests`) e confirme que posição e destino não mudam.
6. Parada: confirme em `[NntMoba] Repouso` que cada cliente parou na posição do servidor. Registre isso separadamente da reconexão.
7. Reconexão: um cliente sai e volta sem duplicar jogador nem interromper o outro.
8. Declare por item: **compilado**, **executado** ou **não coberto** ([references/checklist.md](references/checklist.md)).

## Saída

Relatório com commit, ambiente e resultado por item, sem logs completos com dados locais.

## Verificação

- Clientes ou plataformas extras (Linux gráfico, mobile) só entram com evidência própria.
- Não presuma CI com licença do Unity nem combate em rede; o combate é local ao treino.

## Parada

Pare se os builds vierem de commits diferentes, se Docker ou Unity estiverem ausentes, ou se a porta de rede estiver ocupada e não puder ser liberada.
