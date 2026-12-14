---
name: moba-especificar-campeao
description: Use quando o pedido for transformar um conceito de campeão do MOBA em uma ficha de kit verificável (papel, atributos, recurso, estados, habilidades, números, colisões, cancelamentos e critérios de aceite) antes de produzir arte ou código. Não use para modelar ou animar (moba-produzir-arte-3d), implementar no Unity (moba-integrar-campeao), mapa (moba-iterar-arena) ou rede (moba-validar-build-rede).
---

# Especificar campeão

## Quando usar

- Pertinente: "Crie a ficha do próximo campeão a partir deste conceito."
- Fora de escopo: "Modele o personagem no Blender." (use `moba-produzir-arte-3d`)

## Entradas

- Conceito do campeão: imagens, texto ou ambos. Referências obrigatórias que o pedido citar prevalecem sobre qualquer elaboração.
- Base do jogo na `main`: `README.md`, `PLANO.md` e a simulação em `game/Assets/NntMoba/Simulation/`. Leia antes de propor números ou estados.

## Passos

1. Inspecione movimento, entrada, câmera, colisores e arquitetura existentes. O kit parte do mapa e do treino atuais; não altere nenhum deles por conta da ficha.
2. Preencha a ficha com o modelo em [references/ficha-modelo.md](references/ficha-modelo.md). Marque cada item como **decisão** (aprovada), **hipótese** (a testar) ou **lacuna** (falta resposta).
3. Decida o recurso: defina-o com limiares e efeito ao cruzá-los (incluindo arredondamento de valores fracionários) ou registre "sem recurso" como **decisão**. Se o campeão tiver mais de uma forma, escreva as regras de cada forma separadamente.
4. Descreva estados, transições, cancelamentos, colisões e sobreposição de efeitos como regras da simulação, nunca como detalhe de animação.
5. Escreva os cenários de aceite observáveis: cada habilidade, cada borda (parede, outro alvo, limiar do recurso, cancelamento perto do fim da recarga).
6. Peça ao responsável a decisão de cada lacuna que bloqueia arte ou simulação. Não preencha lacunas com valores inventados.

## Saída

A ficha em Markdown, com decisões, hipóteses, lacunas e cenários de aceite. A ficha é a fonte de parâmetros das demais skills; elas não copiam valores de outro campeão.

## Verificação

- Toda habilidade tem custo, alcance, duração, recarga, colisão, cancelamento e efeito em cada estado.
- Nenhum valor vem de outro campeão sem aparecer como decisão.
- Cada cenário de aceite pode ser executado no treino sem interpretação.
- Exemplos: [references/exemplos.md](references/exemplos.md) mostra o Tigre completo e o Nascimento, que prova que a ficha não exige recurso único nem uma só forma.

## Parada

Pare e pergunte quando o recurso estiver em branco (ausência deliberada é decisão, não lacuna), ou faltar o papel ou um cancelamento que muda a simulação. Uma ficha com lacunas abertas pode iniciar arte e simulação provisória; não vá para o ativo final sem a decisão registrada.
