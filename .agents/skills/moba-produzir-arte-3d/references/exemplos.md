# Exemplos de origem

Identificados por revisão; **nenhum precisa existir na cópia**. Use só os critérios.

## Tigre na Brasa v0 (Blender; `64d471c` em `codex/tigre-na-brasa`, fora da `main`)

- Duas pranchas de referência: o turnaround orientou a forma; a prancha de combate, cor, guarda e câmera MOBA. Onde divergiram (cinto preto contra cós roxo e dourado), a segunda prevaleceu, por decisão registrada.
- Quatro portões passaram em quatro rodadas; cada rodada tem decisão e correção por escrito.
- Entregas: fonte editável, GLB autocontido, três clipes in-place, encaixes medidos e manifesto de reimportação.
- Lookdev em cinco rodadas: a quarta passou na guarda e falhou na frente (deformação dos emblemas). A quinta teve autorização específica para revisar molde, UV e pesos, com as provas repetidas e escala, rig e clipes preservados.
- Limite: o GLB passou no Blender; a v0 **não** foi testada no Unity.

## Nascimento (`d1a8cf3`)

Duas formas com uniforme e escala compartilhados, cada uma com GLB independente. Reaplica o processo sem Lombra e sem forma única; traz comando de verificação dos GLBs e inventário de hashes.

## Ativo que abre no Blender, sem evidência de Unity

Com o portão 4 aprovado e sem importação no Unity, a saída diz "pronto para integração, não verificado no jogo". `moba-integrar-campeao` decide o resto.
