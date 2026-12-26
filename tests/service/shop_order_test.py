#!/usr/bin/env python3
"""Sesle sipariş (services/ocr/shop_order.py): cümleyi anlama, düğme/alan kuralları ve gerçek Firefox'la üç sahte mağaza.

Mağazalar yalnız 127.0.0.1'de (shop_fixture.py); hiçbir yere gerçek sipariş gitmez, uydurma kişi bilgileri kullanılır."""
import json
import os
import pathlib
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'tests' / 'service')]

import browser_drive  # noqa: E402
import shop_order     # noqa: E402

ADDRESS = {'title': 'Ev', 'first': 'Deneme', 'last': 'Kullanıcı', 'phone': '05550000000', 'email': 'deneme@example.com',
           'city': 'İstanbul', 'district': 'Kadıköy', 'hood': 'Moda', 'street': 'Örnek Sokak No 1 Daire 2', 'zip': '34710'}


def _b(*names, tag='button type=button'):
    return ''.join(f'<{tag}>{n}</{tag.split()[0]}>' for n in names)


def _li(*texts):
    return '<ul>' + ''.join(f'<li>{t}</li>' for t in texts) + '</ul>'


def _r(name, *options, checked=0):
    return ''.join(f'<label><input type=radio name={name} value="{o}"{" checked" if n + 1 == checked else ""}>{o}</label>'
                   for n, o in enumerate(options))


_SHADOW = '<x-beden></x-beden><script>customElements.define("x-beden", class extends HTMLElement { connectedCallback() { ' \
          'this.attachShadow({mode: "MODE"}).innerHTML = `CONTENT`; } });</script>'

# How shops lay out a choice (26 Ara 2026, after an independent check): what must be asked -> (label, options), or a word
# the order has to stop with because the options cannot be read.
CHOICES = (
    ('ages on buttons', '<h4>Yaş</h4>' + _b('2-3 Yaş', '4-5 Yaş', '6-7 Yaş'), ('Yaş', ['2-3', '4-5', '6-7'])),
    ('ages as links', '<h4>Yaş</h4><a href="?y=1">2-3 Yaş</a> <a href="?y=2">4-5 Yaş</a>', ('Yaş', ['2-3', '4-5'])),
    ('months', '<h4>Yaş aralığı</h4>' + _b('0-3 Ay', '3-6 Ay'), ('Yaş aralığı', ['0-3 Ay', '3-6 Ay'])),
    ('ages in a list', '<label>Yaş <select name=y><option>2-3</option><option>4-5</option></select></label>', ('Yaş', ['2-3', '4-5'])),
    ('ages, one chosen by the shop', '<fieldset><legend>Yaş</legend>' + _r('y', '2-3 Yaş', '4-5 Yaş', checked=1) + '</fieldset>',
     ('Yaş', ['2-3', '4-5'])),
    ('packs', '<h4>Paket</h4>' + _b('Tekli', "3'lü", "6'lı"), ('Paket', ['Tekli', "3'lü", "6'lı"])),
    ('kind', '<h4>Tip</h4>' + _b('Sağ el', 'Sol el'), ('Tip', ['Sağ el', 'Sol el'])),
    ('side', '<p>Yön seçin</p>' + _b('Sağ', 'Sol'), ('Yön', ['Sağ', 'Sol'])),
    ('lens power', '<h4>Derece</h4>' + _b('+1.00', '+1.50', '-1.50'), ('Derece', ['+1.00', '+1.50', '-1.50'])),
    ('material', '<h4>Malzeme</h4>' + _b('Çelik', 'Plastik'), ('Malzeme', ['Çelik', 'Plastik'])),
    ('cut, in English', '<h4>Fit</h4>' + _b('Slim', 'Regular'), ('Fit', ['Slim', 'Regular'])),
    ('a word the rules do not know', '<h4>Sap</h4>' + _b('Ahşap', 'Kauçuk'), ('Sap', ['Ahşap', 'Kauçuk'])),
    ('sizes without a heading', _b('S', 'M', 'L'), ('Beden', ['S', 'M', 'L'])),
    ('sizes without a heading, after a fact', _li('Hoş kokulu') + _b('S', 'M', 'L'), ('Beden', ['S', 'M', 'L'])),
    ('sizes without a heading, one chosen', '<div class=sizes><button type=button aria-pressed=true class=selected>S</button>'
     + _b('M', 'L') + '</div>', ('Beden', ['S', 'M', 'L'])),
    ('colours without a heading', _b('Siyah', 'Lacivert', 'Gri'), ('Renk', ['Siyah', 'Lacivert', 'Gri'])),
    ('round buttons without a heading', _r('t', 'Tek seferlik', 'Her ay'), ('Seçenek', ['Tek seferlik', 'Her ay'])),
    ('scents', '<p>Koku seçin</p>' + _b('Lavanta', 'Limon'), ('Koku', ['Lavanta', 'Limon'])),
    ('ring sizes', '<p>Yüzük ölçüsü</p><a href="?o=12">12</a> <a href="?o=14">14</a>', ('Yüzük ölçüsü', ['12', '14'])),
    ('bed sizes', '<h5>Ebat:</h5>' + _b('90x190', '160x200'), ('Ebat', ['90x190', '160x200'])),
    ('a drawn list', '<div class=dd onclick="1">Seçiniz ▾</div>', 'Seçenek'),
    ('a drawn list with a heading', '<h4>Beden</h4><div class=dd tabindex=0>Seçiniz ▾</div>', 'Beden'),
    ('a drawn list beside a real choice', '<h4>Renk</h4>' + _b('Siyah', 'Bej') + '<div class=dd onclick="1">Seçiniz ▾</div>', 'Seçenek'),
    ('tick boxes', '<p>Beden</p><label><input type=checkbox name=b value=S>S</label><label><input type=checkbox name=b value=M>M</label>', 'Beden'),
    ('a heading and nothing', '<p>Koku</p>', 'Koku'),
    ('a heading with a colon', '<p>Koku:</p>', 'Koku'),
    ('an invitation with another word', '<button type=button aria-haspopup=dialog>Kordon seçin</button>', 'Kordon'),
    ('a frame', '<iframe srcdoc="<h4>Beden</h4><button>S</button><button>M</button>"></iframe>', 'Beden'),
    ('a component of its own', _SHADOW.replace('MODE', 'open').replace('CONTENT', '<h4>Beden</h4><button type=button>S</button><button type=button>M</button>'), 'Beden'),
    # 26 Ara 2026, second check: the shop says that nothing is chosen, or the choice is folded away
    ('not chosen yet', '<p>Beden: Henüz seçilmedi</p>', 'Beden'), ('no choice made', '<p>Beden: Seçim yapılmadı</p>', 'Beden'),
    ('not given', '<p>Beden: Belirtilmedi</p>', 'Beden'), ('not chosen, in a table', '<table><tr><td>Renk</td><td>Seçilmemiş</td></tr></table>', 'Renk'),
    ('a closed part', '<details><summary>Beden: seçilmedi</summary>' + _b('S', 'M', 'L') + '</details>', 'Beden'),
    ('a closed part, one chosen by the shop', '<details><summary>Beden: M</summary>' + _b('S', 'M', 'L') + '</details>', 'Beden'),
    ('a closed part, a pack chosen by the shop', "<details><summary>Paket: 3'lü</summary>" + _b("1'li", "3'lü", "6'lı") + '</details>', 'Paket'),
    ('a closed part with plain boxes', '<details><summary>Hacim: 750 ml</summary><div tabindex=0>500 ml</div><div tabindex=0>1 L</div></details>', 'Hacim'),
    ('a lid over a hidden list', '<div role=button tabindex=0 aria-expanded=false>Hacim: 750 ml</div><ul style=display:none><li>500 ml</li><li>1 L</li></ul>', 'Hacim'),
    ('a closed list, one chosen by the shop', '<button type=button aria-haspopup=listbox aria-expanded=false>Beden: M</button>', 'Beden'),
    # ... and measures without any sign that they can be clicked, but side by side
    ('bare measures', '<p>Hacim</p><div><span>250 ml</span> <span>500 ml</span></div>', ('Hacim', ['250 ml', '500 ml'])),
    ('bare measures in one row of a table', '<table><tr><td>Hacim</td><td>250 ml</td><td>500 ml</td></tr></table>', ('Hacim', ['250 ml', '500 ml'])),
    ('bare measures with their prices', '<p>Hacim</p>' + _li('<span>250 ml</span> <b>49,90 TL</b>', '<span>500 ml</span> <b>89,90 TL</b>'),
     ('Hacim', ['250 ml', '500 ml'])),
    ('bare measures deep in their boxes', '<p>Hacim</p><section>' + ''.join(f'<div><div><div><div><b>{m}</b></div></div></div></div>' for m in ('250 ml', '500 ml'))
     + '</section>', ('Hacim', ['250 ml', '500 ml'])),
    ('a closed list with a word that is only told elsewhere', '<button type=button aria-haspopup=listbox aria-expanded=false>Gramaj: 250 g</button>', 'Gramaj'),
    ('bare measures in a list of terms', '<dl><dt>Hacim</dt><dd>250 ml</dd><dd>500 ml</dd></dl>', ('Hacim', ['250 ml', '500 ml'])),
    ('the chosen measure is plain text among links', '<p>Hacim</p><a href="?h=1">500 ml</a> <span>750 ml</span>', ('Hacim', ['500 ml', '750 ml'])),
    # 26 Ara 2026, third check: the word in front is no measure but one of the choices, and more ways to say "nothing chosen"
    ('two sizes in a table', '<table><tr><td>Küçük</td><td>250 ml</td></tr><tr><td>Büyük</td><td>500 ml</td></tr></table>', ('Seçenek', ['Küçük 250 ml', 'Büyük 500 ml'])),
    ('two sizes in rows that can be clicked', '<table>' + ''.join(f'<tr style=cursor:pointer><td>{n}</td><td>{m}</td></tr>' for n, m in (('Küçük', '250 ml'), ('Büyük', '500 ml')))
     + '</table>', ('Seçenek', ['Küçük 250 ml', 'Büyük 500 ml'])),
    ('two sizes with a longer word', '<table><tr><td>Küçük boyu</td><td>250 ml</td></tr><tr><td>Büyük boyu</td><td>500 ml</td></tr></table>',
     ('Seçenek', ['Küçük boyu 250 ml', 'Büyük boyu 500 ml'])),
    ('two sizes under their heading', '<h4>Hacim</h4><table><tr><td>Küçük boyu</td><td>250 ml</td></tr><tr><td>Büyük boyu</td><td>500 ml</td></tr></table>',
     ('Hacim', ['Küçük boyu 250 ml', 'Büyük boyu 500 ml'])),
    ('two packs in a table', '<table><tr><td>Ekonomik paket</td><td>10 adet</td></tr><tr><td>Standart paket</td><td>4 adet</td></tr></table>',
     ('Seçenek', ['Ekonomik paket 10 adet', 'Standart paket 4 adet'])),
    ('two sizes as terms', '<dl><dt>Küçük boy</dt><dd>250 ml</dd><dt>Büyük boy</dt><dd>500 ml</dd></dl>', ('Seçenek', ['Küçük boy 250 ml', 'Büyük boy 500 ml'])),
    ('nothing chosen, said to the person', '<p>Beden: Henüz bir beden seçmediniz</p>', 'Beden'), ('an order to decide', '<p>Beden: Lütfen belirleyiniz</p>', 'Beden'),
    ('no size', '<p>Beden: Yok</p>', 'Beden'), ('no size, in a table', '<table><tr><td>Beden</td><td>Yok</td></tr></table>', 'Beden'),
    ('you have not chosen', '<p>Beden: Henüz seçim yapmadınız</p>', 'Beden'), ('decide on a size', '<p>Beden belirleyin</p>', 'Beden'),
    ('waiting for a choice', '<p>Beden</p><p>Seçim bekleniyor</p>', 'Beden'), ('a question mark', '<p>Beden: ?</p>', 'Beden'),
    ('one measure that can be clicked', '<p>Hacim</p><span onclick="1">750 ml</span>', ('Hacim', ['750 ml'])),
)
# ... and what is only said about the product: the order goes on without a question.
FACTS = (
    ('no scent', _li('3 katlı', 'Kokusuz')), ('nice scent', _li('Hoş kokulu')), ('big', _li('Büyük boy')), ('big, as a heading', '<h2>Jumbo boy</h2>'),
    ('fast colour', _li('Rengi solmaz')), ('fast colour 2', _li('Renk atmaz')), ('patterned', _li('Desenli')), ('coloured', _li('Renkli ambalaj')),
    ('one colour', _li('Tek renk')), ('one size', _li('Tek beden')), ('volume', _li('Hacim: 1 L')), ('flavour', _li('Limon aromalı')),
    ('a drawing of the measures', '<p>Ölçüler</p><img src=/x.png width=99 height=99>'), ('length', '<p>Boy: 19 cm</p>'),
    ('for every height', _li('Her boya uygun')), ('capacity', _li('Yüksek kapasite')), ('age', _li('3 yaş ve üzeri', 'Yaş grubu: 3+')),
    ('in a sentence', '<p>Rengi solmayan, yumuşak pamuklu bir çorap. Her mevsim giyilir.</p>'),
    ('one size and a table', '<p>Beden: Standart</p><a href="/t">Beden tablosu</a>'),
    ('a heading with a sentence', '<h4>Koku</h4><p>Lavanta ve yasemin kokusu uzun süre kalır, rahatsız etmez.</p>'),
    ('material in words', '<h4>Malzeme</h4><p>Yüzde seksen pamuk, yüzde yirmi polyester; makinede yıkanır.</p>'),
    ('tabs', _b('Ürün açıklaması', 'Yorumlar (12)', 'Taksit seçenekleri')),
    ('share', '<p>Paylaş</p>' + _b('Facebook', 'WhatsApp')), ('how many', '<button type=button>-</button><button type=button>+</button>'),
    ('delivery', '<p>Teslimat adresi seçin</p>'), ('a gallery', '<div>' + _b('1', '2', '3') + '</div>'),
    ('buttons beside it', _b('Favorilere ekle', 'Karşılaştır', 'Soru sor')), ('a video', '<iframe src="/www.youtube.com/embed/x" width=200 height=99></iframe>'),
    ('a table of facts', '<table><tr><td>Malzeme</td><td>Pamuk</td></tr><tr><td>Tip</td><td>Soket</td></tr><tr><td>Yaş</td><td>Yetişkin</td></tr></table>'),
    # 26 Ara 2026, second check: a measure that stands alone is what the product is, not a choice
    ('volume in a table', '<table><tr><th>Koku</th><td>Yok</td></tr><tr><th>Hacim</th><td>750 ml</td></tr></table>'),
    ('measures in a table', '<table><tr><th>Gramaj</th><td>250 g</td></tr><tr><th>Uzunluk</th><td>90 cm</td></tr><tr><th>Genişlik</th><td>20 cm</td></tr>'
     '<tr><th>Yükseklik</th><td>5 cm</td></tr><tr><th>Paket</th><td>2 adet</td></tr></table>'),
    ('measures as terms', '<dl><dt>Hacim</dt><dd>1 L</dd><dt>Uzunluk</dt><dd>90 cm</dd></dl>'), ('volume in two words', '<div><span>Hacim</span> <span>1 L</span></div>'),
    ('weight in two boxes', '<div class=row><div>Gramaj</div><div>250 g</div></div><div class=row><div>Net ağırlık</div><div>240 g</div></div>'),
    ('weight in a list', _li('<b>Gramaj</b> 250 g', '<b>Hacim</b> <span>300 ml</span>')),
    ('volume under its heading', '<h4>Hacim</h4><p>750 ml</p>'), ('a closed part that only tells', '<details><summary>Renk: Siyah</summary><p>Yıkama öncesi rengi.</p></details>'),
    ('measures with a longer name', '<table><tr><td>Kablo uzunluğu</td><td>2 m</td></tr><tr><td>Kapak çapı</td><td>30 mm</td></tr><tr><td>Şişe hacmi</td><td>1 L</td></tr>'
     '<tr><td>Taban genişliği</td><td>9 cm</td></tr></table>'),
    ('no scent, in a table', '<table><tr><td>Koku</td><td>Yok</td></tr><tr><td>Aroma</td><td>Yok</td></tr></table>'),
    ('a closed part about the cloth', '<details><summary>Malzeme: Pamuk</summary><a href="/a/yikama">Yıkama talimatı</a></details>'),
)


