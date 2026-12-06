"""Writes the guide's HTML (index.html: whole document, page.html: body fragment for publishing)."""
import html,re
from pathlib import Path
from content import *
HERE=Path(__file__).resolve().parent;SV=None
def used():return {f for s in PREP+ASM for f,_ in s[5] if f[0]!="@"}|{a[0] for a in PRINTED+MODULES}|{"exploded","orient","regions","baseparts","fit","w1","w2","w3"}
def svg(n,cap=''):
    s=(SV/f'{n}.inner').read_text();lab=html.escape(re.sub('<[^>]+>','',cap),quote=True)
    return s.replace('<svg ',f'<svg role="img" aria-label="{lab}" ',1)
def ratio(n):
    m=re.search(r'viewBox="0 0 (\d+) (\d+)"',(SV/f'{n}.inner').read_text());return int(m[1])/int(m[2])
def fig(n,cap,cls=''):
    if n=='@pins':return f'<figure class="{cls}">{pins()}<figcaption>{cap}</figcaption></figure>'
    if n=='@power':return f'<figure class="{cls} tab">{power()}<figcaption>{cap}</figcaption></figure>'
    return f'<figure class="{cls}">{svg(n,cap)}<figcaption>{cap}</figcaption></figure>'
def pins():
    W={'5V':('#d9261c','kırmızı'),'GND':('#1c1c1f','siyah'),'IO12':('#8c40a6','mor'),'IO13':('#33994d','yeşil'),'IO15':('#40a6d9','açık mavi'),'IO14':('#2673cc','mavi'),'IO2':('#8c5933','kahve'),'IO4':('#d9bf26','sarı'),'3V3':('#f28c1a','turuncu')}
    A=['5V','GND','IO12','IO13','IO15','IO14','IO2','IO4'];B=['3V3','IO16','IO0','GND*','VCC','U0R','U0T','GND/R']
    o=['<svg role="img" aria-label="ESP32-CAM-MB pin sıraları ve kablo renkleri" viewBox="0 0 900 650" xmlns="http://www.w3.org/2000/svg" font-family="var(--f)"><rect width="900" height="650" fill="#fff"/>']
    o.append('<text x="74" y="52" font-size="25" font-weight="600" fill="#1c222b">Micro-USB ucu (arka)</text><text x="826" y="52" font-size="25" font-weight="600" fill="#1c222b" text-anchor="end">microSD ucu (ön)</text><line x1="330" y1="44" x2="590" y2="44" stroke="#8b94a3" stroke-width="2" stroke-dasharray="6 6"/>')
    for y,R,t in((176,A,'5V SIRASI'),(480,B,'3V3 SIRASI')):
        o.append(f'<text x="74" y="{y-66}" font-size="27" font-weight="700" fill="#1c222b">{t}</text><rect x="60" y="{y-46}" width="780" height="92" rx="6" fill="#2b2e35"/>')
        for k,p in enumerate(R):
            x=108+k*97.7;c=W.get(p,(None,))[0] if R is A or p=='3V3' else None
            if c:o.append(f'<path d="M{x} {y} L{x} {y+74}" stroke="{c}" stroke-width="13" stroke-linecap="round"/><circle cx="{x}" cy="{y}" r="17" fill="{c}" stroke="#fff" stroke-width="3"/><text x="{x}" y="{y+116}" font-size="23" font-weight="700" fill="#1c222b" text-anchor="middle">{p}</text><text x="{x}" y="{y+142}" font-size="20" fill="#4a5362" text-anchor="middle">{W[p][1]}</text>')
            else:
                bad=p=='GND/R';o.append(f'<circle cx="{x}" cy="{y}" r="13" fill="#6b717c"/>'+(f'<path d="M{x-21} {y-21} L{x+21} {y+21} M{x+21} {y-21} L{x-21} {y+21}" stroke="#ff4b55" stroke-width="7" stroke-linecap="round"/>' if bad else '')+f'<text x="{x}" y="{y+80}" font-size="22" font-weight="{700 if bad else 500}" fill="{"#c01c28" if bad else "#6b717c"}" text-anchor="middle">{p.replace("*","")}</text>')
    o.append('<text x="826" y="624" font-size="22" font-weight="600" fill="#c01c28" text-anchor="end">U0T’nin yanındaki GND/R’ye LEHİMLEMEYİN</text></svg>');return''.join(o)
def power():
    return'<table class="chk"><tbody>'+''.join(f'<tr><td class="box"></td><th>{a}</th><td>{b}</td></tr>' for a,b in POWER)+'</tbody></table>'
