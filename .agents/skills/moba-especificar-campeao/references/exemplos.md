# Exemplos de ficha

Origem dos exemplos: revisões do Git citadas abaixo. Não são pré-requisito; os critérios valem sem acesso a elas. Não copie valores para outro campeão.

## Tigre na Brasa (marco v1, `64d471c` em `codex/tigre-na-brasa`)

- Kit definido antes do modelo: atributos, Lombra, básicos em sequência, Q/W/E/R, dummies, HUD e cenários de aceite.
- Recurso Lombra com limiar: a revisão encontrou perda fracionária no limiar e perda de lentidão quando efeitos se sobrepunham. Os dois casos entram na ficha como cenários, não como correção posterior.
- Cenários de borda do kit: empurrão contra parede ou outro alvo, estado frio e quente, recuperação e as saídas do clínche.
- Na `main` (`b71e400`), a regra aparece em PR 21 (estado, temporizadores, habilidades, colisões), PR 22 (treino) e PRs 23–24 (A-Move e conjuração), mas isso só mostra onde a simulação mora.

## Nascimento (`d1a8cf3`)

- Duas formas (humano e Worgen) e kit próprio, sem Lombra. A ficha precisa aceitar "recurso diferente" e "mais de uma forma" sem mudar o modelo.
- Trecho de ficha, só para mostrar o formato (valores ficam na ficha do campeão): **Recurso:** sem Lombra (decisão); a forma Worgen tem cargas como recurso próprio. **Troca de forma:** E alterna humano e Worgen. **Básico:** à distância no humano, corpo a corpo no Worgen, com alcance e intervalo por forma. **W:** no humano lança uma área no cursor; no Worgen é um giro que gera cargas ao acertar. **Cargas:** o básico do Worgen pode gastá-las para avançar até o alvo, e elas expiram. Cada linha tem cenário de aceite por forma; o estado do recurso é n/a só onde nenhum recurso existe (por exemplo, a forma humana).

## Teste de lacuna

Recebido um conceito que não define o recurso, a ficha deve marcar a seção 3 como **lacuna**, listar o que ela bloqueia (limiar das habilidades, HUD) e parar nessa pergunta.