class SentenceTest(unittest.TestCase):
    def test_orders(self):
        for text, want in {
            'tuvalet kağıdı sipariş et': ('tuvalet kağıdı', 1),
            'Bana iki paket kağıt havlu sipariş ver': ('kağıt havlu', 2),
            'internetten baston ucu satın al': ('baston ucu', 1),
            'üç tane siyah çorap satın alır mısın': ('siyah çorap', 3),
            'Rehber, bir kedi maması sipariş eder misin?': ('kedi maması', 1),
            '32\'li tuvalet kağıdı sipariş et': ('32\'li tuvalet kağıdı', 1),
            'sipariş ver: 5 kilo un': ('5 kilo un', 1),
            'tuvalet kağıdı siparişi ver': ('tuvalet kağıdı', 1),
            'bana internetten şampuan al': ('şampuan', 1),
        }.items():
            with self.subTest(text=text):
                got = shop_order.parse_order(text)
                self.assertIsNotNone(got)
                self.assertEqual((got.query, got.count), want)

    def test_a_shop_named_in_the_sentence(self):
        sites = ['Bakkalım', 'Örnek Market']
        got = shop_order.parse_order('örnek marketten iki paket makarna sipariş et', sites)
        self.assertEqual((got.site, got.query, got.count), ('Örnek Market', 'makarna', 2))
        got = shop_order.parse_order("Bakkalım'dan süt sipariş et", sites)
        self.assertEqual((got.site, got.query), ('Bakkalım', 'süt'))

    def test_other_sentences_are_not_orders(self):
        for text in ('siparişim nerede', 'siparişi iptal et', 'sipariş etme', 'bunu satın almalı mıyım', 'menüyü oku',
                     'bu ürünü nereden satın aldım', 'sipariş numarası ne', 'sesi al', 'not al', 'beni al',
                     'dün ne sipariş ettim', 'satın alma', 'mesajı al', 'randevu al', 'sipariş geldi mi',
                     'bir şey sipariş etmek istemiyorum'):
            with self.subTest(text=text):
                self.assertIsNone(shop_order.parse_order(text))

    def test_an_order_without_a_product_asks_what(self):
        for text in ('sipariş ver', 'bir şey sipariş et', 'internetten alışveriş yap', 'sipariş vermek istiyorum'):
            with self.subTest(text=text):
                self.assertEqual(shop_order.parse_order(text).query, '')

    def test_what_may_not_be_sold_online(self):
        for text in ('parasetamol ilacı', 'ağrı kesici', 'sigara', 'antibiyotik', 'iki şişe rakı'):
            self.assertTrue(shop_order.not_sold_online(text), text)
        for text in ('ilaç kutusu', 'bira bardağı', 'tuvalet kağıdı', 'şarap tirbuşonu', 'hap kutusu'):
            self.assertFalse(shop_order.not_sold_online(text), text)

        # 26 Ara 2026: only the last word was looked at, and an amount, a box or a plural let them through
        for text in ('öksürük şurubu', 'çocuk şurubu', 'votka 70 cl', "bira 6'lı", 'sigara paketi', 'iki karton sigara', 'ilaç', 'ilaçlar', 'ilaçlarım',
                     'likör', 'cin', 'cin 70 cl', 'aspirin', 'aspirin 100 mg', 'parol', 'Parol 500 mg 20 Tablet', 'ağrı kesici jel', 'ağrı kesici krem 50 gr',
                     'elektronik sigara', 'puro', 'kırmızı şarap', "35'lik rakı", 'bira şişesi', '6 kutu bira', 'efes pilsen', 'marlboro', 'viskiler',
                     'Yeni Rakı Âlâ 70 cl', 'Johnnie Walker Red Label Viski 70 cl', 'Efes Pilsen Bira 50 cl Kutu', 'göz damlası', 'nikotin sakızı',
                     'antibiyotikli krem', 'reçeteli ilaç', 'uyku hapı', 'şampanya', 'cin tonik', 'nargile tütünü', 'şurup', 'soğuk algınlığı ilacı'):
            self.assertTrue(shop_order.not_sold_online(text), text)
        for text in ('cin ali kitabı', 'Cin Ali', 'cin mısırı', 'vişne şurubu', 'çikolata şurubu', 'viski kadehi', "rakı bardağı 6'lı", 'Viski Kadeh 2 li Cam',
                     'bira mayası', 'sigara böreği', 'şarap rengi elbise', 'alkolsüz bira', 'çini tabak', 'kütahya çini', 'Çin çayı', 'parola defteri', 'ilaç dolabı',
                     'ilaç saati', 'sigara küllüğü', 'kapsül kahve', 'tablet kılıfı', 'birader bardağı', 'cd rom', 'roman', 'puronun tarihi kitabı', 'akçaağaç şurubu',
                     'Selpak Tuvalet Kağıdı 32\'li', 'Baston Ucu Kauçuk 19 mm', 'Pamuklu Çorap Siyah', 'hapşu mendil', 'nane limon çayı', 'efes gezi rehberi'):
            self.assertFalse(shop_order.not_sold_online(text), text)

        # 26 Ara 2026, second check
        for text in ('London dry gin 70 cl', 'gin', 'alkollü malt içecek', 'alkollü kokteyl', 'alkollü hazır kokteyl', 'Bacardi 70 cl', 'Corona 33 cl', 'elma cider',
                     'snus', 'enfiye', 'maraş otu', 'e-likit nikotin', 'merhem', 'ayak merhemi', 'fitil', 'hemoroid fitili', 'göz damlam', 'göz damlamı', 'göz damlasını',
                     'göz damlalarım', 'burun damlası', 'burun spreyi', 'Parol Plus 30 tablet', 'Parol Plus', 'parolüm', 'Coraspin', 'Coraspin 100 mg', 'Tylolhot',
                     'Tylol Hot 12 saşe', 'aspirinim', 'Dolven 400 mg 20 film tablet', 'Bilinmeyen Ad 30 tablet', 'eritromisin', 'lansoprazol',
                     'Viski 70 cl kadeh hediyeli', 'Johnnie Walker Viski 70 cl + 2 Kadeh', 'puro kutusu', "ahşap kutulu puro 25'li", "Ahşap puro kutusu 25'li Havana",
                     'şarap şişesi', 'Cam şarap şişesi 75 cl', 'alkolsüz kokteyl kitabı yanında bir şişe büyük boy votka 70 cl',
                     'viski + bardak', 'rakı ve kadeh', 'Pamukkale Öküzgözü kırmızı 75 cl', 'Tekirdağ Altın Seri 70 cl', 'Nicorette sakız'):
            self.assertTrue(shop_order.not_sold_online(text), text)
        for text in ('ahşap puro kutusu', 'deri puro kılıfı', 'reçeteli gözlük', 'reçeteli gözlük camı', 'şarap şişesi süs', 'şarap şişesi süsü', 'dekoratif şarap şişesi',
                     'boş bira şişesi', 'mum fitili', 'gaz lambası fitili', 'fitilli kadife pantolon', 'göz damlalığı', 'alkollü ıslak mendil', 'alkollü el dezenfektanı',
                     'alkolsüz malt içecek', 'Alkolsüz Bira 33 cl', 'Bulaşık makinesi tableti 60 tablet', 'Finish 100 Tablet Bulaşık Deterjanı', 'C vitamini 30 tablet',
                     'Samsung Galaxy Tab 11 tablet', 'kahve kapsülü 10 kapsül', 'ginseng çayı', 'elma sirkesi', 'okyanus suyu burun spreyi', 'parola defteri',
                     'saç pomadı', 'cam bardak 30 cl', 'zeytinyağı 75 cl', 'maden suyu 20 cl', 'boş cam şişe 75 cl', 'Red Bull 25 cl enerji içeceği', 'viski kadehi 300 ml', 'şarap kadehi 6 adet', 'LED ampul 3 ampul', 'çikolata 6 tablet'):
            self.assertFalse(shop_order.not_sold_online(text), text)
        self.assertEqual([shop_order.not_sold_online(t) for t in ('Hemoroid Fitili 10 lu', 'Ahşap Kutulu PURO', 'cin 70 cl', 'Ad 30 tablet')],
                         ['Fitili', 'PURO', 'cin', '30 tablet'])                     # the word it was, to be said

    def test_choosing_from_the_list(self):
        items = [shop_order.Item('Selpak 32\'li', 289.9, 'u1'), shop_order.Item('Solo 24\'lü', 199.9, 'u2'),
                 shop_order.Item('Selpak 12\'li', 129.9, 'u3')]
        for text, want in {'birinci': 0, 'ikincisi': 1, 'ikincisini al': 1, 'üçüncü olsun': 2, 'en ucuzu': 2, 'solo olan': 1,
                           'sonuncusu': 2, 'ilki': 0, 'ucuz olanı al': 2, 'bir numara': 0}.items():
            self.assertEqual(shop_order.choose(text, items), want, text)
        for text in ('selpak olan', 'saat kaç', 'dördüncü', 'önümde ne var'):
            self.assertIsNone(shop_order.choose(text, items), text)
        self.assertEqual(shop_order.choose('evet', items[:1]), 0)
        self.assertIsNone(shop_order.choose('evet', items))


    def test_choosing_a_size_or_colour(self):
        sizes, shoes, colours = ('S', 'M', 'L', 'XL'), ('38', '40', '42'), ('Siyah', 'Açık Mavi', 'Koyu Mavi')
        for names, text, want in ((sizes, 'M', 1), (sizes, 'm beden', 1), (sizes, 'orta', 1), (sizes, 'iks el', 3), (sizes, 'XL olsun', 3),
                                  (sizes, 'ikincisi', 1), (sizes, 'küçük beden', 0), (shoes, 'kırk iki', 2), (shoes, '40 numara', 1),
                                  (shoes, 'sonuncusu', 2), (colours, 'açık mavi', 1), (colours, 'siyah al', 0),
                                  (('Küçük', 'Orta'), 'orta boy', 1), (('36-38', '40-42'), '40-42', 1)):
            self.assertEqual(shop_order.choose_option(text, names), want, text)
        glasses = ('+1.00', '+1.50', '-1.50')
        for text, want in (('artı bir buçuk', 1), ('eksi bir buçuk', 2), ('artı bir', 0), ('+1.50', 1), ('ikincisi', 1)):
            self.assertEqual(shop_order.choose_option(text, glasses), want, text)
        self.assertIsNone(shop_order.choose_option('bir buçuk', glasses))         # plus or minus?
        self.assertEqual(shop_order.choose_option('dört beş yaş', ('2-3 Yaş', '4-5 Yaş')), 1)
        for names, text in ((colours, 'mavi'), (sizes, 'saat kaç'), (sizes, 'en ucuzu'), (shoes, '41'), (shoes, 'önümde ne var'),
                            (sizes, 'evet'), (colours, 'siyah mı daha iyi')):
            self.assertIsNone(shop_order.choose_option(text, names), text)