def step(s,kind):
    i,no,title,ref,need,figs,steps,check,warn=s;n=len(figs);cls=f'f{n}'
    lay='top' if n in(2,3) else 'side'
    if i=='m2':cls+=' ret'
    if i=='m20':cls+=' row'
    fs=''.join(fig(a,b) for a,b in figs)
    return f'''<article class="step {kind} {lay}" id="{i}"><header><span class="no">{no}</span><h3>{title}</h3><label class="done"><input type="checkbox" id="d-{i}" data-step="{i}"><span>Bitti</span></label></header>
<div class="sheet"><div class="figs {cls}">{fs}</div><div class="txt"><div class="do"><p class="need"><b>Gereken</b> {' · '.join(need)}</p>{'<ol>'+''.join(f'<li><div>{x}</div></li>' for x in steps)+'</ol>' if steps else ''}</div>{f'<p class="ok"><b>Kontrol</b> {check}</p>' if check else ''}{f'<p class="warn"><b>Dikkat</b> {warn}</p>' if warn else ''}</div></div>
<footer class="antet"><span>REHBER PoC · v82 rev8</span><span>{ref}</span><span>{"Hazırlık" if kind=="prep" else "Montaj"} {no}</span></footer></article>'''
def cards(L,cls):return f'<div class="cards {cls}">'+''.join(f'<figure>{svg(a[0],a[1])}<figcaption><b>{a[1]}</b>{"".join(f"<span>{x}</span>" for x in a[2:])}</figcaption></figure>' for a in L)+'</div>'
def toc():
    return'<nav class="toc" aria-label="İçindekiler"><a href="#okuma">Nasıl okunur</a><a href="#parcalar">Parçalar</a><a href="#once">Başlamadan</a>'+''.join(f'<a href="#{s[0]}" data-go="{s[0]}">{s[1]}</a>' for s in PREP+ASM)+'<a href="#kablo">Kablolar</a><a href="#sokme">Sökme</a></nav>'
