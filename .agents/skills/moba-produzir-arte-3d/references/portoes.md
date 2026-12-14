# Quatro portões

Cada portão exige **imagem inspecionada**, **medida pertinente** e **decisão registrada**. Os limites numéricos vêm da ficha e das referências do campeão.

| Portão | Prova visual | Medida que decide | Falhas já encontradas |
|---|---|---|---|
| 1 · Forma | Frente, perfil e costas em A-pose; vista na câmera real do jogo; wireframe das juntas | Proporções, altura, contagem de triângulos | Ressalto atrás do shorts; deltoides planos; fresta acima da sola |
| 2 · Cor e UV | Estados do recurso na câmera real (se houver recurso; senão n/a), mapas, detalhe em close | Mapas, máscara emissiva, cor após a transformação de cor | Intensidade que clareia a cor; artefatos de emissão |
| 3 · Rig e deformação | Poses de estresse, ciclos de guarda e corrida, ataque quadro a quadro | Interseções entre peças, apoio do pé, inclinação do tronco, pesos | Pele cortando emblema; tecido cruzando a perna; pé que levanta durante o golpe |
| 4 · GLB reimportado | Cena vazia, reimportação, clipes do GLB, estado do recurso (se houver) | Distância dos vértices ao original, erro dos encaixes, validador glTF, quadros de origem | — |

Regras:

- Uma correção posterior obriga a repetir as provas dos portões que ela afeta. Mudar pesos ou movimento pode alterar silhueta e projeção de emblemas (portões 1 e 2): decida pelo efeito medido, não pelo tipo de arquivo, e só preserve uma prova quando registrar por que a correção não a afeta.
- Registre cada rodada: o que a prova mostrou, a decisão e a correção.
- Limite de rodadas: ao esgotar com falha aberta, registre o desvio proposto e peça decisão.
- Mapas, rig e clipes aceitos não mudam num passe de material, salvo autorização específica.
