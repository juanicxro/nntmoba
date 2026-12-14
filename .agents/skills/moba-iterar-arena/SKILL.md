---
name: moba-iterar-arena
description: Use quando o pedido for mudar a aparência, a leitura visual ou o layout da arena do MOBA (mapa, câmera de jogo, ruínas, cenário), comparando antes e depois na câmera real. Não use para campeões (moba-especificar-campeao, moba-produzir-arte-3d, moba-integrar-campeao) nem para rede (moba-validar-build-rede).
---

# Iterar arena

## Quando usar

- Pertinente: "Deixe a selva mais legível na câmera de jogo sem mudar por onde se anda."
- Fora de escopo: "Valide Windows com servidor Linux." (use `moba-validar-build-rede`)

## Entradas

- Meta do mapa ou da leitura visual, dita pelo responsável.
- `README.md` (cena inicial, arena de 144 × 88, câmera) e os testes de layout e enquadramento em `game/Assets/NntMoba/Tests/`.

## Passos

1. **Inspecione antes:** capture a rota padrão na câmera jogável e um panorama, nas proporções de tela suportadas (README: 16:9 e 20:9).
2. **Declare o escopo:** mudança visual ou de navegação. Se visual, topologia e colisão ficam congeladas.
3. **Altere** só o que a meta pede.
4. **Compare tomadas da mesma rota**, com a mesma câmera e resolução, antes e depois.
5. **Rode os testes de layout e de cena** e confira cliques no piso e colisão. O topo visual de torres e paredes pode ultrapassar o colisor; um clique ali pode escolher o chão atrás.
6. Registre o que a captura mostra e o que os testes provam; não declare mais.

## Saída

Tomadas antes/depois, resultado dos testes de layout e cena, e declaração do que mudou (aparência) e do que ficou igual (navegação).

## Verificação

- Mesmos destinos alcançáveis antes e depois, quando a mudança é visual.
- Exemplo: [references/exemplos.md](references/exemplos.md) (ruínas).

## Parada

Pare e pergunte se a meta só se cumpre mudando colisão ou rotas; isso vira pedido explícito de navegação.