def build(O,svgdir):
    global SV
    SV=svgdir;P=[]
    P.append(f'''<section class="cover page" id="kapak"><div class="cv-t"><p class="kick">REHBER · PoC kasası v82 rev8</p><h1>Birleştirme Rehberi</h1><p class="lead">Basılmış parçalardan çalışan cihaza: 8 hazırlık, 22 montaj adımı. Her adımın çizimi kasanın kendi CAD modelinden üretildi.</p>
<dl><div><dt>Dış ölçü</dt><dd>81,6 × 63 × 37,5 mm</dd></div><div><dt>Basılan parça</dt><dd>12 kalem (kubbe 2 adet)</dd></div><div><dt>Vida</dt><dd>4 adet M2 × 8</dd></div><div><dt>Sıra denetimi</dt><dd>23/23 adım, 30 Kasım 2026</dd></div></dl>
<p class="note"><b>İlk numune.</b> Sıra ve boşluklar CAD’de denetlendi, fiziksel montaj henüz yapılmadı. Parçalar yerine zorlanmadan oturmalı; zorlanan yerde durun ve ölçün.</p></div><div class="cv-f">{svg("exploded","Kasanın patlatılmış görünümü")}</div></section>''')
    P.append(f'''<section class="page" id="okuma"><h2>Nasıl okunur</h2><div class="read"><figure>{svg("orient","Yönler")}<figcaption>Yönler bütün rehberde aynı: <b>ÖN</b> kamera tamburu, <b>ARKA</b> Micro-USB, <b>SOL</b> servo, <b>SAĞ</b> anahtar.</figcaption></figure>
<div class="legend"><p><i class="k1"></i><span><b>Turuncu kenar</b> bu adımda takılan parça</span></p><p><i class="k2"></i><span><b>Soluk</b> önceki adımlarda takılanlar</span></p><p><i class="k3"></i><span><b>Mavi ok</b> hareket yönü</span></p><p><i class="k4"></i><span><b>Kırmızı</b> kontrol noktası, ölçü ya da kablo yolu</span></p><p><i class="k5"></i><span><b>Taralı yüzey</b> içi görünsün diye çizimde kesildi; parçayı kesmeyin</span></p><p class="sm">Basılan parçalar CAD’deki gerçek şekilleridir. Modüller tanınsın diye temsili çizildi; yerleri ve dış ölçüleri CAD’dendir, üstlerindeki parçalar sizinkinden farklı olabilir.</p></div>
<figure>{svg("regions","Tabanın bölgeleri")}<figcaption>Tabanın üç bölgesi (üstten).</figcaption></figure></div></section>''')
    P.append(f'''<section class="page" id="taban"><h2>Tabanı tanıyın</h2><div class="two"><figure>{svg("baseparts","Tabanın parçaları")}<figcaption>Ön duvarın üstü görüntü için kesildi.</figcaption></figure><ol class="plain num">{''.join(f'<li>{x}</li>' for x in BASEPARTS)}</ol></div></section>''')
    P.append(f'<section class="page" id="parcalar"><h2>Basılan parçalar</h2>{cards([(a,b,c,d+" adet") for a,b,c,d in PRINTED],"c6")}<p class="sm">Dosyalar: <code>mechanical/v82-poc-dilimlenmis/stl/</code>. PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok. Tamburun brimi STL’nin içinde; dilimleyicide brim vermeyin.</p></section>')
    P.append(f'<section class="page" id="moduller"><h2>Modüller ve küçük parçalar</h2>{cards(MODULES,"c8")}<p class="sm">Ayrıca: 4 vida M2 × 8 (2 yedek), 22 mm kumaş kayış, kablo, 1,5 ve 2,5 mm makaron, ince Kapton, ince çift taraflı bant, sıcak silikon, hızlı yapıştırıcı. Alet: havya, multimetre, PH0 tornavida, cımbız, yan keski, kumpas, iğne eğe.</p></section>')
    P.append(f'''<section class="page" id="once"><h2>Önce deneme tablasını basın</h2><div class="two"><figure>{svg("fit","Deneme tablası")}<figcaption><code>poc82-fit-test.stl</code> · ≈37 dk · 4 g. Tabandan (3 sa 40 dk) önce.</figcaption></figure><ol class="plain num">{''.join(f'<li>{x}</li>' for x in FIT)}</ol></div><p class="warn"><b>Dikkat</b> Biri sıkı ya da bolsa yazıcının akışını, fil ayağı telafisini, sıcaklığını düzeltip tabloyu yeniden basın. Hepsi tutunca tabanı basın.</p></section>''')
    P.append(f'''<section class="page" id="olcu"><h2>Kumpasla ölçün</h2><div class="scroll"><table><thead><tr><th>Parça</th><th>Sınır</th><th>Tutmazsa</th></tr></thead><tbody>{''.join(f'<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>' for a,b,c in GATES)}</tbody></table></div><h2 class="mt">Kasaya girmeden bitmiş olanlar</h2><table class="chk"><tbody>{''.join(f'<tr><td class="box"></td><th>{a}</th><td>{b}</td></tr>' for a,b in ELEC)}</tbody></table></section>''')
    P.append('<h2 class="part" id="hazirlik">Hazırlık <span>kasanın dışında, 8 adım</span></h2>'+''.join(step(s,'prep') for s in PREP))
    P.append('<h2 class="part" id="montaj">Montaj <span>kasanın içinde, 22 adım</span></h2>'+''.join(step(s,'asm') for s in ASM))
    P.append(f'''<section class="page" id="kablo"><h2>Kablo haritası</h2><div class="maps"><figure>{svg("w1","Alt kat kablo kanalları")}<figcaption>Alt kat: kart altı ve zemin.</figcaption></figure><figure>{svg("w2","Raf katı kablo kanalları")}<figcaption>Ara raf katı.</figcaption></figure><figure>{svg("w3","Üst kat kablo kanalları")}<figcaption>GPS katı ve servo üstü.</figcaption></figure></div>
<ul class="chan">{''.join(f'<li><i style="background:{c}"></i><b>{a}</b> <code>{b}</code> {d}</li>' for a,b,c,d in CHAN)}</ul></section>''')
    P.append(f'''<section class="page" id="pinler"><h2>Dokuz kart kablosu</h2><div class="scroll"><table><thead><tr><th>Pin</th><th>Renk</th><th>Nereye</th><th>Yol</th></tr></thead><tbody>{''.join(f'<tr><th>{a}</th><td>{b}</td><td>{c}</td><td>{d}</td></tr>' for a,b,c,d in WIRES)}</tbody></table></div><p class="sm">Renkler bu rehberin çizimlerindeki renklerdir; elinizdeki kablo farklıysa etikete yazın. Besleme, sürücü ve süzgeç devrelerinin tamamı malzeme listesinin “Bağlantılar” sayfasındadır.</p></section>''')
    P.append(f'''<section class="page" id="sokme"><div class="split"><div><h2>Sökme sırası</h2><table><tbody>{''.join(f'<tr><th>{a}</th><td>{b}</td></tr>' for a,b in SERVICE)}</tbody></table></div><div><h2>Bir şey oturmuyorsa</h2><table><tbody>{''.join(f'<tr><th>{a}</th><td>{b}</td></tr>' for a,b in TROUBLE)}</tbody></table></div></div></section>''')
    css=(HERE/'guide.css').read_text();js=(HERE/'guide.js').read_text()
    head='<meta name="claude:viewport-fit-sides" content="cover">\n<title>REHBER PoC Birleştirme Rehberi</title>\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap">\n<style>'+css+'</style>\n'
    body=toc()+'<main>'+'\n'.join(P)+'</main>\n<script>'+js+'</script>'
    (O/'page.html').write_text(head+body)
    (O/'index.html').write_text('<!doctype html>\n<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'+head+'</head><body>\n'+body+'\n</body></html>\n')
