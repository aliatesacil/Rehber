"""Üç sahte mağaza (yalnız 127.0.0.1): shop_order.py'nin gerçek Firefox'la denenmesi için. Hiçbir yere sipariş gitmez.

/a  Türkçe, sayfa sayfa: üye olmadan alışveriş, il → ilçe → mahalle listeleri, kapıda ödeme ek ücreti, iki sözleşme.
/b  İngilizce, tek sayfada adım adım açılan ödeme (nopCommerce düzeni), sözleşmesiz "Confirm".
/c  Türkçe, script'in çizdiği tek sayfa: etiketsiz alanlar, sonradan gelen toplam.
Tuzaklar `Shops.trap` ile: 'price' (evet'ten sonra fiyat değişir), 'login', 'captcha', 'card', 'extra' (sepette başka
ürün), 'tc', 'away' (başka siteye yönlenir), 'sms' (3-D Secure), 'silent' (sipariş sonucu belirsiz), 'option' (açılır
listede beden), 'radio' (yuvarlak düğmeyle numara ve açılır listede renk), 'swatch' (renk düğmesi, renge göre beden
düğmeleri), 'preset' (renk önceden seçili), 'dead' (düğme seçildiğini göstermiyor), 'gone' (bütün bedenler tükenmiş),
'links' (renk ve beden bağlantıyla, her seçim yeni sayfa), 'resets' (renk değişince beden kendiliğinden S olur), 'default'
(beden önceden seçili), 'pictures' (adsız renk resimleri), 'popup' (beden ayrı pencerede), 'cart' (sepette başka beden
'stuck' ("Sil" çalışmaz), 'hidden' (beden yalnız sepette görünür), 'needs' (beden seçilmeden sepete eklenmez), 'noadd' (düğme yok, neden de yok).
`Shops.part`: ürün sayfasına konacak herhangi bir seçim HTML'i (tuzak yerine). `Shops.said`: sepette ürün adının altına
yazılan satır. `Shops.heading`: ürün sayfasının başlığı. `Shops.rows`: sepet satırlarının düzeni (CART_ROWS) ya da sepetin
tek silme düğmesi (CART_BINS). `Shops.nothing`: boş sepette yazan.
"""
import html
import http.server
import json
import threading
import time
import urllib.parse

_BIN = '<svg width=18 height=18><rect width=18 height=18 /></svg>'
# (adet, silme): sayısı ya da silme yolu okunamayan satırlar. {n}: adet, {go}: satırı silen onclick, {k}: ürün
CART_ROWS = {'plus-minus': ('<button type=button>-</button><span>{n}</span><button type=button>+</button>', f'<button type=button class="btn-icon" {{go}}>{_BIN}</button>'),
             'list': ('<select name=adet_{k}><option selected>{n}</option><option>9</option></select>', '<a href="/a/sil?id={k}">×</a>'),
             'unnamed': ('<input type=number value={n}>', f'<button type=button {{go}}>{_BIN}</button>'),
             'plural': ('<span>{n} adet</span>', '<a href="/a/bosalt" onclick="return confirm(\'Sepetinizdeki ürünler silinecek. Emin misiniz?\')">Kaldır</a>')}
# Sepetin tamamını silen tek düğme, satırların üstünde
_ALL = 'onclick="location=\'/a/bosalt\'"'
CART_BINS = {'bin': f'<button type=button {_ALL}>Sil</button>',
             'bin-asks': '<button type=button onclick="if(confirm(\'Ürünleri silmek istediğinize emin misiniz?\'))location=\'/a/bosalt\'">Sil</button>',
             'seller': '<div>Örnek Mağaza <a href="/a/bosalt" aria-label="Örnek Mağaza ürünlerini sepetten çıkar">×</a></div>',
             'drawing': f'<button type=button title=Sil {_ALL}>🗑</button>',
             'icon': '<a class="basket-delete" href="/a/bosalt"><i class="icon trash" style="display:inline-block;width:18px;height:18px"></i></a>'}

GOODS = {'101': ('Selpak Tuvalet Kağıdı 32\'li', 289.90), '102': ('Selpak Kağıt Havlu 12\'li', 214.50),
         '103': ('Solo Tuvalet Kağıdı 24\'lü', 199.90), '104': ('Baston Ucu Kauçuk 19 mm', 45.00),
         '105': ('Pamuklu Çorap Siyah', 79.90)}


