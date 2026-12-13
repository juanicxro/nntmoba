# Portão A · PASS · segunda rodada

Inspeção visual dos três renders do Cycles frente à referência 2 e ao [antes da v0](../iter_04/11c_idle_lombra.png). A referência de costas foi o turnaround 1.

| Prova | Resultado observado |
|---|---|
| [A1 · rosto e guarda](A1_closeup_face_hands_clay.png) | PASS. A luz lateral evidencia a arcada, o volume das pálpebras e sobrancelhas, o arco zigomático e a base do nariz. Os nós ficaram planos e contíguos. O polegar encaixa no punho. As tiras mudam de inclinação entre o punho e a palma. A curva acolchoada da gola substitui as abas triangulares do antes. |
| [A2 · frente e costas](A2_fullbody_clay_compare.png) | PASS. A borda do forro não sai mais pelo tecido atrás. Há um vinco no cotovelo, relevo da patela e massas assimétricas nas panturrilhas. As mechas têm inflexões e pontas afuniladas. O viés acompanha a barra e os cadarços entram no cabedal. Alguns contornos ainda mostram a tesselação da malha de jogo, sobretudo cabelo e lados dos tênis. |
| [A3 · grade e emblemas](A3_shorts_uv_check.png) | PASS. Cabeças espelhadas, orelhas livres da gola e do cursor, focinhos e mandíbulas legíveis. Os quadrados se mantêm regulares nas duas ilhas da vista de referência. |

[Medidas](A_medidas.json) e [cobertura dos tigres](A_emblemas.json) · 15.466 triângulos, 8.198 vértices editáveis, 59 ossos, no máximo 3 pesos, altura 1,90000010 m e Z mínimo avaliado de −0,000000011 m. A variação de escala do UV é inferior a 0,003% na projeção ortográfica de Idle_Combat, quadro 1, azimute 11°, elevação 10°. O tecido gira e encurta naturalmente nas outras vistas.

[Contatos](A_contato.json) · Os mesmos raios da primeira rodada agora atingem a face exterior da bainha. Conferi os 62 quadros. Sem autointerseções detectadas nos braços, mangas de bandagem, dedos, polegares ou shorts e sem cruzamentos entre os shorts de cada lado e a coxa correspondente. O teste não veta as sobreposições intencionais entre peças diferentes, por exemplo zíper, punho e fitas.

[Origem pelo Bridge](bridge_shape.txt) · [Biblioteca de escultura e UV](Versions/A_escultura_uv.blend) · [Capturas em argila](A_render_clay.json) · [Captura UV](A_render_uv.json).