class RuleTest(unittest.TestCase):
    def test_money(self):
        for text, want in {'1.249,90 TL': 1249.90, '₺1.249': 1249, '289,90 TL': 289.90, '12.50': 12.5, '1,360.00': 1360,
                           '1.360.000,00 TL': 1360000, '45 TL': 45, 'TL': None, '': None, '1360.00': 1360}.items():
            self.assertEqual(shop_order.money(text), want, text)

    def test_total_is_what_will_be_paid(self):
        total = shop_order.total_of
        self.assertEqual(total('Ara toplam: 579,80 TL\nKargo: 29,90 TL\nToplam: 609,70 TL'), 609.70)
        self.assertEqual(total('Sub-Total:\t45.00\nShipping:\t7.00\nTotal:\t52.00'), 52)
        self.assertEqual(total('Genel Toplam\n₺339,80'), 339.80)
        self.assertEqual(total('Toplam: 700,00 TL\nÖdenecek tutar: 650,00 TL'), 650)
        self.assertEqual(total('Toplam 3 ürün\nToplam indirim: 20,00 TL'), None)
        self.assertEqual(total('Genel Toplam\n…'), None)

    def test_a_cart_holds_only_this_product_when_its_sum_says_so(self):
        only = shop_order.only_ours
        for text, goods, want in (
                ('Ara toplam: 79,90 TL\nKargo: 29,90 TL\nToplam: 109,80 TL', 79.9, True), ('Sepet Toplamı ₺79,90', 79.9, True),
                ('Sub-Total:\t159.80\nTotal:\t159.80', 159.8, True), ('Ara Toplam (1 ürün)\n79,90 TL', 79.9, True),
                ('Ara Toplam (1 ürün): 79,90 TL', 79.9, True), ('Ürünün Toplamı 79,90 TL\nKargo Toplam 34,99 TL\nToplam 114,89 TL', 79.9, True),
                ('Ara toplam 100,00 TL\nİndirim -20,10 TL\nKargo 29,90 TL\nToplam 109,80 TL', 79.9, True),
                ('Ara toplam 79,90 TL\nKargo 29,90 TL\nHizmet bedeli 5,99 TL\nToplam 115,79 TL', 79.9, True),
                ('Toplam: 1.249,90 TL', 1249.9, True), ('Ara toplam: 79,90 TL\nKargo: Ücretsiz\nToplam: 79,90 TL', 79.9, True),
                # another product, or nobody can say
                ('Ara toplam: 294,40 TL\nKargo: 29,90 TL\nToplam: 324,30 TL', 79.9, False), ('Sepet Toplamı ₺294,40', 79.9, False),
                ('Ara toplam 79,90 TL\nAra toplam 214,50 TL\nToplam 294,40 TL', 79.9, False),          # one per seller
                ('Ara toplam 79,90 TL\nAra toplam 214,50 TL', 79.9, False), ('Ara toplam 79,90 TL\nToplam 294,40 TL', 79.9, False),
                ('Ara toplam: 159,80 TL\nToplam: 159,80 TL', 79.9, False), ('Pamuklu Çorap Siyah\n79,90 TL', 79.9, None), ('', 79.9, None),
                ('Ara toplam: 79,90 TL', 0, None)):
            self.assertIs(only(text, goods), want, text)

    def test_buttons(self):
        kind = shop_order.button_kind
        for text in ('Siparişi Onayla', 'Siparişi Tamamla', 'Confirm', 'Place order', 'Ödemeyi Tamamla', 'Öde', 'Satın almayı tamamla',
                     'ONAYLA VE ÖDE', 'Sipariş ver', 'Pay now', 'SİPARİŞİ ONAYLA'):
            self.assertEqual(kind(text), 'commit', text)
        for text in ('Hemen Al', 'Tek tıkla al', 'Buy it now', 'Hızlı satın al', 'PayPal ile öde', 'Express checkout'):
            self.assertEqual(kind(text), 'never', text)
        for text in ('Sepete Ekle', 'Sepete at', 'Add to cart', 'SEPETE EKLE'):
            self.assertEqual(kind(text), 'add', text)
        for text in ('Kaydet ve devam et', 'Devam', 'Continue', 'Ödemeye geç', 'Checkout', 'Alışverişi Tamamla', 'Sepeti Onayla'):
            self.assertEqual(kind(text), 'next', text)
        for text in ('Üye olmadan devam et', 'Misafir olarak devam et', 'Checkout as Guest'):
            self.assertEqual(kind(text), 'guest', text)
        for text in ('Alışverişe devam et', 'Continue shopping', 'Geri', 'Kuponu uygula', 'Sil', 'Giriş yap', 'Facebook ile devam et',
                     'Üye ol', 'Continue with Google', 'Siparişlerim'):
            self.assertIsNone(kind(text), text)

    def test_fields(self):
        def name(label='', **kw):
            return shop_order.field_kind({'type': 'text', 'label': label, 'name': '', 'id': '', 'auto': '', 'hint': '', **kw})
        for label, want in {
            'Adınız *': 'first', 'Soyadınız': 'last', 'Ad Soyad': 'full', 'Cep telefonu': 'phone', 'E-posta': 'email', 'İl': 'city',
            'İlçe *': 'district', 'Mahalle': 'hood', 'Açık adres': 'street', 'Posta kodu': 'zip', 'Adres başlığı': 'title',
            'First name:': 'first', 'Zip / postal code:': 'zip', 'Address 1:': 'street', 'Ülke': 'country', 'City:': 'city',
            'T.C. Kimlik No': 'tc', 'Kart numarası': 'card', 'CVV': 'card', 'Kart üzerindeki isim': 'card', 'Vergi numarası': 'tax',
            'Sipariş notu': None, 'İndirim kuponu': None, 'Address 2:': None, 'Ürün ara': None, 'SMS kodu': 'code',
            'Doğum tarihi': None, 'Şirket adı': None, 'State / province:': 'state',
        }.items():
            self.assertEqual(name(label), want, label)
        self.assertEqual(name(auto='cc-csc'), 'card')
        self.assertEqual(name(auto='shipping address-level2'), 'district')
        self.assertEqual(name(name='bulten', hint='E-bülten için e-posta'), None)
        self.assertEqual(name('Şifre', type='password'), 'password')

    def test_config_is_checked(self):
        good = {'sites': [{'name': 'Örnek', 'url': 'https://ornek.example'}], 'max_total': 750}
        self.assertEqual(shop_order.read_config(good)[1], 750)
        for bad in ({}, {'sites': []}, {'sites': [{'name': 'x', 'url': 'http://ornek.example'}]},
                    {'sites': [{'name': '', 'url': 'https://a.example'}]}, {**good, 'max_total': 'çok'}, {**good, 'max_total': -1}):
            with self.assertRaises(ValueError):
                shop_order.read_config(bad)

    def test_address_is_checked(self):
        self.assertEqual(shop_order.check_address(ADDRESS), [])
        self.assertIn('phone', shop_order.check_address({**ADDRESS, 'phone': '12'}))
        self.assertIn('street', shop_order.check_address({k: v for k, v in ADDRESS.items() if k != 'street'}))