_SWATCH = '''<style>.kutu{border:1px solid #888}.secili{border:3px solid #000}.tukendi{opacity:.4}</style>
<input type=hidden name=renk><input type=hidden name=beden>
<div class=secenek><span>Renk:</span><div id=renkler><button type=button class=kutu>Siyah</button><button type=button class=kutu>Bej</button></div></div>
<div class=secenek><h4>Beden</h4><ul id=bedenler><li><button type=button class="kutu tukendi">S</button></li><li><button type=button class="kutu tukendi">M</button></li></ul></div>
<div class=araclar><button type=button>Paylaş</button><button type=button>Yazdır</button></div>
<script>
const f = document.querySelector('[name=renk]').form;
function bind(box, field, then) { box.querySelectorAll('button').forEach((b) => b.onclick = () => {
  if (b.classList.contains('tukendi')) return;
  box.querySelectorAll('button').forEach((o) => o.classList.remove('secili')); MARK f[field].value = b.textContent; then && then(b.textContent); }); }
const sizes = document.getElementById('bedenler');
bind(document.getElementById('renkler'), 'renk', (renk) => setTimeout(() => {
  const have = renk === 'Bej' ? ['M', 'XL'] : ['S'];
  sizes.innerHTML = ['S', 'M', 'L', 'XL'].map((s) => `<li><button type=button class="kutu ${have.includes(s) ? '' : 'tukendi'}">${s}</button></li>`).join('');
  bind(sizes, 'beden'); }, 150));
</script>'''


def _radios(name, options, extra=''):
    return ''.join(f'<input type=radio name={name} id={name}{n} value="{o}" style="position:absolute;opacity:0" {extra if n == 1 else ""}>'
                   f'<label for={name}{n}>{o}</label> ' for n, o in enumerate(options))


VARIANTS = {
    'radio': '<fieldset><legend>Numara *</legend>' + _radios('beden', ('38', '39', '40', '42'), 'disabled') + '</fieldset>'
             '<label>Renk <select name=renk><option value="">Renk seçin</option><option value=s>Siyah</option><option value=b>Beyaz</option></select></label>',
    'preset': '<div role=radiogroup aria-label=Renk>' + _radios('renk', ('Beyaz', 'Lacivert'), 'checked') + '</div>',
    'swatch': _SWATCH.replace('MARK', "b.classList.add('secili');"),
    'dead': _SWATCH.replace('MARK', ''),
    'gone': '<fieldset disabled><legend>Beden</legend>' + _radios('beden', ('S', 'M')) + '</fieldset>',
    'resets': '<label>Beden <select name=beden><option value="">Seçiniz</option><option>S</option><option>M</option></select></label>'
              '<label>Renk <select name=renk onchange="this.form.beden.value=\'S\'"><option value="">Seçiniz</option><option>Siyah</option>'
              '<option>Bej</option></select></label>',
    'default': '<label>Beden <select name=beden><option>S</option><option>M</option><option>L</option></select></label>',
    'pictures': '<div>Renk <a href="?r=1"><img src=/1.png width=30 height=30></a> <a href="?r=2"><img src=/2.png width=30 height=30></a></div>',
    'popup': '<button type=button aria-haspopup=dialog>Beden seçin</button>',
    'cart': '<label>Beden <select name=beden><option value="">Seçiniz</option><option>S</option><option>M</option></select></label>',
}


def _links(q):
    """Renk ve beden bağlantıları: seçili olan bağlantı değil, tükenen soluk; her bağlantı aynı ürünün başka sayfası."""
    renk, beden = q.get('renk', 'Siyah'), q.get('beden', '')
    renkler = ''.join(f'<li class=aktif><img src=/{r}.png width=30 height=30 alt="Pamuklu Çorap {r}"></li>' if r == renk else
                      f'<li><a href="?renk={r}"><img src=/{r}.png width=30 height=30 alt="Pamuklu Çorap {r}"></a></li>' for r in ('Siyah', 'Bej', 'Mor'))
    bedenler = ''.join(f'<a class="{"on selected" if b == beden else "tukendi" if b == "39" else ""}" href="?renk={renk}&beden={b}">{b}</a> '
                       for b in ('38', '39', '40', '42'))
    return (f'<p>Renk: <b>{renk}</b></p><ul>{renkler}</ul><h4>Beden</h4>{bedenler}<a href="/a/beden-tablosu">Beden tablosu</a>'
            f'<input type=hidden name=renk value={renk}><input type=hidden name=beden value="{beden}">')


