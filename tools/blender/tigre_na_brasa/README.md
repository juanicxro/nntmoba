# Tigre na Brasa · arquivos de produção

A [auditoria](RELATORIO.md) identifica quais rodadas foram aprovadas. Para editar, abra [tigre_na_brasa.blend](tigre_na_brasa.blend). O [GLB](../../../assets/characters/tigre_na_brasa/tigre_na_brasa.glb) é autocontido. Não use o arquivo intermediário em Versions para integração.

## Validar a entrega existente

Em PowerShell, a partir desta pasta, execute `python -B verificar.py`. A verificação usa NumPy e Pillow. Ela relê o binário, os PNGs, os registros de cena e os hashes. A leitura não substitui a inspeção visual registrada junto de cada portão.

## Reproduzir sem substituir as provas

Use outra raiz de trabalho com a mesma estrutura de pastas. Copie apenas os scripts da pasta atual para `tools/blender/tigre_na_brasa/` e crie `assets/characters/tigre_na_brasa/` na nova raiz. Use pastas de evidência vazias. A sequência abaixo reconstrói a versão aprovada, com os nomes das rodadas correspondentes. Ela foi desenvolvida com o Blender 5.3.1, Cycles e Python externo com Pillow e NumPy. Os scripts de Blender devem rodar em instância separada, pois restauram cenas vazias.

1. No Blender Bridge, use o procedimento de [ponte.py](ponte.py) com o caminho absoluto do script na cópia e a saída declarada do tipo version. O identificador é `estudo`, o arquivo é `geometria_iter_02.blend` e o projeto é a pasta `evidence/iter_02`. O comando de construção é o seguinte.

```python
import runpy
runpy.run_path(r'CAMINHO_DA_COPIA/ponte.py')['create'](bb_output_path('estudo'), 'iter_02')
```

2. Na pasta dos scripts, defina `$blender` como o caminho completo de blender.exe. A biblioteca deve estar em `evidence/iter_02/Versions/`. Gere os ortográficos e o wireframe e examine os quatro PNGs e o JSON antes de avançar.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P estudio.py -- iter_02
```

3. Gere os mapas e as comparações. O primeiro ensaio de iluminação é feito por materiais.py e o ensaio selecionado por cor.py. Confira os mapas, os PNGs e as medições. Depois de aprovar a cor, copie os dois mapas.

```powershell
python -B atlas.py iter_02
& $blender -b --factory-startup --python-exit-code 1 -P materiais.py -- iter_02 iter_02
& $blender -b --factory-startup --python-exit-code 1 -P cor.py -- iter_02
Copy-Item -Path evidence/iter_02/T_Tigre_*.png -Destination ../../../assets/characters/tigre_na_brasa
```

4. Gere o rig, as três trilhas e as provas. O primeiro argumento é o destino, seguido das fontes de geometria e UV. Revise as pranchas de estresse e ação, rig.json e intersecoes.json antes da exportação.

```powershell
New-Item -ItemType Directory -Path evidence/iter_04/Versions
& $blender -b --factory-startup --python-exit-code 1 -P provas.py -- iter_04 iter_02 iter_02
& $blender -b --factory-startup --python-exit-code 1 -P movimento.py -- iter_04
```

5. Salve a cena, exporte por NLA e reimporte em uma sessão isolada. Confira o manifesto e os renders do binário. A prévia opcional depende do FFmpeg com libx264.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P exportar.py -- iter_04
& $blender -b --factory-startup --python-exit-code 1 -P reimportar.py -- iter_04
& $blender -b --factory-startup --python-exit-code 1 -P guarda.py -- iter_04
& $blender -b --factory-startup --python-exit-code 1 -P previa.py -- iter_04
```

## Organização do código

- [forma.py](forma.py) desenha os anéis, perfis, acessórios e painéis. [ponte.py](ponte.py) cria a biblioteca no Blender Bridge.
- [estudio.py](estudio.py) mede a malha avaliada e configura as câmeras, a luz e o wireframe.
- [atlas.py](atlas.py), [materiais.py](materiais.py) e [cor.py](cor.py) geram e verificam os mapas, UVs e shaders.
- [rig.py](rig.py) contém poses, pesos, ossos e NLA. [provas.py](provas.py) produz as pranchas com os renders Cycles. [intersecoes.py](intersecoes.py) usa BVH em malhas avaliadas. [movimento.py](movimento.py) mede rotações por amostra. [calibrar.py](calibrar.py) e [folga.py](folga.py) são diagnósticos auxiliares de poses e contatos.
- [exportar.py](exportar.py) salva o .blend antes de unir objetos para exportação. [binario.py](binario.py) lê os accessors, conserva os PNGs de origem e parametriza o material inicial do GLB. [reimportar.py](reimportar.py) compara os quadros após limpar o Blender e importar apenas o GLB. [guarda.py](guarda.py) reabre o .blend e testa a propriedade Lombra. [previa.py](previa.py) usa só as animações reimportadas.
- O relatório do validador Khronos foi gerado localmente com `gltf-validator`, versão 2.0.0-dev.3.10. [verificar.py](verificar.py) confere a entrega original e seu inventário. Arquivos .blend recriados em outra sessão podem ter hashes diferentes.

