---
name: moba-produzir-arte-3d
description: Use quando o pedido for produzir ou revisar o ativo 3D de um campeão do MOBA a partir de uma ficha e de referências aceitas (modelo editável, GLB autocontido, encaixes, clipes e provas em quatro portões). Não use para definir o kit (moba-especificar-campeao), importar e rever no Unity (moba-integrar-campeao) nem para mapa ou rede.
---

# Produzir arte 3D

## Quando usar

- Pertinente: "Modele o campeão da ficha aprovada e exporte o GLB."
- Fora de escopo: "Ajuste o recuo do Teep no Unity." (use `moba-integrar-campeao`)

## Entradas

- Ficha aprovada ([moba-especificar-campeao](../moba-especificar-campeao/SKILL.md)). Lacunas abertas que afetem a forma exigem decisão antes.
- Referências aceitas, com a regra de precedência quando duas divergirem (o pedido do responsável decide; registre a escolha).
- Limite de rodadas acordado. Sem acordo, pergunte antes do primeiro portão.

## Passos

1. Defina a pasta de evidência por rodada (`iter_NN`) e o manifesto de reimportação.
2. Passe pelos quatro portões em ordem, conforme [references/portoes.md](references/portoes.md): forma, cor e UV, rig e deformação, GLB reimportado em cena vazia.
3. Em cada portão: gere imagens, inspecione-as você mesmo, meça o que decide o portão e registre decisão (passa ou falha) e correção. Script concluído, sem imagem inspecionada e medida pertinente, não aprova portão.
4. Se a prova contradiz o resultado, reabra os portões afetados e repita as provas deles. Mudar peso, molde ou UV de uma forma já aceita exige autorização específica.
5. Exporte fonte editável, GLB autocontido, encaixes, clipes pedidos pela ficha e manifesto de dados para integração.

## Saída

Fonte editável, GLB autocontido (material, texturas, esqueleto, encaixes, ações), manifesto de reimportação e a pasta de evidência com a decisão de cada portão.

## Verificação

- Os quatro portões têm imagem inspecionada e medida registrada.
- O GLB reimportado em cena vazia reproduz geometria, encaixes e clipes dentro de tolerância declarada.
- O relatório diz que a prova no Blender **não** comprova importação ou jogabilidade no Unity; isso é da integração.
- Exemplos: [references/exemplos.md](references/exemplos.md) (Tigre v0 e Nascimento).

## Parada

- Limite de rodadas esgotado com falha aberta: pare e peça decisão sobre o desvio; não avance em silêncio.
- Falta de ficha, de referência aceita ou de ferramenta de exportação: pare e informe.
