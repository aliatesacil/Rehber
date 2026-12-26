#pragma once
// Bench page of RehberGimbalTest (served from flash). Live camera: each frame is fetched with its X-Frame-Id so a tap
// can be sent with the pose tag of the very frame the tap was made on (/aim?f=&x=&y=), exactly like the server's
// X-Aim-Center reply. The page is for the sighted person running the bench test.
static const char kGimbalPage[] PROGMEM = R"HTML(<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>REHBER çok eksenli kamera</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;padding:12px;background:#111;color:#eee;max-width:720px}
h1{font-size:18px;margin:0 0 8px}
#wrap{position:relative;display:inline-block;width:100%;max-width:640px;cursor:crosshair}
#cam{width:100%;display:block;background:#222;aspect-ratio:4/3}
#cross{position:absolute;left:50%;top:50%;width:24px;height:24px;margin:-12px 0 0 -12px;pointer-events:none;
 border:2px solid #4cf;border-radius:50%}
#tap{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;background:#fc4;border-radius:50%;display:none;
 pointer-events:none}
.row{margin:8px 0;display:flex;flex-wrap:wrap;gap:6px}
button{font-size:15px;padding:8px 12px;border-radius:6px;border:1px solid #555;background:#2a2a2a;color:#eee}
button.on{background:#2d5d3a;border-color:#4a8}
#st{font-family:ui-monospace,monospace;font-size:13px;white-space:pre-wrap;background:#1b1b1b;padding:8px;
 border-radius:6px}
#msg{min-height:1.2em;color:#fc4}
</style></head><body>
<h1>REHBER çok eksenli kamera — masa prototipi</h1>
<div id="wrap"><img id="cam" alt="kamera"><div id="cross"></div><div id="tap"></div></div>
<div id="msg"></div>
<div class="row">
 <button onclick="cmd('lock')">Kilitle (şu an bakılan yer)</button>
 <button onclick="cmd('unlock')">Bırak (ortaya dön)</button>
</div>
<div class="row" id="axes">
 <button data-a="0" onclick="cmd('axes0')">Sabit</button>
 <button data-a="1" onclick="cmd('axes1')">Tambur (1 eksen)</button>
 <button data-a="2" onclick="cmd('axes2')">2 eksen</button>
</div>
<div class="row">
 <button onclick="cmd('test_inner+')">İç +20°</button><button onclick="cmd('test_inner-')">İç −20°</button>
 <button onclick="cmd('test_outer+')">Dış +20°</button><button onclick="cmd('test_outer-')">Dış −20°</button>
</div>
<div id="st">bekleniyor…</div>
<p style="font-size:13px;color:#aaa">Resimde yazıya dokun: kamera oraya döner ve bilek oynasa da orada kalır
(sunucunun <code>X-Aim-Center</code> cevabıyla aynı yol). Yön testi: bırakılmışken iç +20° kamerayı ele doğru,
dış +20° ise ön kol ekseni etrafında sağ el kuralıyla döndürmeli; tersiyse README'deki işareti değiştir.</p>
<script>
let frameId=0, url=null;
const cam=document.getElementById('cam'), msg=document.getElementById('msg'), tap=document.getElementById('tap');
async function live(){
 for(;;){
  try{
   const r=await fetch('/frame.jpg?t='+Date.now(),{cache:'no-store'});
   if(!r.ok){await new Promise(z=>setTimeout(z,500));continue;}
   const id=+r.headers.get('X-Frame-Id'); const b=await r.blob();
   const u=URL.createObjectURL(b); cam.src=u; if(url)URL.revokeObjectURL(url); url=u; frameId=id;
  }catch(e){await new Promise(z=>setTimeout(z,800));}
 }
}
cam.addEventListener('click',async e=>{
 if(!frameId)return;
 const b=cam.getBoundingClientRect(), x=(e.clientX-b.left)/b.width, y=(e.clientY-b.top)/b.height;
 tap.style.left=(x*100)+'%'; tap.style.top=(y*100)+'%'; tap.style.display='block';
 const r=await fetch(`/aim?f=${frameId}&x=${x.toFixed(4)}&y=${y.toFixed(4)}`); msg.textContent=(await r.json()).result;
 setTimeout(()=>tap.style.display='none',800);
});
async function cmd(c){try{const r=await fetch('/cmd?c='+encodeURIComponent(c));msg.textContent=(await r.json()).result;}
 catch(e){msg.textContent='bağlantı yok';}}
async function status(){
 try{
  const s=await (await fetch('/status',{cache:'no-store'})).json();
  document.querySelectorAll('#axes button').forEach(b=>b.classList.toggle('on',+b.dataset.a===s.axes));
  document.getElementById('st').textContent=
   `IMU ${s.imu?'var':'YOK'}  hazır ${s.ready?'evet':'hayır'}  sapma öğrenildi ${s.bias?'evet':'hayır'}  durgun ${s.still?'evet':'hayır'}\n`+
   `kilit ${s.locked?'AÇIK':'kapalı'}  eksen ${s.axes}  dış ${s.outer.toFixed(1)}°  iç ${s.inner.toFixed(1)}°\n`+
   `hedef hatası ${s.err.toFixed(1)}°  ${s.reach?'erişilebilir':'MENZİL DIŞI'}  ${s.steady?'sabit (çekim olur)':'hareketli'}\n`+
   `optik eksen: yükseklik ${s.el.toFixed(1)}°  yön ${s.az.toFixed(1)}°\n`+
   `IMU örnek ${s.imuOk} / hata ${s.imuFail}  kare ${s.frames}  kamera ${s.cam?'var':'YOK'}`;
 }catch(e){}
 setTimeout(status,300);
}
live(); status();
</script></body></html>)HTML";
