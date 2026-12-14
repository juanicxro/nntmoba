# Nascimento · Campeão 02

[Revisão visual](LOOKDEV.html) · [Prévia em vídeo](evidence/entrega/Nascimento.mp4) · [Cena dupla](nascimento_dupla.blend) · [Relatório](RELATORIO.md)

![Humano e Worgen a partir dos GLBs reimportados](evidence/entrega/Dupla.png)

## Abrir e revisar

- Abra **[nascimento_dupla.blend](nascimento_dupla.blend)** para comparar as duas formas em uma linha do tempo. Use o botão de reprodução e os 11 marcadores. O quadro 50 inicia a corrida, o 159 coloca a concentração ao lado do giro e o 290 mostra o impacto. Se copiar a cena, leve os três arquivos `.blend` juntos na mesma pasta.
- Abra **[nascimento_humano.blend](nascimento_humano.blend)** ou **[nascimento_worgen.blend](nascimento_worgen.blend)** para editar a forma correspondente. Os mapas estão empacotados. Para testar um clipe isolado, selecione a armação e deixe somente a faixa desejada ativa no editor NLA. A pose de modelagem aparece em *Armature Data Properties → Rest Position*.
- Abra **[LOOKDEV.html](LOOKDEV.html)** diretamente no navegador para alternar as vistas, consultar as 20 poses e assistir ao vídeo em câmera lenta. A página usa caminhos relativos e funciona sem servidor.
- Os arquivos **[Humano.glb](../../../assets/characters/nascimento/nascimento_humano.glb)** e **[Worgen.glb](../../../assets/characters/nascimento/nascimento_worgen.glb)** são independentes. Cada GLB já contém material, texturas, esqueleto, encaixes e ações. A pasta [assets/characters/nascimento](../../../assets/characters/nascimento/) também inclui os dez mapas para edição.

O nome Nascimento identifica este estudo. O kit ainda trata o nome oficial como provisório. O Worgen segue o pedido expresso de ausência de cauda no texto, apesar da cauda na prancha. As duas formas compartilham o desenho do uniforme e a escala. O trabalho de integração na partida, os efeitos e a troca entre formas permanecem separados desta etapa.

## Conferir os arquivos

Os binários são versionados com Git LFS. Em outro checkout, use `git lfs pull` antes de abrir a cena. Para repetir as checagens, execute os comandos abaixo em PowerShell nesta pasta. O Python externo precisa de NumPy e Pillow. Para decodificar o vídeo, precisa também de PyAV (`av`).

```powershell
python -B verificar.py --modelos
python -B verificar.py
```

O primeiro comando confere os dois GLBs, as texturas e os registros de origem, deformação e retorno. O segundo também decodifica cada quadro do vídeo e confere o [inventário SHA-256](evidence/entrega/SHA256SUMS). O comando a seguir copia os três arquivos Blender para um diretório temporário e verifica ali as bibliotecas, as imagens e o movimento das duas armações em cada trecho.

```powershell
$blender = (Get-Command blender).Source
& $blender -b --factory-startup --python-exit-code 1 -P dupla.py -- portabilidade
```

## Reconstruir em uma cópia

A produção usou Blender 5.3.1, Cycles, Blender Bridge, Python externo com NumPy e Pillow, Khronos glTF Validator e FFmpeg. Para preservar a entrega original, use uma pasta vazia com os scripts desta pasta em `tools/blender/nascimento` e os utilitários `binario.py` e `look_pack.py` do Tigre em `tools/blender/tigre_na_brasa`. Execute na cópia de `tools/blender/nascimento`. As etapas de produção em segundo plano criam cenas vazias.

1. Gerar as coleções pela mesma função usada no Bridge. No Bridge, `ponte.create(caminho, wolf)` recebe um destino de versão para cada forma. O procedimento equivalente em segundo plano está abaixo.

```powershell
$blender = (Get-Command blender).Source
$temp = Join-Path $env:TEMP ("nascimento-" + [guid]::NewGuid().ToString())
$versions = Join-Path $PWD 'evidence/iter_05/Versions'
& $blender -b --factory-startup --python-exit-code 1 -P ponte.py -- $versions
& $blender -b --factory-startup --python-exit-code 1 -P forma.py -- iter_05
```

2. Conferir a geometria nas vistas ortográficas e gerar os mapas. `superficie.py` amostra a oclusão, guarda os atributos e cria a pasta temporária. `atlas.py` escreve os cinco canais de cada forma.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P superficie.py -- iter_05 $temp
python -B atlas.py $temp
Copy-Item -LiteralPath "$temp/atlas.json" -Destination evidence/iter_05/atlas.json
& $blender -b --factory-startup --python-exit-code 1 -P materiais.py -- iter_05 cor_final
```

3. Conferir os pares de peças, montar o rig e exportar. `exportar.py` salva as peças editáveis antes de consolidar os conjuntos de malha destinados ao GLB.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P provas.py -- iter_05 pose_final audit
& $blender -b --factory-startup --python-exit-code 1 -P contato.py -- iter_05 pose_final
& $blender -b --factory-startup --python-exit-code 1 -P exportar.py -- iter_05 $temp entrega
python -B empacotar.py $temp entrega
& $blender -b --factory-startup --python-exit-code 1 -P dupla.py
& $blender -b --factory-startup --python-exit-code 1 -P retorno.py -- entrega
```

4. Conferir a cópia de produção com o Khronos e o Blender Bridge. A verificação do Khronos usou `gltf-validator@2.0.0-dev.3.10` no `NODE_PATH` e o script [look_khronos.cjs](../tigre_na_brasa/look_khronos.cjs) do Tigre. Ele cria o JSON apenas se o destino estiver livre. A função `review()` de [apresentar.py](apresentar.py) inspeciona os arquivos editáveis pelo Bridge, acrescenta a cena dupla em memória e escreve `NAS_AUDIT` no registro. [bridge_final.json](evidence/entrega/bridge_final.json) contém os dados dessa chamada.

```powershell
$assets = '../../../assets/characters/nascimento'
foreach ($forma in 'humano','worgen') {
    node ../tigre_na_brasa/look_khronos.cjs "$assets/nascimento_$forma.glb" "evidence/entrega/${forma}_khronos.json"
}
```

5. Gerar provas a partir dos GLBs e montar o vídeo. `inspect` mede a projeção de todos os vértices por quadro sem renderizar. `film` aceita também os índices de início e fim exclusivo do intervalo.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P vitrine.py -- proof evidence/entrega
& $blender -b --factory-startup --python-exit-code 1 -P escala.py -- entrega
& $blender -b --factory-startup --python-exit-code 1 -P amostras.py -- clipes
& $blender -b --factory-startup --python-exit-code 1 -P vitrine.py -- inspect evidence/entrega
& $blender -b --factory-startup --python-exit-code 1 -P vitrine.py -- film "$temp/filme"
ffmpeg -n -framerate 24 -i "$temp/filme/frame_%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 16 -preset medium -movflags +faststart evidence/entrega/Nascimento.mp4
```

O inventário e a conferência do Bridge identificam a entrega original. Novas execuções podem produzir outros hashes de arquivos Blender, tangentes ou imagens, especialmente quando o dispositivo de renderização muda.
