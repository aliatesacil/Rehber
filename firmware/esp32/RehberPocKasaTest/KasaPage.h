#pragma once
#include <pgmspace.h>
// The page the test serves on its own access point (http://192.168.4.1): results, the current question with
// yes/no buttons, the camera frame and the drum / speaker / motor controls. Polls /durum once a second.
static const char kKasaPage[] PROGMEM = R"HTML(<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>REHBER kasa testi</title>
<style>
:root{--bg:#f5f6f8;--fg:#15171c;--mut:#5a6270;--card:#fff;--line:#dce0e6;--ok:#1a7f37;--warn:#9a6700;--bad:#cf222e;--skip:#6e7781;--acc:#0b5cad}
@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--fg:#e8eaee;--mut:#9aa3b2;--card:#181b21;--line:#2a2f38;--ok:#3fb950;--warn:#d29922;--bad:#f85149;--skip:#8b949e;--acc:#58a6ff}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:760px;margin:0 auto;padding:16px}
h1{font-size:1.35rem;margin:.2rem 0 .6rem}
h2{font-size:1.05rem;margin:0 0 .6rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin:0 0 14px}
.ozet{font-weight:600;font-size:1.1rem}
.row{display:flex;flex-wrap:wrap;gap:8px;margin:.4rem 0}
button{font:inherit;padding:.6rem .9rem;border-radius:8px;border:1px solid var(--acc);background:var(--acc);color:#fff;min-height:44px;cursor:pointer}
button.ghost{background:transparent;color:var(--acc)}
button:disabled{opacity:.45;cursor:not-allowed}
.mut{color:var(--mut);font-size:.92rem}
img{width:100%;height:auto;border-radius:8px;background:#000;min-height:120px;display:block}
table{width:100%;border-collapse:collapse}
td{border-top:1px solid var(--line);padding:8px 4px;vertical-align:top}
td.s{white-space:nowrap;font-weight:700;width:6.5rem}
.pass{color:var(--ok)}.warn{color:var(--warn)}.fail{color:var(--bad)}.skip,.wait{color:var(--skip)}
.not{color:var(--mut);font-size:.9rem;margin-top:2px}
#soru{border-color:var(--acc)}
#soruMetni{font-size:1.05rem}
</style></head><body><main>
<h1>REHBER PoC kasa testi</h1>
<p id="ozet" class="ozet">Bağlanıyor…</p>
<section id="soru" class="card" hidden><h2>Şimdi</h2><p id="soruMetni"></p>
<div class="row"><button data-c="e">Evet (READ)</button><button data-c="h">Hayır (STOP)</button><button data-c="g" class="ghost">Geç</button></div></section>
<section class="card"><h2>Kamera</h2><img id="foto" alt="Kameradan son kare">
<div class="row"><button id="yenile">Yeni kare</button><label class="mut"><input type="checkbox" id="canli"> Sürekli yenile</label></div>
<p class="mut">Tambur 0°'deyken doğru kurulumda görüntünün üst kenarı el tarafını (READ/STOP tuşlarının yakın olduğu ön duvar), sağ kenarı anahtar kolunun olduğu sağ duvarı gösterir (Config.h varsayımı).</p></section>
<section class="card"><h2>Tambur, ses, titreşim</h2>
<div class="row"><button data-k="sol">−45°</button><button data-k="orta">0°</button><button data-k="sag">+45°</button><button data-k="tarama">Tarama ±45°</button></div>
<div class="row"><button data-k="ses">Ses</button><button data-k="titresim">Titreşim</button><button data-k="yuk">Yük testi (20 s)</button><button data-k="yeniden" class="ghost">Testi yeniden başlat</button></div>
<p id="komut" class="mut">Düğmeler sorular bitince çalışır. Yük testini pille (USB çıkarılmış) ve bu sayfa açıkken yapın.</p></section>
<section class="card"><h2>Titreşim desenleri (Deney E)</h2>
<div class="row"><button data-k="e1">1 sol</button><button data-k="e2">2 sağ</button><button data-k="e3">3 dur</button><button data-k="e4">4 vardın</button><button data-k="e5">5 rotadan çıktın</button></div>
<p class="mut">Numaralar deneyci formundakiyle aynıdır. İnsanla denemek için izin ve imzalı onam gerekir.</p></section>
<section class="card"><h2>Sonuçlar</h2><table><tbody id="satirlar"></tbody></table></section>
</main>
<script>
const $=s=>document.querySelector(s);
let yuk=false,foto=false,bitti=false;
function esc(t){return String(t).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
async function durum(){
 try{
  const d=await (await fetch('/durum',{cache:'no-store'})).json();
  bitti=d.bitti;yuk=d.yuk;
  $('#ozet').textContent=(d.genel?('Sonuç: '+d.genel+' · '):'Test sürüyor · ')+'Pil_SW '+(d.pilMv/1000).toFixed(2).replace('.',',')+' V'+(d.pilAcik?'':' (anahtar kapalı)');
  $('#soru').hidden=!d.soruVar;$('#soruMetni').textContent=d.soru;
  document.querySelectorAll('[data-k]').forEach(b=>{b.disabled=!d.bitti&&b.dataset.k!=='yeniden'});
  $('#satirlar').innerHTML=d.satirlar.map(r=>'<tr><td class="s '+r.sinif+'">'+esc(r.sonuc)+'</td><td><b>'+esc(r.baslik)+'</b>'+(r.ayrinti?' — '+esc(r.ayrinti):'')+(r.not?'<div class="not">'+esc(r.not)+'</div>':'')+'</td></tr>').join('');
 }catch(e){$('#ozet').textContent='Bağlantı yok: REHBER-KASA ağında mısınız?'}
}
function kare(){if(foto)return;foto=true;$('#foto').src='/foto.jpg?t='+Date.now()}
$('#foto').onload=$('#foto').onerror=()=>{foto=false;if($('#canli').checked||yuk)setTimeout(kare,150)};
$('#yenile').onclick=kare;$('#canli').onchange=()=>{if($('#canli').checked)kare()};
document.querySelectorAll('[data-c]').forEach(b=>b.onclick=()=>fetch('/cevap?c='+b.dataset.c).then(durum));
document.querySelectorAll('[data-k]').forEach(b=>b.onclick=async()=>{
 const r=await (await fetch('/komut?k='+b.dataset.k)).json().catch(()=>({mesaj:'cevap yok'}));
 $('#komut').textContent=r.mesaj;if(b.dataset.k==='yuk')setTimeout(kare,300);durum()});
durum();setInterval(durum,1000);kare();
</script></body></html>)HTML";