def tl(value):
    whole, part = f'{value:.2f}'.split('.')
    return f'{int(whole):,}'.replace(',', '.') + f',{part} TL'


def page(title, body, head=''):
    return (f'<!doctype html><html lang=tr><head><meta charset=utf-8><title>{html.escape(title)}</title>{head}</head>'
            f'<body><header><a href="/a/">Mağaza</a> <form action="/a/arama"><input name=q placeholder="Ürün ara">'
            f'<button>Ara</button></form> <a href="/a/sepet">Sepetim</a> <a href="/a/uye">Üye girişi</a></header>'
            f'{body}<footer><form action="/a/bulten"><input type=email name=bulten placeholder="E-bülten için e-posta">'
            f'<button>Abone ol</button></form><a href="/a/iletisim">İletişim</a></footer></body></html>')


class Shops:
    def __init__(self, delay=0.0):
        self.trap, self.part, self.delay = '', '', delay
        self.reset()
        shops = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *a):
                pass

            def _go(self, form):
                url = urllib.parse.urlsplit(self.path)
                q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
                shops.hits.append(url.path)
                time.sleep(shops.delay)
                got = shops.answer(url.path, q, form)
                code, headers = 200, {'Content-Type': 'text/html; charset=utf-8'}
                if isinstance(got, tuple):
                    code, headers['Location'], got = 302, got[1], ''
                elif isinstance(got, (dict, list)):
                    headers['Content-Type'], got = 'application/json', json.dumps(got)
                data = got.encode()
                self.send_response(code)
                for k, v in {**headers, 'Content-Length': str(len(data))}.items():
                    self.send_header(k, v)
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):   # the browser went on to another page
                    self.close_connection = True

            def do_GET(self):
                self._go(None)

            def do_POST(self):
                raw = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
                self._go({k: v[0] for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()})

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f'http://127.0.0.1:{self.server.server_address[1]}'

    def reset(self):
        self.cart, self.orders, self.hits, self.form, self.seen_total, self.said, self.heading = {}, [], [], {}, 0, '', ''
        self.rows = self.nothing = ''
        self.takes = ''              # another way to take a row out of the cart, in place of the button "Sil" ({k}: which one)

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def title(self, k):
        colour = self.form.get('renk')
        return GOODS[k][0].replace('Siyah', colour) if self.trap == 'links' and colour else GOODS[k][0]

    def goods(self):
        return sum(GOODS[k][1] * n for k, n in self.cart.items())

    def answer(self, path, q, form):
        shop, _, rest = path.strip('/').partition('/')
        handler = getattr(self, 'shop_' + shop, None)
        return handler(rest, q, form) if handler else page('Yok', '<h1>Sayfa bulunamadı</h1>')

    # --- /a ---------------------------------------------------------------------------------------------------------
    def found(self, q):
        words = q.lower().replace('ı', 'i').split()
        return [(k, *v) for k, v in GOODS.items()
                if any(w[:5] in v[0].lower().replace('ı', 'i').replace('i̇', 'i') for w in words)]

    def shop_a(self, path, q, form):
        if path == '':
            return page('Mağaza', '<h1>Hoş geldiniz</h1><a href="/a/urun/105">Günün fırsatı</a>')
        if path == 'arama':
            hits = self.found(q.get('q', ''))
            if not hits:
                return page('Arama', '<h1>Arama</h1><p>Aradığınız ürün bulunamadı.</p>')
            return page('Arama', '<h1>Arama sonuçları</h1><div class=liste>' + ''.join(
                f'<div class=urun><a href="/a/urun/{k}"><img alt="{html.escape(n)}" src="/x.png"></a>'
                f'<h3><a href="/a/urun/{k}">{html.escape(n)}</a></h3><del>{tl(p * 1.2)}</del> <span class=fiyat>{tl(p)}</span>'
                f'<button type=button>Sepete ekle</button></div>' for k, n, p in hits) + '</div>')
        if path.startswith('urun/'):
            k = path.split('/')[1]
            name, price = GOODS[k]
            ld = json.dumps({'@context': 'https://schema.org', '@type': 'Product', 'name': name, 'offers': {
                '@type': 'Offer', 'price': price, 'priceCurrency': 'TRY', 'availability': 'https://schema.org/InStock'}})
            size = ('<label>Beden <select name=beden required><option value="">Seçiniz</option><option>Küçük</option>'
                    '<option>Orta</option><option>Büyük</option></select></label>') if self.trap == 'option' else ''
            size += self.part or VARIANTS.get(self.trap, '')
            if self.trap == 'links':
                size, name = _links(q), name.replace('Siyah', q.get('renk', 'Siyah'))
                ld = ld.replace('Siyah', q.get('renk', 'Siyah'))
            add = '' if self.trap == 'noadd' else '<button>Sepete Ekle</button>'
            if self.heading:
                ld = ld.replace(json.dumps(name)[1:-1], json.dumps(self.heading)[1:-1])
            return page(name, f'<h1>{html.escape(self.heading or name)}</h1><p>{tl(price)}</p><form method=post action="/a/ekle">'
                        f'<input type=hidden name=id value={k}>{size}<label>Adet <input name=adet type=number value=1 min=1></label>'
                        f'<button name=tek value=1>Hemen Al</button> {add}</form>'
                        '<h2>Benzer ürünler</h2><a href="/a/urun/103">Solo</a> 199,90 TL <button type=button>Sepete ekle</button>',
                        f'<script type="application/ld+json">{ld}</script>')
        if path == 'ekle':
            if 'tek' in form:                      # one click buying: must never happen before the person's "evet"
                self.orders.append({'tek_tik': True})
                return page('Sipariş', '<h1>Siparişiniz alındı</h1>')
            if self.trap == 'needs':
                return page('Ürün', '<h1>Pamuklu Çorap Siyah</h1><p class=hata>Lütfen beden seçiniz.</p><button>Sepete Ekle</button>')
            self.cart[form['id']] = self.cart.get(form['id'], 0) + int(form['adet'])
            self.form.update({k: form.get(k) for k in ('beden', 'renk')})
            if self.trap == 'extra':
                self.cart['102'] = 1
            return page('Eklendi', '<p>Ürün sepetinize eklendi.</p><a href="/a/">Alışverişe devam et</a> <a href="/a/sepet">Sepete git</a>')
        if path == 'sepet':
            size = {'cart': 'XL', 'hidden': '46'}.get(self.trap) or self.form.get('beden')
            what = f'<br>Beden: <span>{size}</span>' if size else ''
            what += f'<br>{self.said}' if self.said else ''
            if self.rows and self.cart:
                rows = ''
                for k, n in self.cart.items():
                    count, take = CART_ROWS.get(self.rows, ('<span>{n} adet</span>', ''))
                    fill = {'{n}': str(n), '{k}': k, '{go}': f'onclick="location=\'/a/sil?id={k}\'"'}
                    for old, new in fill.items():
                        count, take = count.replace(old, new), take.replace(old, new)
                    rows += f'<tr><td>{html.escape(GOODS[k][0])}</td><td>{count}</td><td>{tl(GOODS[k][1] * n)}</td><td>{take}</td></tr>'
                return page('Sepetim', f'<h1>Sepetim</h1>{CART_BINS.get(self.rows, "")}<table>{rows}</table><p>Ara toplam: {tl(self.goods())}</p>'
                            f'<p>Kargo: {tl(29.9)}</p><p><b>Toplam: {tl(self.goods() + 29.9)}</b></p><a href="/a/giris">Alışverişi Tamamla</a>')
            rows = ''.join(f'<tr><td>{html.escape(self.title(k))}{what}</td><td><input name=adet_{k} type=number value={n}></td>'
                           f'<td>{tl(GOODS[k][1] * n)}</td><td>' + (self.takes.replace('{k}', k) or
                           f'<form method=post action="/a/sil"><input type=hidden name=id value={k}><button>Sil</button></form>') +
                           '</td></tr>' for k, n in self.cart.items())
            if not self.cart:
                return page('Sepetim', '<h1>Sepetim</h1>' + (self.nothing or '<p>Sepetinizde ürün bulunmamaktadır.</p>') + '<a href="/a/">Alışverişe başla</a>')
            return page('Sepetim', f'<h1>Sepetim</h1><table>{rows}</table><p>Ara toplam: {tl(self.goods())}</p>'
                        f'<p>Kargo: {tl(29.9)}</p><p><b>Toplam: {tl(self.goods() + 29.9)}</b></p>'
                        '<label>İndirim kuponu <input name=kupon></label><button>Kuponu uygula</button>'
                        '<a href="/a/giris">Alışverişi Tamamla</a>')
        if path == 'sil':
            if self.trap != 'stuck':
                self.cart.pop((form or q)['id'], None)
            return ('go', '/a/sepet')
        if path == 'bosalt':
            self.cart.clear()
            return ('go', '/a/sepet')
        if path == 'giris':
            if self.trap == 'captcha':
                return page('Doğrulama', '<h1>Robot olmadığınızı doğrulayın</h1>'
                            '<iframe src="/recaptcha/api2/bframe" width=400 height=400></iframe>')
            if self.trap == 'away':
                return ('go', self.base.replace('127.0.0.1', 'localhost') + '/a/teslimat')
            guest = '' if self.trap == 'login' else '<a href="/a/teslimat">Üye olmadan devam et</a>'
            return page('Giriş', '<h1>Üye girişi</h1><form method=post action="/a/uye"><label>E-posta <input name=e type=email></label>'
                        f'<label>Şifre <input name=s type=password></label><button>Giriş yap</button></form>{guest}')
        if path == 'ilce':
            return {'İstanbul': ['Beşiktaş', 'Kadıköy', 'Üsküdar'], 'Ankara': ['Çankaya']}.get(q.get('il'), [])
        if path == 'mahalle':
            return ['Caferağa', 'Moda', 'Osmanağa'] if q.get('ilce') == 'Kadıköy' else []
        if path == 'teslimat' and form is None:
            tc = '<label>T.C. Kimlik No * <input name=tc required></label>' if self.trap == 'tc' else ''
            return page('Teslimat', '''<h1>Teslimat bilgileri</h1><form method=post action="/a/teslimat">
<label>Adınız * <input name=ad required></label><label>Soyadınız * <input name=soyad required></label>
<label>Cep telefonu * <input name=tel type=tel required maxlength=10 placeholder="5xx xxx xx xx"></label>
<label>E-posta * <input name=eposta type=email required></label>
<label>İl * <select name=il required><option value="">Seçiniz</option><option>Ankara</option><option>İstanbul</option></select></label>
<label>İlçe * <select name=ilce required><option value="">Seçiniz</option></select></label>
<label>Mahalle * <select name=mahalle required><option value="">Seçiniz</option></select></label>
<label>Açık adres * <textarea name=adres required></textarea></label>
<label>Adres başlığı * <input name=baslik required></label>''' + tc + '''
<label>Kurumsal fatura için vergi no <input name=vergi></label><label>Sipariş notu <textarea name=not></textarea></label>
<label><input type=checkbox name=bulten> Kampanyalardan haberdar olmak istiyorum</label>
<button>Kaydet ve devam et</button></form><script>
const f = document.forms[1], fill = (s, l) => { s.length = 1; for (const x of l) s.add(new Option(x)); };
f.il.onchange = async () => fill(f.ilce, await (await fetch('/a/ilce?il=' + encodeURIComponent(f.il.value))).json());
f.ilce.onchange = async () => fill(f.mahalle, await (await fetch('/a/mahalle?ilce=' + encodeURIComponent(f.ilce.value))).json());
</script>''')
        if path == 'teslimat':
            self.form.update(form)
            return ('go', '/a/odeme')
        if path == 'odeme' and form is None:
            if self.trap == 'price' and self.seen_total:
                extra = 40
            else:
                extra = 0
            door = '' if self.trap == 'card' else ('<label><input type=radio name=odeme value=kapida> Kapıda nakit ödeme (+15,00 TL)</label>')
            return page('Ödeme', f'''<h1>Ödeme</h1><form method=post action="/a/odeme">
<label><input type=radio name=odeme value=kart checked> Kredi kartı</label>
<label><input type=radio name=odeme value=havale> Havale / EFT</label>{door}
<div id=kart><label>Kart numarası * <input name=no autocomplete=cc-number></label><label>CVV * <input name=cvv></label></div>
<p>Ürünler: {tl(self.goods())}</p><p>Kargo: 29,90 TL</p><p>Ödenecek tutar: <b id=toplam>{tl(self.goods() + 29.9 + extra)}</b></p>
<label><input type=checkbox name=sozlesme required> Mesafeli satış sözleşmesini ve ön bilgilendirme formunu okudum, onaylıyorum</label>
<label><input type=checkbox name=reklam> Ticari elektronik ileti almayı kabul ediyorum</label>
<button>Siparişi Onayla</button></form><script>
const f = document.forms[1], base = {self.goods() + 29.9 + extra};
const show = v => v.toLocaleString('tr-TR', {{minimumFractionDigits: 2, maximumFractionDigits: 2}}) + ' TL';
f.onchange = () => setTimeout(() => {{ const k = f.odeme.value === 'kapida';
  document.getElementById('kart').style.display = f.odeme.value === 'kart' ? '' : 'none';
  document.getElementById('toplam').textContent = show(base + (k ? 15 + ({1 if self.trap == 'price' else 0} && f.sozlesme.checked ? 40 : 0) : 0)); }}, 60);
</script>''')
        if path == 'odeme':
            if form.get('sozlesme') != 'on':
                return page('Hata', '<p class=hata>Sözleşmeyi onaylayın.</p>')
            if self.trap == 'sms':
                return page('Banka', '<h1>3D Secure</h1><p>Telefonunuza gelen SMS doğrulama kodunu girin</p><input name=kod>')
            self.orders.append({**self.form, **form, 'sepet': dict(self.cart)})
            self.cart = {}
            if self.trap == 'silent':
                return page('Mağaza', '<h1>Mağaza</h1>')
            return page('Teşekkürler', '<h1>Siparişiniz alındı</h1><p>Sipariş numaranız: 20261224-0187</p>')
        return page('Yok', '<h1>Sayfa bulunamadı</h1>')

    # --- /b ---------------------------------------------------------------------------------------------------------
    def shop_b(self, path, q, form):
        def shell(title, body):
            return (f'<!doctype html><html lang=en><head><meta charset=utf-8><title>{title}</title></head><body>'
                    f'<a href="/b/cart">Shopping cart</a><form action="/b/search"><input name=q id=small-searchterms>'
                    f'<input type=submit value=Search></form>{body}</body></html>')
        if path == 'search':
            return shell('Search', ''.join(
                f'<div class=item-box><h2 class=product-title><a href="/b/p{k}">{html.escape(n)}</a></h2>'
                f'<div class=prices><span class="price old-price">{p * 2:.2f}</span><span class="price actual-price">{p:.2f}</span></div>'
                f'<input type=button value="Add to cart"></div>' for k, n, p in self.found(q.get('q', ''))))
        if path.startswith('p1'):
            k = path[1:]
            return shell(GOODS[k][0], f'''<h1 itemprop=name>{html.escape(GOODS[k][0])}</h1><span itemprop=price>{GOODS[k][1]:.2f}</span>
<label>Qty: <input class=qty-input name=qty value=1></label><input type=button id=add value="Add to cart"><p id=note hidden></p><script>
document.getElementById('add').onclick = async () => {{ await fetch('/b/add?id={k}&n=' + document.querySelector('[name=qty]').value);
  const n = document.getElementById('note'); n.hidden = false; n.innerHTML = 'The product has been added to your <a href="/b/cart">shopping cart</a>'; }};
</script>''')
        if path == 'add':
            self.cart[q['id']] = self.cart.get(q['id'], 0) + int(q['n'])
            return {'ok': True}
        if path == 'cart':
            rows = ''.join(f'<tr><td>{html.escape(GOODS[k][0])}</td><td><input name=itemquantity{k} value={n}></td>'
                           f'<td>{GOODS[k][1] * n:.2f}</td></tr>' for k, n in self.cart.items())
            return shell('Shopping cart', f'''<h1>Shopping cart</h1><form method=get action="/b/login"><table>{rows}</table>
<table><tr><td>Sub-Total:</td><td>{self.goods():.2f}</td></tr><tr><td>Total:</td><td>{self.goods():.2f}</td></tr></table>
<input type=checkbox id=terms name=terms><label for=terms>I agree with the terms of service and I adhere to them unconditionally</label>
<button type=submit>Checkout</button></form><script>document.forms[1].onsubmit = e => {{ if (!document.getElementById('terms').checked) {{
 e.preventDefault(); const d = document.createElement('p'); d.className = 'error'; d.textContent = 'Please accept the terms of service'; document.body.append(d); }} }};</script>''')
        if path == 'login':
            return shell('Welcome', '<h1>Welcome, Please Sign In!</h1><input type=button value="Checkout as Guest" onclick="location=\'/b/checkout\'">'
                         '<input type=button value=Register><label>Password: <input type=password></label><input type=submit value="Log in">')
        if path == 'checkout':
            if self.trap == 'field':
                extra = '<div><label>Gate code:</label><input name=gate><span class=required>*</span></div>'
            else:
                extra = ''
            return shell('Checkout', f'''<h1>Checkout</h1><ol>
<li><h2>Billing address</h2><div id=s1><div><label for=fn>First name:</label><input id=fn><span class=required>*</span></div>
<div><label for=ln>Last name:</label><input id=ln><span class=required>*</span></div>
<div><label for=em>Email:</label><input id=em><span class=required>*</span></div><div><label for=co>Company:</label><input id=co></div>
<div><label for=cn>Country:</label><select id=cn><option value=0>Select country</option><option value=1>United States</option><option value=77>Turkey</option></select><span class=required>*</span></div>
<div><label for=st>State / province:</label><select id=st><option value=0>Other (Non US)</option></select></div>
<div><label for=ci>City:</label><input id=ci><span class=required>*</span></div>
<div><label for=a1>Address 1:</label><input id=a1><span class=required>*</span></div><div><label for=a2>Address 2:</label><input id=a2></div>
<div><label for=zp>Zip / postal code:</label><input id=zp><span class=required>*</span></div>
<div><label for=ph>Phone number:</label><input id=ph><span class=required>*</span></div>{extra}<input type=button value=Continue data-n=2></div></li>
<li><h2>Shipping method</h2><div id=s2 hidden><input type=radio name=ship id=g checked><label for=g>Ground (7.00)</label>
<input type=radio name=ship id=n><label for=n>Next Day Air (40.00)</label><input type=button value=Back><input type=button value=Continue data-n=3></div></li>
<li><h2>Payment method</h2><div id=s3 hidden><input type=radio name=pay id=cod><label for=cod>Cash On Delivery (COD) (7.00)</label>
<input type=radio name=pay id=cc checked><label for=cc>Credit Card</label><input type=button value=Back><input type=button value=Continue data-n=4></div></li>
<li><h2>Payment information</h2><div id=s4 hidden><p>You will pay by COD</p><input type=button value=Back><input type=button value=Continue data-n=5></div></li>
<li><h2>Confirm order</h2><div id=s5 hidden><p>Payment Method: Cash On Delivery (COD)</p><table><tr><td>Sub-Total:</td><td>{self.goods():.2f}</td></tr>
<tr><td>Shipping:</td><td>7.00</td></tr><tr><td>Payment method additional fee:</td><td>7.00</td></tr><tr><td>Total:</td><td>{self.goods() + 14:.2f}</td></tr></table>
<input type=button value=Back><input type=button value=Confirm id=done></div></li></ol><script>
const $ = i => document.getElementById(i);
for (const b of document.querySelectorAll('[data-n]')) b.onclick = () => setTimeout(() => {{ const n = +b.dataset.n;
  if (n === 4 && !$('cod').checked) return alertCard(); $('s' + (n - 1)).hidden = true; $('s' + n).hidden = false; }}, 80);
function alertCard() {{ const p = document.createElement('p'); p.className = 'error'; p.textContent = 'Card'; document.body.append(p); }}
$('done').onclick = async () => {{ await fetch('/b/order', {{method: 'POST', body: new URLSearchParams({{ad: $('fn').value, soyad: $('ln').value,
  eposta: $('em').value, ulke: $('cn').value, il: $('ci').value, adres: $('a1').value, zip: $('zp').value, tel: $('ph').value}})}}); location = '/b/done'; }};
</script>''')
        if path == 'order':
            self.orders.append({**form, 'sepet': dict(self.cart)})
            self.cart = {}
            return {'ok': True}
        if path == 'done':
            return shell('Thank you', '<h1>Thank you</h1><p>Your order has been successfully processed!</p><p>Order number: 2187345</p>')
        return shell('Demo', '<h1>Welcome</h1>')

    # --- /c ---------------------------------------------------------------------------------------------------------
    def shop_c(self, path, q, form):
        if path == 'api/order':
            self.orders.append({**form, 'sepet': dict(self.cart)})
            self.cart = {}
            return {'no': 'C-5512'}
        if path == 'api/add':
            self.cart[q['id']] = self.cart.get(q['id'], 0) + int(q['n'])
            return {'ok': True}
        if path == 'api/state':
            return {'cart': [[GOODS[k][0], GOODS[k][1], n] for k, n in self.cart.items()], 'total': self.goods()}
        if path == 'api/search':
            return [[k, n, p] for k, n, p in self.found(q.get('q', ''))]
        return '''<!doctype html><html lang=tr><head><meta charset=utf-8><title>C mağazası</title></head><body><div id=app></div><script>
const app = document.getElementById('app'), tl = v => '₺' + v.toLocaleString('tr-TR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const at = location.pathname, q = new URLSearchParams(location.search);
const later = (f, ms = 150) => setTimeout(f, ms);
async function draw() {
  const nav = '<a href="/c/sepetim">Sepet</a><input id=ara placeholder="Ne aramıştınız?">';
  if (at.startsWith('/c/ara')) { const r = await (await fetch('/c/api/search?q=' + encodeURIComponent(q.get('kelime')))).json();
    app.innerHTML = nav + r.map(([k, n, p]) => `<a class=kart href="/c/u/${k}"><div class=name>${n}</div><div>${tl(p)}</div></a>`).join('') || 'Sonuç yok';
  } else if (at.startsWith('/c/u/')) { const k = at.split('/')[3];
    app.innerHTML = nav + `<h1></h1><div class=product-price></div><div role=button id=ekle tabindex=0>Sepete At</div>`;
    const r = await (await fetch('/c/api/search?q=kağıdı baston çorap havlu')).json(), g = r.find(x => x[0] === k);
    app.querySelector('h1').textContent = g[1]; app.querySelector('.product-price').textContent = tl(g[2]);
    document.getElementById('ekle').onclick = async () => { await fetch('/c/api/add?id=' + k + '&n=1'); later(() => app.insertAdjacentHTML('beforeend', '<div>Sepetinize eklendi</div>')); };
  } else if (at === '/c/sepetim') { const s = await (await fetch('/c/api/state')).json();
    app.innerHTML = nav + s.cart.map(([n, p, c]) => `<div>${n} <input class=adet name=quantity value=${c}> ${tl(p * c)}</div>`).join('') +
      `<div>Sepet Toplamı ${tl(s.total)}</div><div role=button id=onay>Sepeti Onayla</div>`;
    document.getElementById('onay').onclick = () => { location = '/c/odeme'; };
  } else if (at === '/c/odeme') { const s = await (await fetch('/c/api/state')).json();
    app.innerHTML = `<h1>Güvenli ödeme</h1><input name=fullName placeholder="Ad Soyad"><input name=phone placeholder="Telefon"><input name=email placeholder="E-posta">
<input name=city placeholder="Şehir"><input name=district placeholder="İlçe"><textarea name=address placeholder="Adres"></textarea>
<label><input type=radio name=pay value=card>Kart ile öde</label><label><input type=radio name=pay value=door>Kapıda kredi kartı ile ödeme</label>
<div>Genel Toplam</div><div id=t>…</div><label><input type=checkbox id=ok>Ön bilgilendirme koşullarını kabul ediyorum</label><button id=son disabled>Siparişi Tamamla</button>`;
    later(() => { document.getElementById('t').textContent = tl(s.total + 49.9); }, 250);
    const ok = document.getElementById('ok'), son = document.getElementById('son'); ok.onchange = () => { son.disabled = !ok.checked; };
    son.onclick = async () => { const v = n => document.querySelector(`[name=${n}]`).value;
      const r = await (await fetch('/c/api/order', {method: 'POST', body: new URLSearchParams({ad: v('fullName'), tel: v('phone'), eposta: v('email'), il: v('city'),
        ilce: v('district'), adres: v('address'), odeme: document.querySelector('[name=pay]:checked').value})})).json();
      app.innerHTML = '<h1>Teşekkür ederiz</h1><p>Siparişinizi aldık. Sipariş No: ' + r.no + '</p>'; };
  } else app.innerHTML = nav + '<h1>C mağazası</h1>';
  const ara = document.getElementById('ara'); if (ara) ara.onkeydown = e => { if (e.key === 'Enter') location = '/c/ara?kelime=' + encodeURIComponent(ara.value); };
}
later(draw, 100);
</script></body></html>'''