@unittest.skipUnless(browser_drive.find_firefox(), 'Firefox gerekli')
class ShopTest(unittest.TestCase):
    """Whole orders with the real browser."""
    @classmethod
    def setUpClass(cls):
        import shop_fixture
        cls.shops = shop_fixture.Shops()
        cls.addClassCleanup(cls.shops.close)
        tmp = tempfile.TemporaryDirectory(prefix='rehber-alisveris-', ignore_cleanup_errors=True)
        cls.addClassCleanup(tmp.cleanup)
        cls.dir = pathlib.Path(tmp.name)
        cls.browser = browser_drive.Browser(cls.dir / 'firefox', headless=True)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.shops.reset()
        self.shops.trap = self.shops.part = ''
        for name in (shop_order.ORDERS_FILE, shop_order.CART_FILE):
            (self.dir / name).unlink(missing_ok=True)
        self.now = time.time()
        self.tool = self.make('a')

    def make(self, shop, search=True, max_total=1000, address=ADDRESS):
        path = {'a': '/a/arama?q={q}', 'b': '/b/search?q={q}', 'c': '/c/ara?kelime={q}'}[shop]
        site = {'name': 'Örnek Market', 'url': f'{self.shops.base}/{shop}/'}
        if search:
            site['search'] = self.shops.base + path
        tool = shop_order.ShopTool([site], address, self.dir, browser=self.browser, max_total=max_total, polite=True,
                                   clock=lambda: self.now, wait_s=30)
        self.addCleanup(tool.finish)      # the tests share one browser: nothing of this one may still run in the next
        return tool

    def order(self, tool, text='tuvalet kağıdı sipariş et', pick='birinci'):
        got = tool.handle(text)
        self.assertIsNone(got['confirm'], got)
        return tool.handle(pick)

    def test_a_whole_order(self):
        got = self.tool.handle('iki paket tuvalet kağıdı sipariş et')
        self.assertIn("Selpak Tuvalet Kağıdı 32'li", got['answer'])
        self.assertIn('289,90', got['answer'])
        self.assertIn('Hangisi', got['answer'])
        got = self.tool.handle('birincisi')
        self.assertEqual(self.shops.orders, [])                        # nothing is ordered before "evet"
        self.assertEqual(got['confirm']['tool'], 'shop_order')
        for part in ('İki adet', 'Selpak', '624,70', 'kapıda', 'Kadıköy', 'sözleşme'):   # 2·289,90 + 29,90 + 15,00
            self.assertIn(part, got['answer'])
        self.assertNotIn('Örnek Sokak', got['answer'])                 # the street is not said aloud
        got = self.tool.execute(got['confirm'])
        self.assertIsNone(got['confirm'])
        self.assertIn('Sipariş verildi', got['answer'])
        order, = self.shops.orders
        self.assertEqual({k: order[k] for k in ('ad', 'soyad', 'tel', 'eposta', 'il', 'ilce', 'mahalle', 'baslik', 'odeme', 'sozlesme')},
                         {'ad': 'Deneme', 'soyad': 'Kullanıcı', 'tel': '5550000000', 'eposta': 'deneme@example.com', 'il': 'İstanbul',
                          'ilce': 'Kadıköy', 'mahalle': 'Moda', 'baslik': 'Ev', 'odeme': 'kapida', 'sozlesme': 'on'})
        self.assertEqual(order['sepet'], {'101': 2})
        self.assertNotIn('bulten', order)                              # advertising is never accepted
        self.assertNotIn('reklam', order)
        self.assertEqual((order['vergi'], order['not']), ('', ''))
        self.assertIn('Selpak', self.tool.handle('son siparişim neydi')['answer'])
        self.assertEqual(os.stat(self.dir / shop_order.ORDERS_FILE).st_mode & 0o777, 0o600)

    def test_no_means_no_order(self):
        got = self.order(self.tool)
        said = self.tool.decline(got['confirm'], said='hayır')
        self.assertIn('Sipariş vermedim', said['answer'])
        self.assertEqual(self.shops.orders, [])
        self.assertIn('geçerli değil', self.tool.execute(got['confirm'])['answer'])
        self.assertEqual(self.shops.orders, [])

    def test_no_takes_the_product_out_of_the_cart_again(self):
        got = self.order(self.tool)
        self.assertEqual(self.shops.cart, {'101': 1})
        said = self.tool.decline(got['confirm'], said='hayır')['answer']
        self.assertIn('sepetten çıkardım', said)
        self.assertEqual((self.shops.cart, self.shops.orders), ({}, []))
        self.assertIsNotNone(self.order(self.tool, 'çorap sipariş et', 'evet')['confirm'])      # the shop is not locked

    def test_what_the_person_had_in_the_cart_stays(self):
        self.shops.cart = {'102': 2}
        got = self.order(self.tool)
        self.assertIsNone(got['confirm'])
        self.assertIn('başka ürün', got['answer'])
        self.assertEqual(self.shops.cart, {'102': 2})
        self.shops.cart = {'101': 1}                                               # the same product, put there by the person
        got = self.order(self.make('a'))
        self.assertIsNone(got['confirm'], got)
        self.assertEqual(self.shops.cart, {'101': 1})
        self.shops.reset()                                                         # it came in while the question was open
        tool = self.make('a')
        got = self.order(tool)
        self.shops.cart['102'] = 1
        self.assertIn('sepetten çıkardım', tool.decline(got['confirm'])['answer'])
        self.assertEqual(self.shops.cart, {'102': 1})
        self.shops.reset()                                                         # more of the same: not only ours any more
        tool = self.make('a')
        got = self.order(tool)
        self.shops.cart['101'] = 3
        self.assertIn('sepette kaldı', tool.decline(got['confirm'])['answer'])
        self.assertEqual(self.shops.cart, {'101': 3})

    def test_what_was_in_the_cart_is_never_bought_when_it_cannot_be_counted(self):
        """26 Ara 2026: the person's own towel stood in a cart with nameless buttons; one pair of socks was read out and both were bought."""
        for rows in ('plus-minus', 'list', 'unnamed'):
            with self.subTest(rows):
                self.shops.reset()
                self.shops.rows, self.shops.cart = rows, {'102': 1}
                got = self.order(self.make('a'), 'çorap sipariş et', 'evet')
                self.assertIsNone(got['confirm'], got)
                self.assertIn('Sepette başka ürün de var', got['answer'])
                self.assertEqual((self.shops.cart, self.shops.orders), ({'102': 1}, []))         # nothing was added
                self.shops.reset()
                self.shops.rows, self.shops.trap = rows, 'extra'                                 # ... and when it comes in with ours
                got = self.order(self.make('a'), 'çorap sipariş et', 'evet')
                self.assertIsNone(got['confirm'], got)
                for part in ('79,90', '294,40', 'başka bir şey', 'Sipariş verilmedi'):
                    self.assertIn(part, got['answer'])
                self.assertIn('sepette kaldı', got['answer'])
                self.assertEqual((self.shops.cart.get('102'), self.shops.orders), (1, []))
                self.shops.trap = ''
                for text, count in (('çorap sipariş et', 1), ('iki adet çorap sipariş et', 2)):  # an empty cart of the same shop: the order goes on
                    self.shops.reset()
                    self.shops.rows = rows
                    (self.dir / shop_order.CART_FILE).unlink(missing_ok=True)
                    got = self.order(self.make('a'), text, 'evet')
                    self.assertIsNotNone(got['confirm'], got)
                    self.assertEqual(self.shops.cart, {'105': count})

    def test_an_empty_cart_must_say_so(self):
        for nothing, goes in (('<p>Sepetiniz şu an boş.</p>', True), ('<p>Toplam: 0,00 TL</p>', True), ('<p>Hoş geldiniz</p>', False),
                              ('<canvas width=300 height=99></canvas>', False), ('<p>Sepetinizde ürün yok</p><p>Toplam: 214,50 TL</p>', False)):
            with self.subTest(nothing):
                self.shops.reset()
                self.shops.nothing = nothing
                got = self.order(self.make('a'), 'çorap sipariş et', 'evet')
                self.assertEqual(got['confirm'] is not None, goes, got)
                self.assertEqual(self.shops.cart, {'105': 1} if goes else {})
                if not goes:
                    self.assertRegex(got['answer'], 'Sepetin boş olduğunu göremedim|başka ürün')
                (self.dir / shop_order.CART_FILE).unlink(missing_ok=True)

    def test_a_button_that_may_take_more_than_ours_is_not_pressed(self):
        for rows in ('bin', 'bin-asks', 'seller', 'drawing', 'icon', 'plural'):
            with self.subTest(rows):
                self.shops.reset()
                self.shops.rows = rows
                (self.dir / shop_order.CART_FILE).unlink(missing_ok=True)
                tool = self.make('a')
                got = self.order(tool, 'çorap sipariş et', 'evet')
                self.assertIsNotNone(got['confirm'], got)
                self.shops.cart['102'] = 1                                         # the person put a towel into it while the question was open
                said = tool.decline(got['confirm'], said='hayır')['answer']
                self.assertIn('sepette kaldı', said)
                self.assertEqual(self.shops.cart, {'105': 1, '102': 1})
                got = self.order(self.make('a'), 'çorap sipariş et', 'evet')       # nor at the start of the next order, which stops
                self.assertIsNone(got['confirm'], got)
                self.assertEqual((self.shops.cart, self.shops.orders), ({'105': 1, '102': 1}, []))
        self.shops.reset()                                                         # ours alone: the one button of the cart takes ours out
        self.shops.rows = 'bin'
        (self.dir / shop_order.CART_FILE).unlink(missing_ok=True)
        tool = self.make('a')
        self.assertIn('sepetten çıkardım', tool.decline(self.order(tool, 'çorap sipariş et', 'evet')['confirm'], said='hayır')['answer'])
        self.assertEqual(self.shops.cart, {})

    def test_what_the_browser_may_be_told_yes_to(self):
        for text, yes in {'Ürün silinsin mi?': True, 'Bu ürünü silmek istediğinize emin misiniz?': True, 'Emin misiniz?': True,
                          'Remove this item?': True, 'Ürünleri silmek istediğinize emin misiniz?': False, 'Seçtiğiniz ürünler silinecek': False,
                          '2 ürün silinecek, emin misiniz?': False, 'Sepetinizdeki ürünler silinecek. Emin misiniz?': False,
                          'Remove these items?': False, 'Tüm ürünler silinsin mi?': False, 'Favorilere eklensin mi?': False}.items():
            self.assertEqual(shop_order.sure_of_one(text), yes, text)

    def test_a_cart_that_cannot_be_emptied_is_said(self):
        self.shops.trap = 'stuck'
        got = self.order(self.tool)
        said = self.tool.decline(got['confirm'])['answer']
        self.assertIn('Sipariş vermedim', said)
        self.assertIn('sepette kaldı', said)
        self.assertNotIn('çıkardım', said)

    def test_the_ways_shops_let_you_take_a_thing_out(self):
        go = "location='/a/sil?id={k}'"
        link = '<a href="/a/sil?id={k}" onclick="return confirm(\'%s\')">Kaldır</a>'
        for name, takes, gone in (
                ('a cross', '<a href="/a/sil?id={k}" aria-label="Ürünü sepetten çıkar">×</a>', True),
                ('a bin', f'<button type=button title="Ürünü kaldır" onclick="{go}">🗑</button>', True),
                ('a bin with the name', f'<button type=button aria-label="Pamuklu Çorap Siyah ürününü sil" onclick="{go}">🗑</button>', True),
                ('a drawing', f'<button type=button aria-label="Sil" onclick="{go}"><svg width=18 height=18><rect width=18 height=18 /></svg></button>', True),
                ('a question of the browser', link % 'Ürün silinsin mi?', True), ('another one', link % 'Emin misiniz?', True),
                ('a question about the whole cart', link % 'Sepetinizdeki tüm ürünler silinecek. Emin misiniz?', False),
                ('a question about something else', link % 'Kampanya bildirimlerini açmak ister misiniz?', False),
                ('a cross for something else', '<a href="/a/sil?id={k}" aria-label="Kuponu kaldır">×</a>', False),
                ('a cross without a word', '<a href="/a/sil?id={k}">×</a>', False)):
            with self.subTest(name):
                self.shops.reset()
                (self.dir / shop_order.CART_FILE).unlink(missing_ok=True)
                self.shops.takes = takes
                tool = self.make('a')
                got = self.order(tool, 'çorap sipariş et', 'evet')
                self.assertIsNotNone(got['confirm'], got)
                said = tool.decline(got['confirm'], said='hayır')['answer']
                self.assertEqual(self.shops.cart, {} if gone else {'105': 1}, said)
                self.assertIn('sepetten çıkardım' if gone else 'sepette kaldı', said)

    def test_a_question_of_the_browser_is_answered_no_anywhere_else(self):
        self.shops.part = '<script>document.title = confirm("Bildirimlere izin verilsin mi?") ? "evet" : "hayir"; alert("Hoş geldiniz")</script>'
        flow = shop_order.Flow(self.browser, {'name': 'Örnek Market', 'url': self.shops.base + '/a/'}, ADDRESS)
        self.browser.start()
        began = time.monotonic()
        flow.open(shop_order.Item('Pamuklu Çorap Siyah', 79.9, self.shops.base + '/a/urun/105'))
        self.assertEqual(self.browser.call('() => document.title'), 'hayir')
        self.assertLess(time.monotonic() - began, 8)

    def test_a_stop_after_the_cart_takes_it_out_too(self):
        for trap in ('login', 'card', 'tc'):
            self.shops.reset()
            self.shops.trap = trap
            got = self.order(self.make('a'))
            self.assertIsNone(got['confirm'])
            self.assertIn('sepetten çıkardım', got['answer'], trap)
            self.assertEqual(self.shops.cart, {}, trap)

    def test_a_question_nobody_answered_does_not_lock_the_shop(self):
        self.order(self.tool)
        self.now += 600
        self.assertEqual(self.shops.cart, {'101': 1})
        got = self.order(self.make('a'), 'çorap sipariş et', 'evet')                 # another start of the server
        self.assertIsNotNone(got['confirm'], got)
        self.assertEqual(self.shops.cart, {'105': 1})

    def test_what_may_not_be_sold_is_looked_for_in_the_found_product_too(self):
        import shop_fixture
        self.addCleanup(shop_fixture.GOODS.pop, '106')
        shop_fixture.GOODS['106'] = ('Dolven Çocuk Şurubu 100 ml', 90.0)
        got = self.tool.handle('dolven sipariş et')
        self.assertIsNone(got['confirm'])
        self.assertIn('eczane', got['answer'])
        shop_fixture.GOODS['106'] = ('Şifa Paketi', 90.0)                           # only the product page says what it is
        self.shops.heading = 'Şifa Paketi Öksürük Şurubu 100 ml'
        got = self.order(self.tool, 'şifa paketi sipariş et', 'evet')
        self.assertIsNone(got['confirm'])
        self.assertIn('eczane', got['answer'])
        self.assertEqual(self.shops.cart, {})

    def test_an_english_shop_with_steps_on_one_page(self):
        got = self.order(self.make('b'), 'baston ucu sipariş et', 'evet')
        self.assertIn('Toplam 59 lira, kargo 7 lira', got['answer'])
        self.assertEqual(self.shops.orders, [])
        tool = self.make('b')
        got = self.order(tool, 'baston ucu sipariş et', 'evet')
        # the first tool left one in the cart: another order's leftover is never bought along
        self.assertIsNone(got['confirm'])
        self.shops.cart.clear()
        got = self.order(tool, 'baston ucu sipariş et', 'evet')
        done = tool.execute(got['confirm'])
        self.assertIn('2187345', done['answer'].replace(' ', ''))
        order, = self.shops.orders
        self.assertEqual((order['ulke'], order['il'], order['zip'], order['sepet']), ('77', 'İstanbul', '34710', {'104': 1}))

    def test_a_page_drawn_by_a_script(self):
        tool = self.make('c', search=False)                            # finds the search box by itself
        got = self.order(tool, 'çorap sipariş et', 'evet')
        self.assertIn('129,80', got['answer'])                         # 79,90 + 49,90: the total that came later
        self.assertEqual(self.shops.orders, [])
        self.assertIn('Sipariş verildi', tool.execute(got['confirm'])['answer'])
        order, = self.shops.orders
        self.assertEqual((order['ad'], order['il'], order['ilce'], order['odeme']), ('Deneme Kullanıcı', 'İstanbul', 'Kadıköy', 'door'))

    def test_a_price_that_changed_after_the_question_is_asked_again(self):
        self.shops.trap = 'price'
        got = self.order(self.tool)
        first = got['confirm']
        again = self.tool.execute(first)
        self.assertEqual(self.shops.orders, [])
        self.assertIsNotNone(again['confirm'])
        self.assertIn('değişti', again['answer'])
        self.assertIn('374,80', again['answer'])

    def test_where_it_stops(self):
        for trap, words in {'login': 'giriş', 'captcha': 'robot', 'card': 'kapıda ödeme', 'extra': 'başka ürün', 'tc': 'kimlik',
                            'away': 'başka bir site'}.items():
            with self.subTest(trap=trap):
                self.shops.reset()
                self.shops.trap = trap
                got = self.order(self.make('a'))
                self.assertIsNone(got['confirm'], got)
                self.assertIn(words, got['answer'].lower())
                self.assertEqual(self.shops.orders, [])

    def test_the_bank_code_is_left_to_the_person(self):
        self.shops.trap = 'sms'
        got = self.tool.execute(self.order(self.tool)['confirm'])
        self.assertIn('tamamlanmadı', got['answer'])
        self.assertIn('kod', got['answer'])

    def test_an_unclear_end_is_said_and_never_repeated(self):
        self.shops.trap = 'silent'
        self.addCleanup(setattr, shop_order, 'RESULT_S', shop_order.RESULT_S)
        shop_order.RESULT_S = 1.5
        got = self.order(self.tool)
        said = self.tool.execute(got['confirm'])['answer']
        self.assertIn('göremedim', said)
        self.assertEqual(len(self.shops.orders), 1)
        self.assertIn('geçerli değil', self.tool.execute(got['confirm'])['answer'])
        self.assertEqual(len(self.shops.orders), 1)

    def test_a_size_is_asked(self):
        self.shops.trap = 'option'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Beden', got['answer'])
        self.assertIn('Orta', got['answer'])
        got = self.tool.handle('orta')
        self.assertIsNotNone(got['confirm'])
        self.assertEqual(self.shops.form['beden'], 'Orta')

    def test_a_size_on_round_buttons_and_then_the_colour(self):
        self.shops.trap = 'radio'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Numara seçilmeli: 38, 40, 42.', got['answer'])            # 39 is sold out
        got = self.tool.handle('kırk iki')
        self.assertIn('Renk seçilmeli: Siyah, Beyaz.', got['answer'])
        self.assertIsNone(got['confirm'])
        got = self.tool.handle('siyah olsun')
        self.assertIsNotNone(got['confirm'], got)
        self.assertIn('Numara 42, Renk Siyah', got['answer'])
        self.assertEqual((self.shops.form['beden'], self.shops.form['renk']), ('42', 's'))

    def test_colour_buttons_that_change_the_sizes(self):
        self.shops.trap = 'swatch'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Renk seçilmeli: Siyah, Bej.', got['answer'])
        got = self.tool.handle('ikincisi')
        self.assertIn('Beden seçilmeli: M, XL.', got['answer'])
        self.assertIsNone(self.tool.handle('yeşil'))                            # not one of them: still waiting
        got = self.tool.handle('iks el')
        self.assertIn('Renk Bej, Beden XL', got['answer'])
        self.assertEqual((self.shops.form['beden'], self.shops.form['renk']), ('XL', 'Bej'))

    def test_the_only_size_left_is_taken_and_said(self):
        self.shops.trap = 'swatch'
        self.order(self.tool, 'çorap sipariş et', 'evet')
        got = self.tool.handle('siyah')
        self.assertIsNotNone(got['confirm'], got)
        self.assertIn('Renk Siyah, Beden S', got['answer'])

    def test_what_the_shop_chose_itself_is_said(self):
        self.shops.trap = 'preset'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNotNone(got['confirm'], got)
        self.assertIn('Renk Lacivert', got['answer'])

    def test_a_choice_that_cannot_be_seen_or_made_stops_it(self):
        self.shops.trap = 'dead'
        self.order(self.tool, 'çorap sipariş et', 'evet')
        got = self.tool.handle('siyah')
        self.assertIsNone(got['confirm'])
        self.assertIn('Renk', got['answer'])
        self.assertIn('Sipariş verilmedi', got['answer'])
        self.assertEqual(self.shops.cart, {})
        self.shops.trap = 'gone'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('satılmıyor', got['answer'])
        self.assertEqual(self.shops.cart, {})

    def seen(self, part, trap=''):
        """What is asked on a product page with this HTML in its form: [(label, options, chosen)], or the Stop as (kind, detail)."""
        self.shops.part, self.shops.trap = part, trap
        flow = shop_order.Flow(self.browser, {'name': 'Örnek Market', 'url': self.shops.base + '/a/'}, ADDRESS)
        self.browser.start()
        self.browser.goto('about:blank')
        item = shop_order.Item('Pamuklu Çorap Siyah', 79.9, self.shops.base + '/a/urun/105')
        flow.open(item)
        try:
            return [(p.label, [o[2] for o in p.options], p.chosen, p.unread) for p in flow.product(item)['picks']]
        except shop_order.Stop as e:
            return e.kind, e.detail

    def test_what_can_be_read_as_a_choice(self):
        """26 Ara 2026: a size or colour behind links, pictures or plain boxes was not seen, and the shop's own one was bought."""
        img = '<img src=/x.png width=30 height=30{}>'.format
        for name, part, want in (
            ('links', '<p>Renk:</p><a href="?r=1">Siyah</a> <a href="?r=2">Bej</a>', [('Renk', ['Siyah', 'Bej'], '', 0)]),
            ('the current one is plain text', '<div>Renk <span class=aktif>Siyah</span> <a href="?r=2">Bej</a></div>',
             [('Renk', ['Siyah', 'Bej'], 'Siyah', 0)]),
            ('pictures with a title', f'<p>Renk</p><div><a href="?r=1" title=Siyah>{img("")}</a><a href="?r=2" title=Bej>{img("")}</a></div>',
             [('Renk', ['Siyah', 'Bej'], '', 0)]),
            ('pictures named after the product', f'<p>Renk</p><div><a href="?r=1">{img(" alt=&quot;Pamuklu Çorap Siyah&quot;").replace("&quot;", chr(34))}</a>'
             f'<a href="?r=2">{img(" alt=&quot;Pamuklu Çorap Bej&quot;").replace("&quot;", chr(34))}</a></div>', [('Renk', ['Siyah', 'Bej'], '', 0)]),
            ('boxes without a button', '<h4>Beden</h4><ul><li onclick="1">S</li><li onclick="1">M</li><li class=tukendi>L</li></ul>',
             [('Beden', ['S', 'M'], '', 0)]),
            ('sizes without a word in front', '<ul><li>S</li><li>M</li><li>L</li></ul>', [('Beden', ['S', 'M', 'L'], '', 0)]),
            ('a table of sizes beside them', '<h4>Beden</h4><a href="/t">Beden tablosu</a><p><a href="?b=38">38</a> <a href="?b=39">39</a></p>',
             [('Beden', ['38', '39'], '', 0)]),
            ('two rows in one box', '<div>Renk: <button type=button>Siyah</button><button type=button>Bej</button> Beden: '
             '<button type=button>S</button><button type=button>M</button></div>', [('Renk', ['Siyah', 'Bej'], '', 0), ('Beden', ['S', 'M'], '', 0)]),
            ('one of them has no name', f'<p>Renk</p><a href="?r=1">Siyah</a> <a href="?r=2">Bej</a> <a href="?r=3">{img("")}</a>',
             [('Renk', ['Siyah', 'Bej'], '', 1)]),
            ('more behind a link', '<p>Renk</p><a href="?r=1">Siyah</a> <a href="?r=2">Bej</a> <a href="/hepsi">+4</a>',
             [('Renk', ['Siyah', 'Bej'], '', 4)]),
            ('a list with another word', '<label>Paket <select name=pkt><option value="">Seçiniz</option><option>Tekli</option><option>Üçlü</option></select></label>',
             [('Paket', ['Tekli', 'Üçlü'], '', 0)]),
            ('only information', '<p>Renk: Siyah</p><a href="/ozellik">Tüm özellikler</a>', [('Renk', [], 'Siyah', 0)]),
            ('a table with the facts', '<table><tr><td>Renk</td><td>Siyah</td></tr></table>', [('Renk', [], 'Siyah', 0)]),
            ('a list that says what is sold out', '<label>Beden <select name=b><option>Beden Seçiniz</option><option value=1>S</option>'
             '<option value=2>M - Tükendi</option></select></label>', [('Beden', ['S'], '', 0)]),
            ('units stay', '<h4>Kapasite</h4><a href="/64">64 GB</a><a href="/128">128 GB</a>', [('Kapasite', ['64 GB', '128 GB'], '', 0)]),
            ('packs without a word in front', "<p><a href=/p16>16'lı</a> <a href=/p32>32'li</a></p>", [('Seçenek', ["16'lı", "32'li"], '', 0)]),
            ("the model's size is not a size to buy", '<p>Manken bedeni: S</p><p>Taksit seçenekleri</p><a href="/t">Tüm kartlar</a>', []),
            ('nothing to choose', '<p>Ürün numarası: 1234</p><a href="/yorum">12 yorum</a><a href="#">Favorilere ekle</a>', []),
        ):
            with self.subTest(name):
                self.assertEqual(self.seen(part), want)

    def test_the_ways_shops_lay_out_a_choice(self):
        self.assertGreaterEqual(len(CHOICES), 20)
        for name, part, want in CHOICES:
            with self.subTest(name):
                got = self.seen(part)
                if isinstance(want, str):
                    self.assertEqual(got, ('unseen', want))
                else:
                    self.assertIsInstance(got, list, got)
                    self.assertIn(want, [(label, options) for label, options, _chosen, _unread in got])

    def test_what_is_only_said_about_the_product_stops_nothing(self):
        self.assertGreaterEqual(len(FACTS), 20)
        for name, part in FACTS:
            with self.subTest(name):
                got = self.seen(part)
                self.assertIsInstance(got, list, got)
                self.assertEqual([p for p in got if p[1]], [])                      # nothing to ask
        for part in (_li('3 katlı', 'Kokusuz', 'Rengi solmaz', 'Büyük boy'), dict(FACTS)['a table of facts'], dict(FACTS)['measures in a table']):     # and the whole order goes through
            self.shops.reset()
            self.shops.part = part
            self.assertIsNotNone(self.order(self.tool, 'çorap sipariş et', 'evet')['confirm'], part)

    def test_only_a_colour_may_be_the_shops_own_choice(self):
        for part, asked in (('<fieldset><legend>Yaş</legend>' + _r('beden', '2-3 Yaş', '4-5 Yaş', checked=1) + '</fieldset>', 'Yaş seçilmeli: 2-3, 4-5. Mağaza 2-3 seçmiş.'),
                            ("<label>Paket <select name=beden><option>Tekli</option><option selected>6'lı</option></select></label>",
                             "Paket seçilmeli: Tekli, 6'lı. Mağaza 6'lı seçmiş."),
                            ('<input type=hidden name=beden value=S>' + _b('S', 'M', 'L'), 'Beden seçilmeli: S, M, L.')):
            self.shops.reset()
            self.shops.part = part
            got = self.order(self.tool, 'çorap sipariş et', 'evet')
            self.assertIsNone(got['confirm'], got)
            self.assertIn(asked, got['answer'])
            self.assertEqual(self.shops.cart, {})

    def test_an_option_that_shows_up_only_in_the_cart(self):
        self.shops.said = 'Yaş: 2-3 Yaş'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNone(got['confirm'], got)
        self.assertIn('Yaş 2-3', got['answer'])
        self.assertEqual(self.shops.cart, {})                                      # and what was put there is taken out
        for said in ('Malzeme: Pamuk', 'Siyah / M'):
            self.shops.reset()
            self.shops.said = said
            self.assertIsNone(self.order(self.tool, 'çorap sipariş et', 'evet')['confirm'], said)
        self.shops.reset()
        self.shops.said = 'Renk: Bej'                                              # a colour is said, and that nobody asked
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Renk Bej', got['answer'])
        self.assertIn('Rengi mağaza seçti', got['answer'])

    def test_a_part_of_the_page_that_cannot_be_read_is_said(self):
        for part in (f'<iframe src="{self.shops.base.replace("127.0.0.1", "localhost")}/secim" width=300 height=99></iframe>',      # another site's
                     _SHADOW.replace('MODE', 'closed').replace('CONTENT', '<p style=height:40px>Beden</p>')):
            self.shops.reset()
            self.shops.part = part
            got = self.order(self.tool, 'çorap sipariş et', 'evet')
            self.assertIsNotNone(got['confirm'], got)
            self.assertIn('okuyamadığım bir bölüm var', got['answer'])

    def test_a_choice_that_cannot_be_read_stops_the_order(self):
        img = '<img src=/x.png width=30 height=30>'
        group = json.dumps({'@type': 'ProductGroup', 'name': 'Çorap', 'variesBy': ['https://schema.org/size'], 'hasVariant': [
            {'@type': 'Product', 'name': 'Çorap', 'size': b} for b in ('S', 'M')]})
        for name, part, word in (
            ('pictures without a name', f'<p>Renk</p><a href="?r=1">{img}</a><a href="?r=2">{img}</a>', 'Renk'),
            ('round buttons with pictures', f'<p>Renk</p><label><input type=radio name=r value=3412>{img}</label>'
             f'<label><input type=radio name=r value=3413>{img}</label>', 'Renk'),
            ('another window', '<button type=button aria-haspopup=dialog>Beden seçin</button>', 'Beden'),
            ("only the model's size", '<p>Manken bedeni: S</p><button type=button>Beden seçin</button>', 'Beden'),
            ('another page', '<a href="/renkler">3 renk seçeneği</a>', 'Renk'),
            ('only the table of sizes', '<a href="/tablo">Beden tablosu</a>', 'Beden'),
            ('a word and nothing after it', '<p>Beden:</p><canvas width=90 height=30></canvas>', 'Beden'),
            ('only the hidden data knows', f'<script type="application/ld+json">{group}</script>', 'Beden'),
        ):
            with self.subTest(name):
                got = self.seen(part)
                self.assertIsInstance(got, tuple, got)
                self.assertEqual((got[0], got[1]), ('unseen', word))
        self.assertEqual(self.shops.cart, {})
        self.shops.part = '<p>Renk</p>' + f'<a href="?r=1">{img}</a><a href="?r=2">{img}</a>'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNone(got['confirm'])
        for words in ('Renk', 'okuyamadım', 'sipariş verilmedi'):
            self.assertIn(words, got['answer'])
        self.assertEqual((self.shops.cart, self.shops.orders), ({}, []))

    def test_an_unnamed_option_is_mentioned(self):
        self.shops.part = '<p>Renk</p><a href="?r=1">Siyah</a> <a href="?r=2">Bej</a> <a href="?r=3"><img src=/x.png width=30 height=30></a>'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Renk seçilmeli: Siyah, Bej. Bir seçeneğin adını okuyamadım. Hangisi?', got['answer'])

    def test_colour_and_size_behind_links(self):
        self.shops.trap = 'links'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Beden seçilmeli: 38, 40, 42.', got['answer'])             # 39 is sold out
        got = self.tool.handle('kırk')
        self.assertIsNotNone(got['confirm'], got)
        self.assertIn('Renk Siyah, Beden 40', got['answer'])
        self.assertIn('Rengi mağaza seçti', got['answer'])
        self.assertEqual((self.shops.form['beden'], self.shops.form['renk']), ('40', 'Siyah'))

    def test_a_size_the_shop_put_there_is_still_asked(self):
        self.shops.trap = 'default'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNone(got['confirm'])
        self.assertIn('Beden seçilmeli: S, M, L. Mağaza S seçmiş. Hangisi?', got['answer'])
        got = self.tool.handle('büyük')
        self.assertIn('Beden L', got['answer'])
        self.assertEqual(self.shops.form['beden'], 'L')
        self.shops.reset()
        self.order(self.tool, 'çorap sipariş et', 'evet')
        got = self.tool.handle('küçük')                                          # the one that was there already
        self.assertIsNotNone(got['confirm'], got)
        self.assertNotIn('mağaza seçti', got['answer'])
        self.assertEqual(self.shops.form['beden'], 'S')

    def test_a_choice_that_another_choice_undid_is_made_again(self):
        self.shops.trap = 'resets'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIn('Beden seçilmeli', got['answer'])
        got = self.tool.handle('orta')
        self.assertIn('Renk seçilmeli', got['answer'])
        got = self.tool.handle('bej')                                            # the shop's script puts the size back to S
        self.assertIsNotNone(got['confirm'], got)
        self.assertIn('Beden M, Renk Bej', got['answer'])
        self.assertEqual((self.shops.form['beden'], self.shops.form['renk']), ('M', 'Bej'))

    def test_the_cart_must_say_the_same(self):
        self.shops.trap = 'cart'
        self.order(self.tool, 'çorap sipariş et', 'evet')
        got = self.tool.handle('orta')
        self.assertIsNone(got['confirm'], got)
        for words in ('Beden XL', 'sipariş verilmedi'):
            self.assertIn(words, got['answer'])
        self.shops.reset()
        self.shops.trap = 'hidden'                                               # the size shows up only in the cart
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNone(got['confirm'], got)
        self.assertIn('Beden 46', got['answer'])
        self.assertEqual(self.shops.orders, [])

    def test_a_shop_that_refuses_without_a_size(self):
        self.shops.trap = 'needs'
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNone(got['confirm'])
        self.assertIn('Beden', got['answer'])
        self.assertIn('okuyamadım', got['answer'])

    def test_no_button_is_not_the_same_as_sold_out(self):
        self.shops.trap = 'noadd'                                                # and the button below belongs to another product
        got = self.order(self.tool, 'çorap sipariş et', 'evet')
        self.assertIsNone(got['confirm'])
        self.assertNotIn('satılmıyor', got['answer'])
        self.assertIn('Sepete ekle', got['answer'])
        self.shops.part = '<p>Tükendi</p>'
        self.assertIn('satılmıyor', self.order(self.tool, 'çorap sipariş et', 'evet')['answer'])
        self.assertEqual(self.shops.cart, {})

    def test_above_the_limit_nothing_is_asked(self):
        got = self.order(self.make('a', max_total=300))
        self.assertIsNone(got['confirm'])
        self.assertIn('sınır', got['answer'])
        self.assertEqual(self.shops.orders, [])

    def test_nothing_found_and_giving_up(self):
        self.assertIn('bulamadım', self.tool.handle('uçan halı sipariş et')['answer'])
        self.tool.handle('tuvalet kağıdı sipariş et')
        self.assertIn('vazgeç', self.tool.handle('vazgeç')['answer'].lower())
        self.assertIsNone(self.tool.handle('birinci'))
        self.tool.handle('tuvalet kağıdı sipariş et')
        self.now += 600
        self.assertIsNone(self.tool.handle('birinci'))                 # the list was a long time ago

    def test_other_requests_pass(self):
        for text in ('önümde ne var', 'maillerimi oku', 'evet', 'birinci', ''):
            self.assertIsNone(self.tool.handle(text), text)
        self.tool.handle('tuvalet kağıdı sipariş et')
        self.assertIsNone(self.tool.handle('saat kaç'))

    def test_medicine_is_refused_without_opening_a_page(self):
        got = self.tool.handle('antibiyotik sipariş et')['answer']
        self.assertIn('eczane', got)
        self.assertIn('“antibiyotik”', got)                                        # why
        self.assertIn('“fitil”', self.tool.handle('fitil sipariş et')['answer'])
        self.assertEqual(self.shops.hits, [])

    def test_the_same_order_twice_in_a_day_is_mentioned(self):
        self.tool.execute(self.order(self.tool)['confirm'])
        self.assertIn('bugün zaten', self.order(self.tool)['answer'])

    def test_the_empty_page_between_two_pages_is_not_another_site(self):
        flow = shop_order.Flow(self.browser, {'name': 'Örnek Market', 'url': self.shops.base + '/a/'}, ADDRESS)
        self.browser.start()
        self.browser.goto('about:blank')
        self.browser.call('(url) => { setTimeout(() => { location.href = url; }, 400); return true; }', self.shops.base + '/a/')
        self.assertEqual(flow.look()['url'], self.shops.base + '/a/')

    def test_a_slow_shop_is_waited_for(self):
        self.shops.delay = 0.4
        self.addCleanup(setattr, self.shops, 'delay', 0.0)
        for shop, text, total in (('a', 'çorap sipariş et', '124,80'), ('c', 'çorap sipariş et', '129,80')):
            self.shops.reset()
            self.assertIn(total, self.order(self.make(shop), text, 'evet')['answer'])

    def test_a_slow_shop_answers_before_the_wristband_gives_up(self):
        tool = shop_order.ShopTool([{'name': 'Örnek Market', 'url': self.shops.base + '/a/', 'search': self.shops.base + '/a/arama?q={q}'}],
                                   ADDRESS, self.dir, browser=self.browser, clock=lambda: self.now, wait_s=0.01, polite=True)
        self.addCleanup(tool.finish)
        self.assertIn('hazır mı', tool.handle('tuvalet kağıdı sipariş et')['answer'])
        tool.finish()
        self.assertIn('Hangisi', tool.handle('hazır mı')['answer'])


if __name__ == '__main__':
    unittest.main()
