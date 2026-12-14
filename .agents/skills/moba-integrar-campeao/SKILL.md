---
name: moba-integrar-campeao
description: Use quando o pedido for levar um campeão do MOBA da ficha ao treino jogável (config e simulação em C#, treino local, input/HUD, efeitos), integrar o ativo 3D no Unity, rever movimento com referências e capturas antes/depois, ou gravar o kit em vídeo. Não use para criar a ficha, modelar no Blender, alterar o mapa ou validar rede.
---

# Integrar campeão

## Quando usar

- Pertinente: "Integre o campeão no treino" ou "O Teep não comunica o impacto; revise com referências e filme".
- Fora de escopo: "Mude o layout da selva." (use `moba-iterar-arena`)

## Entradas

- Ficha aprovada. Um personagem provisório basta para simulação e treino.
- Para integração visual final: pacote exportado e conferido ([moba-produzir-arte-3d](../moba-produzir-arte-3d/SKILL.md)). Sem ele, pare na etapa provisória.
- Checkout da `main` ou de revisão que contenha a simulação atual. Leia `README.md` e `PLANO.md`.

## Passos

1. **Simulação e config:** números centralizados em configuração C#; estado, temporizadores, habilidades e colisões na simulação. Dano e recarga vivem na simulação, nunca no cliente.
2. **Treino com provisório:** dummies, HUD, feedback e atalhos de treino; cenários de borda da ficha. Reproduza cada defeito achado em revisão antes de corrigir.
3. **Input:** comandos sem reescrever a arena; preserve movimento, câmera, colisores e rede, salvo pedido explícito.
4. **Ativo final:** importe o pacote conferido; quando houver protótipo aprovado, identifique a versão que recebeu o aceite e confirme que os clipes integrados correspondem a ela.
5. **Revisão de movimento:** siga [references/revisao-movimento.md](references/revisao-movimento.md).
6. **Mídia completa do kit** (só quando pedida): siga [references/kit-video.md](references/kit-video.md).
7. **Regressão:** execute EditMode, PlayMode e build Windows conforme o projeto quando a mudança os atingir. Registre separadamente o que passou e o que não rodou.

## Saída

Campeão jogável no treino: configuração, simulação, input/HUD, integração Unity, evidência em câmera de jogo e checklist de verificação.

## Verificação

- O timing visual (som, números, recuo) segue o contato animado sem mover dano para o cliente.
- Cada correção tem teste ou captura antes/depois sob condições iguais.
- Exemplo do Tigre em [references/exemplos.md](references/exemplos.md): limiar, parede, clínche, cancelamento, direto, Teep e passada.

## Parada

- Ativo ausente ou não conferido: pare na etapa provisória e diga que a integração visual não foi feita.
- Gravação do kit sem meio compatível de acionar o combate real no treino: pare; não adapte a simulação ao script.
- Pedido que exija mudar câmera, colisores ou rede sem autorização: pergunte.
