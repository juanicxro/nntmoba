"""Relatório HTML offline. Exibe os renders originais, sem regravar imagens ou dados do projeto."""
from pathlib import Path
import json
BASE=Path(__file__).resolve().parent
E='evidence/lookdev_iter_05/'
ASSET='../../../assets/characters/tigre_na_brasa/'
def read(name):
    return json.loads((BASE/E/(name+'.json')).read_text(encoding='utf8'))
def fmt(n):
    return f'{n:.3f}'.replace('.',',')
def page():
    m=read('reimport_manifest_lookdev')
    badges=read('C9_emblemas_glb')
    ink=[]
    for tag,label in [('C8_rest_front','A-pose frontal'),('C1_idle_hero','Guarda em 3/4')]:
        parts=[]
        for version in ('before','after'):
            a=badges[version]['legs']
            parts.append(' / '.join(fmt(a['Calçao.'+side][tag]['width_by_height']) for side in 'LR'))
        ink.append(f'<tr><th>{label}</th><td>{parts[0]}</td><td>{parts[1]}</td></tr>')
    evidence={
      'A · Escultura e UV':[('A1_closeup_face_hands_clay.png','A1 · Rosto e mãos'),('A2_fullbody_clay_compare.png','A2 · Corpo em argila'),('A3_shorts_uv_check.png','A3 · Grade e emblemas'),('A_contato.json','Teste de contato'),('A_medidas.json','Medidas da malha'),('portao_A.md','Inspeção de A')],
      'B · Pintura e brasa':[('B1_hero_34_cold_vs_hot.png','B1 · Frio e quente'),('B2_moba56_cold_vs_hot.png','B2 · Câmera de jogo'),('B3_before_vs_after.png','B3 · v0 e passe atual'),('B4_maps_sheet.png','B4 · Mapas'),('B_pixels.json','Controle do halo'),('portao_B.md','Inspeção de B')],
      'C · GLB reimportado':[('C1_reimport_proof_34_and_56.png','C1 · Guarda e jogo'),('C2_reimport_clips.png','C2 · Poses principais'),('C3_idle.png','C3 · Guarda'),('C4_run.png','C4 · Corrida'),('C5_jab_cross.png','C5 · Jab e direto'),('C6_tigre_na_brasa.mp4','C6 · Vídeo'),('C7_joint_detail.png','C7 · Articulações'),('C8_blend_turnaround.png','C8 · Fonte em A-pose'),('C9_emblemas_glb.png','C9 · Emblemas'),('C10_run_weights.png','C10 · Barra em corrida'),('C_contato_glb.json','Contato do tecido no GLB'),('C_khronos.json','Validação Khronos'),('portao_C.md','Inspeção de C')]}
    links=''.join('<section><h3>'+title+'</h3><div class="small" style="margin:0 0 12px">PASS</div>'+''.join(f'<a href="{E+f}">{name}</a>' for f,name in rows)+'</section>' for title,rows in evidence.items())
    maps=''.join(f'<a href="{ASSET}T_Tigre_{n}.png"><img loading="lazy" alt="" src="{ASSET}T_Tigre_{n}.png">{label}</a>' for n,label in [('Albedo','Albedo'),('Normal','Normal'),('Roughness','Rugosidade'),('Metallic','Metálico'),('EmissiveMask','Máscara')])
    values=[(f"{m['triangles']:,}".replace(',','.'),'triângulos'),(str(m['bones']),'ossos'),(str(len(m['sockets'])),'sockets'),(str(len(m['actions'])),'animações')]
    stats=''.join(f'<div><strong>{d}</strong>{label}</div>' for d,label in values)
    html="""<!DOCTYPE html>
<html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark"><title>Tigre na Brasa · Caderno de lookdev</title>
<style>
:root{--paper:#191619;--warm:#ffb65b;--fg:#fff6e7;--ash:#c7bfc0;--line:#493c40;font:16px/1.55 'Segoe UI',sans-serif;color:var(--fg);background:var(--paper)}
*{box-sizing:border-box}body{margin:0}main{width:min(1230px,92%);margin:auto}a{color:inherit;text-decoration-color:#745653;text-underline-offset:5px}a:hover{color:var(--warm)}
header,nav,.options,.pair,footer{display:flex;align-items:center;gap:1.4rem;flex-wrap:wrap}header,footer,.pair{justify-content:space-between}header{padding:22px 0;border-bottom:1px solid var(--line)}header a,nav a,.options a{text-decoration:none}nav{font-size:.9rem}.small,.eyebrow{font:700 .81rem/1.4 Consolas,monospace;letter-spacing:.09em;text-transform:uppercase;color:var(--warm)}
.logo{display:inline-flex;gap:14px;align-items:center}.claw{display:block;width:28px;height:23px;transform:skew(-23deg);background:repeating-linear-gradient(to right,var(--warm) 0px 5px,transparent 5px 10px)}
.hero,.compare,.motion{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:5%;padding-block:clamp(32px,5vw,70px);border-bottom:1px solid var(--line)}
h1,h2,h3,p{margin:0}h1,h2,h3{line-height:1.04}h1{font:900 clamp(66px,8vw,120px)/.92 'Arial Black','Segoe UI',sans-serif;letter-spacing:-.065em;margin:22px 0 26px}em{font-style:normal;color:var(--warm)}h2{font-size:clamp(33px,3.5vw,54px);letter-spacing:-.045em;margin:14px 0 22px}p{max-width:56ch;color:var(--ash);margin:15px 0}h3{font-size:1.25rem;margin-bottom:18px}
figure{margin:0}figcaption,.note{font-size:.86rem;color:var(--ash);margin-top:12px}.portrait{width:min(100%,490px);margin:auto}.frame,.split{position:relative;overflow:hidden;border-radius:13px;background:#393437;isolation:isolate}
.frame{aspect-ratio:912/1248}.split{aspect-ratio:916/624;--lineX:47%}.frame img,.split img{position:absolute;width:200%;max-width:none;left:0;top:0;pointer-events:none;user-select:none}.frame.hot img,.split img.new{left:-100%}.split.guard img{top:-100%}
.stats{display:grid;grid-template-columns:repeat(4,1fr);border-block:1px solid var(--line);margin:32px 0;padding:18px 0;gap:14px;color:var(--ash);font-size:.86rem}.stats strong{display:block;font-size:1.8rem;line-height:1.18;color:var(--fg)}
button,.cta{cursor:pointer;border:1px solid #765a50;border-radius:99px;font:600 .93rem 'Segoe UI',sans-serif;background:transparent;color:var(--fg);padding:11px 18px;display:inline-block}
button[aria-pressed=true],.cta{border-color:var(--warm);color:#271919;background:var(--warm)}button:hover{border-color:var(--warm)}.cta:hover{background:#ffcd94;color:var(--paper)}.options{gap:.58rem;margin:20px 0}
.pair .options{margin:0}.pair{gap:10px}.pair button{padding:7px 16px;font-size:.86rem}
.compare{grid-template-columns:1.2fr 1fr}.motion{grid-template-columns:1fr 1.36fr}table{border-collapse:collapse;width:100%;font-size:.89rem;font-variant-numeric:tabular-nums}td,th{padding:10px 0;border-bottom:1px solid var(--line);font-weight:500;text-align:right}th:first-child{text-align:left}td:last-child{color:var(--warm)}
.split .old{clip-path:inset(0 calc(100% - var(--lineX)) 0 0);position:absolute;inset:0}
.split input{position:absolute;inset:0;margin:0;width:100%;height:100%;opacity:0;cursor:ew-resize;touch-action:pan-y}
.split:focus-within{outline:3px solid var(--warm);outline-offset:4px}
.rule{position:absolute;top:0;bottom:0;left:var(--lineX);width:2px;background:var(--fg);pointer-events:none}
.rule:before{content:'↔';position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);background:var(--fg);color:var(--paper);border-radius:50%;width:36px;line-height:36px;text-align:center;font-weight:bold}
.tags{position:absolute;display:flex;left:16px;right:16px;top:14px;justify-content:space-between;pointer-events:none}.tags b{background:#241a1cdb;padding:5px 12px;border-radius:5px;font-size:.8rem}
video{width:100%;aspect-ratio:16/9;display:block;border-radius:12px;background:#393437}
.docs,.textures{padding:46px 0;border-bottom:1px solid var(--line)}.maps,.links{display:grid;gap:22px}.links{grid-template-columns:1fr 1fr 1.1fr;margin-top:34px}.links a{display:block;margin-bottom:10px;font-size:.93rem}.maps{grid-template-columns:repeat(5,1fr);margin:22px 0}.maps a{font-size:.95rem}.maps img{width:100%;display:block;border-radius:8px;margin-bottom:8px}
footer{padding:28px 0 48px;gap:14px;font-size:.88rem}code{color:var(--fg);overflow-wrap:anywhere}
@media(max-width:850px){.hero,.motion,.compare{grid-template-columns:1fr;gap:28px}.portrait{max-width:420px}.stats{max-width:515px}.split{grid-row:2}header{gap:15px}nav{gap:15px}.maps{grid-template-columns:repeat(3,1fr)}.links{grid-template-columns:1fr 1fr}}
@media(max-width:530px){.links{grid-template-columns:1fr}.maps{grid-template-columns:1fr 1fr;gap:16px}.stats{font-size:.75rem;gap:8px}.stats strong{font-size:1.37rem}.motion,.compare{padding:36px 0}th,td{font-size:.79rem}.options{gap:.5rem}.options a{font-size:.88rem}.hero h1{font-size:clamp(52px,15vw,76px)}}
</style>
<body><main>
<header><span class="logo eyebrow"><i aria-hidden="true" class="claw"></i>Muay Thai &nbsp; / &nbsp; Lookdev 05</span><nav><a href="#shorts">Emblemas</a><a href="#video">Movimento</a><a href="#maps">Texturas</a><a href="#docs">Provas</a></nav></header>
<section class="hero"><div><span class="eyebrow">Lutador · 1,90 m · 24 fps</span>
<h1>Tigre<br>na <em>Brasa</em></h1><p>Em guarda, as faixas e o rabo de cavalo indicam a direção. Quando a Lombra chega a 50%, as marcas escuras ganham um núcleo dourado e a ponta do cigarro acende.</p>
<div class="stats">@STATS@</div><div class="options"><a class="cta" href="@ASSET@tigre_na_brasa.glb" download>Baixar GLB ↓</a><a class="cta" href="tigre_na_brasa.blend" download>Baixar .blend ↓</a></div>
<a href="@EV@reimport_manifest_lookdev.json">Manifesto da reimportação ↗</a></div>
<figure class="portrait"><div id="state" class="frame hot"><img alt="Guarda de combate renderizada no Cycles" src="@EV@B1_hero_34_cold_vs_hot.png"></div>
<figcaption class="pair"><a href="@EV@B1_hero_34_cold_vs_hot.png">B1 · Duas versões ↗</a><div class="options" role="group" aria-label="Estado da Lombra"><button aria-pressed="false" id="cold">49% · Frio</button><button aria-pressed="true" id="hot">50% · Quente</button></div></figcaption></figure></section>
<section class="compare" id="shorts">
<figure><div class="split" id="split"><img alt="Quinta rodada" class="new" src="@EV@C9_emblemas_glb.png"><div class="old"><img alt="Quarta rodada" src="@EV@C9_emblemas_glb.png"></div><div class="tags"><b>04</b><b>05</b></div><span class="rule"></span><input type="range" min="0" max="100" value="47" aria-label="Porção visível da quarta rodada"></div><figcaption class="pair"><span class="options" role="group" aria-label="Comparar versões"><button id="older">Ver 04</button><button id="both">Dividir</button><button id="newer">Ver 05</button></span><a href="@EV@C9_emblemas_glb.png">Quatro vistas ↗</a></figcaption></figure>
<div><span class="small">04 → 05 &nbsp; / &nbsp; GLBs reimportados</span><h2>O corte dos shorts</h2><p>Os tigres mantêm proporções próximas em repouso e em combate. O tecido ainda dobra e encurta quando a coxa sobe. Arraste a divisória ou escolha uma rodada.</p>
<div class="options" role="group" aria-label="Vista dos shorts"><button id="rest" aria-pressed="true">A-pose</button><button id="guard" aria-pressed="false">Guarda</button></div>
<table><thead><tr><th>Vista</th><th>Rodada 04</th><th>Rodada 05</th></tr></thead><tbody>@INK@</tbody></table>
<p class="note">Largura dividida pela altura nos lados L e R do rig. A medição usa o canal metálico de cada arquivo. <a href="@EV@C9_emblemas_glb.json">Medições ↗</a></p></div></section>
<section class="motion" id="video"><div><span class="small">62 amostras · 3 ações</span><h2>Da guarda ao direto</h2><p>O vídeo compara os estados frio e quente nos quadros do GLB. A corrida e o ataque mostram ângulos complementares. O último ataque passa à metade da velocidade.</p><a href="@EV@C6_tigre_na_brasa.mp4">Abrir MP4 de 8 segundos ↗</a></div>
<video controls muted playsinline preload="metadata" src="@EV@C6_tigre_na_brasa.mp4" aria-label="Guarda, corrida, jab e direto, sem áudio"></video></section>
<section class="textures" id="maps"><span class="small">PNG · 2048 × 2048</span><h2>Texturas</h2><div class="maps">@MAPS@</div>
<p>No Blender, use <code>Tigre_Rig → Lombra_Hot</code>. O GLB começa frio. O material <code>Tigre_Lombra</code> guarda o limiar de 0,50 e a intensidade de 6,65. O jogo precisa acionar a intensidade e o bloom. Este passe preserva o código da engine.</p></section>
<section class="docs" id="docs"><span class="small">Blender 5.3.1 · Cycles</span><h2>Provas e medições</h2><div class="links">@LINKS@</div>
<p class="note">O lado esquerdo de B3 usa <a href="evidence/iter_04/11c_idle_lombra.png">o render preservado da v0</a>. A terceira imagem separada não acompanhou o texto do passe.</p></section>
<footer><a href="LOOKDEV.md">Relatório técnico</a><a href="@EV@C_publicacao.json">Arquivos publicados</a><a href="SHA256_LOOKDEV">Índice SHA-256</a><a href="#top">Voltar ao início ↑</a></footer></main>
<script>
const item=id=>document.getElementById(id)
function choice(a,b,target,style){
  for (const id of [a,b]) item(id).onclick=()=>{
    item(target).classList.toggle(style,id===b)
    for(const key of [a,b]) item(key).setAttribute('aria-pressed',String(id===key))
  }
}
choice('cold','hot','state','hot')
choice('rest','guard','split','guard')
const handle=document.querySelector('input')
handle.oninput=()=>{
  item('split').style.setProperty('--lineX',handle.value+'%')
  const labels=document.querySelectorAll('.tags b')
  labels[0].style.visibility=handle.value<18?'hidden':'visible'
  labels[1].style.visibility=handle.value>82?'hidden':'visible'
  document.querySelector('.rule').style.visibility=Number(handle.value)%100===0?'hidden':'visible'
}
for(const [key,value] of [['older',100],['both',50],['newer',0]]){
  item(key).onclick=()=>{handle.value=value;handle.oninput()}
}
handle.oninput()
</script></body></html>"""
    return html.replace('@EV@',E).replace('@ASSET@',ASSET).replace('@STATS@',stats).replace('@INK@',''.join(ink)).replace('@LINKS@',links).replace('@MAPS@',maps).replace('<body>','<body id="top">')
if __name__=='__main__':
    (BASE/'LOOKDEV.html').write_text(page(),encoding='utf8')

