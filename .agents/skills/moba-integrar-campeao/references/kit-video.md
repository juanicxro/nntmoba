# Mídia completa do kit (vídeo)

Use só quando o pedido for gravar o kit inteiro. Um close que testa uma correção pertence à [revisão de movimento](revisao-movimento.md). Esta página descreve o processo usado nos vídeos do Tigre e do Nascimento, sem copiar scripts.

## Pré-requisitos

- Campeão **jogável no checkout de captura**. A mídia exige o kit jogável, não um merge.
- Unity do projeto, Python e FFmpeg disponíveis. Se faltar qualquer ferramenta, pare.
- Os scripts originais de captura (roteiro em Python, três classes C# de build, direção e câmera, e a pós-produção) **não estão versionados aqui**: são histórico, não requisito. Os diretores históricos usavam `FighterKind` e uma assinatura de `FighterState` que só a revisão `d1a8cf3` tem. O procedimento abaixo vale em qualquer checkout com treino jogável: capture o combate real com as APIs que ele tiver, nunca adapte a simulação ao script.

## Etapas

1. **Inspecionar** o campeão: fundamentos (movimento, guarda, básicos), habilidades, passivas, estados, variantes e combos reais da versão escolhida. Esse inventário define a cobertura.
2. **Roteirizar** em JSON: alvos, posições, comandos, tempos, enquadramentos, estado e semente iguais entre a tomada e a reprise.
3. **Compilar uma cópia temporária** com instrumentação de captura. Ela executa o combate real; a câmera de captura não altera o jogo.
4. **Renderizar** da RenderTexture direto para o FFmpeg. Câmera lenta usa passo `velocidade / 60` e mantém 60 quadros por segundo reais.
5. **Telemetria:** comandos, impactos, dano, recurso e estados em `.csv` e `.events`. Sincronize legendas, indicadores e som por esses registros, não por tempos inferidos da animação.
6. **Prévia inspecionada** antes da renderização final: preparação, contato e recuperação; compare disparo e impacto com estado, dano e recurso.
7. **Montagem:** legendas e teclas, som do jogo, cortes, capítulos.
8. **Entregáveis conforme o pedido:** clipes por habilidade e variante, combos, reprises em câmera lenta, compilação 1080p60 com indicadores, 4K60 limpa, galeria HTML com avanço quadro a quadro, ZIPs. Uma gravação completa cobre fundamentos, habilidades, estados e combos do inventário, com clipes navegáveis (galeria ou capítulos); sem isso, não a chame de completa. Quantidade, resolução e formato da galeria seguem o pedido: 21 clipes a 60 fps e cinco combos foi o Tigre, não um mínimo.
9. **Verificar a mídia** (quadros, eventos, som, navegação) e **limpar** a build temporária.

## Verificação e limites

- Distinga prova curta de uma tomada da entrega completa em 1080p ou 4K. Declare só o que foi renderizado e verificado.
- Não versione MP4, ZIP, binário ou captura completa no catálogo.
- Nenhuma etapa altera arquivos do jogo no checkout de entrega.

## Parada

Ativos ou ferramentas ausentes; nenhum meio compatível de acionar o combate real no treino; captura que exigiria mudar a simulação.
