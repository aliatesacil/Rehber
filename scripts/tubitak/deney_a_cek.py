#!/usr/bin/env python3
"""Deney A çekimi: kuradaki sıradaki kareyi masa köprüsünden alır, doğru adla kaydeder, lüksü tabloya yazar.

Köprü (usb_read_bridge.py) ayrı bir terminalde, flaş kapalı açılır; komut HIZLI_BASLANGIC belgesindedir. Bu betik flaşı
ayrıca kendisi kapatır ve her karede yanmadığını denetler: köprünün varsayılanı `auto` loş ışıkta flaş yakar ve 50 lx
koşulunu bozar. Köprünün otomatik okuması açıksa onu da kapatır.

Kare, POST /read sonrasında /last.jpg'den alınır (1600×1200 okuma karesi). /frame ucu yalnız 640×480 önizlemedir,
deneyde kullanılmaz. Köprü kareyi alınca kendi okuyucusunu da çalıştırır; onun cevabı burada GÖSTERİLMEZ, çünkü yeniden
çekim kararı okuma sonucuna bakılmadan verilir (protokol A.6.2). Çekim sırasında köprünün tarayıcı sayfasını da kapalı
tutun; sayfa cevabı gösterir.

Her kare için: lüks sorulur (±%20 dışındaysa ışık ayarlanıp yeniden sorulur), kare çekilir, kenar yayılması gösterilir,
kareye bakıp kişi/yüz/el/ad/adres olmadığı onaylanır, kabul edilince foto/F001.jpg ve fotolar.csv yazılır. Kabul
edilmeyen kareler foto/kabul-edilmeyen/ altında, nedenleri aynı yerdeki nedenler.csv içinde saklanır. Yarıda
bırakılırsa aynı komut kaldığı kareden sürer.

Kenar yayılması hem 4 pikseli hem ön denemedeki ortancanın 1,5 katını aşarsa yeniden çekim ÖNERİLİR. İkisi de
varsayımdır: 4 piksel, 20 piksellik büyük harfte sentetik ölçümün okuma sınırıdır (deney_a_netlik.py, oran 0,2).

Örnek:
  .tools/placement-python/bin/python scripts/tubitak/deney_a_cek.py --goster
  .tools/placement-python/bin/python scripts/tubitak/deney_a_cek.py --netlik 5      # lens ön denemesi kareleri
  .tools/placement-python/bin/python scripts/tubitak/deney_a_cek.py --yeniden F012  # okumadan önce tek kareyi yenile
"""
import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_netlik as netlik  # noqa: E402
import deney_a_ortak as o  # noqa: E402

KOPRU = 'http://127.0.0.1:8090'
KOPRU_KOMUTU = (f'{o.PYTHON} scripts/hardware/usb_read_bridge.py --flash off --no-voice --stt off '
                "--memory-file ''")
BULANIK_KAT = 1.5                       # varsayım: ön denemenin ortancasına göre
BULANIK_PX = 20 * netlik.ESIK_ORAN      # varsayım: 20 piksellik harfte sentetik okuma sınırı (4 px)


class Kopru:
    """Masa köprüsünün HTTP uçları; yalnız 127.0.0.1."""

    def __init__(self, adres=KOPRU):
        self.adres = adres.rstrip('/')
        try:
            kod, _, sayfa = o.istek(f'{self.adres}/', zaman_asimi=5)
        except o.AgHatasi as e:
            raise o.DeneyHatasi(f'Köprüye ulaşılamadı ({self.adres}: {e}). Ayrı bir terminalde açın:\n  '
                                f'{KOPRU_KOMUTU}') from e
        m = re.search(rb"const TOKEN = '([A-Za-z0-9_-]{20,})'", sayfa)
        if kod != 200 or not m:
            raise o.DeneyHatasi(f'{self.adres} yanıt veriyor ama masa köprüsü değil (HTTP {kod}).')
        self.belirtec = m[1].decode('ascii')
        self.durum = self._json('/status')

    def _istek(self, yol, govde=None, zaman_asimi=15):
        basliklar = {'X-Bridge-Token': self.belirtec}
        if govde is not None:
            basliklar['Content-Type'] = 'application/json'
            govde = json.dumps(govde).encode('utf-8')
        try:
            return o.istek(f'{self.adres}{yol}', 'GET' if govde is None else 'POST', govde, basliklar, zaman_asimi)
        except o.AgHatasi as e:
            raise o.DeneyHatasi(f'Köprü yanıt vermedi ({yol}: {e}). Köprü penceresine bakın.') from e

    def _json(self, yol, govde=None, zaman_asimi=15):
        kod, _, veri = self._istek(yol, govde, zaman_asimi)
        try:
            g = json.loads(veri)
        except ValueError:
            g = None
        if kod != 200 or not isinstance(g, dict):
            raise o.DeneyHatasi(f'Köprü {yol} isteğini geri çevirdi (HTTP {kod}).')
        return g

    def hazirla(self):
        """Kablo takılı mı; otomatik okuma, canlı bakış ve flaş kapalı mı? Açıksa kapatır, kapanmazsa DeneyHatasi."""
        d = self.durum
        if not (d.get('link') or {}).get('up', True):
            raise o.DeneyHatasi('Köprü açık ama kamera kartı bağlı değil. USB kablosunu çıkarıp takın.')
        if d.get('auto'):
            d = self._json('/auto?on=0', {})
        if (d.get('live') or {}).get('on'):
            self._json('/live', {'mode': 'off'})
        d = self._json('/flash', {'mode': 'off'})
        if d.get('flash_available') and d.get('flash_mode') != 'off' or d.get('board_flash_duty'):
            raise o.DeneyHatasi('Flaş kapatılamadı; köprüyü --flash off ile yeniden açın.')
        if d.get('auto'):
            raise o.DeneyHatasi('Köprünün otomatik okuması kapatılamadı; köprüyü --auto olmadan açın.')
        self.durum = d

    def cek(self):
        """1600×1200 okuma karesi. Köprünün okuma cevabı bilerek döndürülmez ve yazdırılmaz."""
        r = self._json('/read', {}, zaman_asimi=90)
        if r.get('cancelled'):
            raise o.DeneyHatasi('Çekim köprüde durduruldu.')
        if not r.get('jpeg_bytes'):
            raise o.DeneyHatasi(f'Kamera kare göndermedi ({r.get("error") or "neden bilinmiyor"}). Kabloyu çıkarıp takın.')
        if r.get('flash_duty') or (r.get('shot') or {}).get('flash_duty'):
            raise o.DeneyHatasi('Bu karede flaş yandı; kare kullanılmadı. Köprüyü --flash off ile yeniden açın.')
        kod, _, jpeg = self._istek('/last.jpg')
        if kod != 200 or len(jpeg) != r['jpeg_bytes']:
            raise o.DeneyHatasi('Köprüden gelen kare son çekimle uyuşmuyor; yeniden deneyin.')
        s = o.jpeg_sorunu(jpeg)
        if s:
            raise o.DeneyHatasi(f'Kare kullanılamaz: {s}.')
        return jpeg


def yayilma(jpeg):
    from PIL import Image
    return netlik.kenar_yayilmasi(Image.open(io.BytesIO(jpeg)))[0]


def netlik_yorumu(px, referans):
    if px is None:
        return 'kenar yayılması ölçülemedi (karede belirgin kenar az ya da ışık loş)', False
    if not referans:
        return f'kenar yayılması {px} px (karşılaştırma yapılmadı)', False
    bulanik = px > max(BULANIK_PX, BULANIK_KAT * referans)
    return (f'kenar yayılması {px} px (ön deneme {referans} px)' + (': BULANIK olabilir, yeniden çekmeniz önerilir'
                                                                     if bulanik else ''), bulanik)


def goruntule(yol):
    if shutil.which('xdg-open'):
        subprocess.Popen(['xdg-open', str(yol)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def luks_sor(foto, sor):
    """Kabul aralığındaki lüks (metin). Boş satır kabul edilmez; aralık dışı değer kaydedilmez."""
    while True:
        y = sor('  Etiket yüzeyinde ölçülen lüks: ').strip().replace(',', '.')
        s = o.isik_sorunu(foto['isik_hedef_lx'], y)
        if s is None:
            return y
        print(f'  {s}. Işığı ayarlayıp yeniden ölçün.')


def reddet(yollar, foto_id, kare, neden):
    """Kabul edilmeyen kareyi (kişisel bilgi taşıyorsa yalnız nedenini) kaydeder."""
    klasor = yollar.foto / 'kabul-edilmeyen'
    klasor.mkdir(parents=True, exist_ok=True)
    ad = ''
    if kare is not None:
        ad = f'{foto_id}_{time.strftime("%Y%m%dT%H%M%S")}.jpg'
        kare.replace(klasor / ad)
    liste = klasor / 'nedenler.csv'
    yeni = not liste.exists()
    with liste.open('a', encoding='utf-8') as f:
        f.write(o.csv_metni(['zaman', 'foto_id', 'dosya', 'neden'],
                            [{'zaman': o.simdi(), 'foto_id': foto_id, 'dosya': ad, 'neden': neden}], baslik=yeni))


def bir_kare(foto, yollar, kopru, referans, goster=False, sor=input):
    """Bir fotoğrafı kabul edilene kadar çeker; foto kaydını doldurur. Onaylanmamış kare diskte bırakılmaz."""
    gecici = yollar.foto / f'{foto["foto_id"]}_onay-bekliyor.jpg'
    try:
        _bir_kare(foto, yollar, kopru, referans, goster, sor, gecici)
    finally:
        gecici.unlink(missing_ok=True)      # Ctrl+C: karede kişisel bilgi olup olmadığına bakılmamıştı


def _bir_kare(foto, yollar, kopru, referans, goster, sor, gecici):
    print(f'\n{foto["foto_id"]} · ÜRÜN {foto["urun_id"]} · AÇI {foto["aci_derece"]}° · hedef {foto["isik_hedef_lx"]} lx '
          f'· {foto["mesafe_cm"]} cm')
    hedef = o.foto_yolu(yollar, foto)
    notlar = []
    while True:
        luks = luks_sor(foto, sor)
        try:
            jpeg = kopru.cek()
        except o.DeneyHatasi as e:
            print(f'  {e}')
            if sor('  [Enter] yeniden dene · [q] bırak: ').strip().lower() == 'q':
                raise KeyboardInterrupt from None
            continue
        o.atomik_yaz(gecici, jpeg)
        yorum, _ = netlik_yorumu(yayilma(jpeg), referans)
        print(f'  Kare: {o.goster(gecici)}\n  Netlik: {yorum}')
        if goster:
            goruntule(gecici)
        while True:
            y = sor(f'  Kareye bakın: doğru ürün mü ({foto["urun_id"]}); kişi, yüz, el, ad, adres yok; ürün tam görünüyor ve '
                    'yazı düz mü (yan/ters değil)?\n  [e] kabul · '
                    '[b] bulanık/kaymış · [k] kişisel bilgi var · [q] bırak: ').strip().lower()
            if y in ('e', 'b', 'k', 'q'):
                break
        if y == 'e':
            break
        if y == 'k':          # kişisel bilgi taşıyan kare hiçbir yerde saklanmaz
            gecici.unlink()
            notlar.append('kişisel bilgi nedeniyle yeniden çekildi')
            reddet(yollar, foto['foto_id'], None, 'kişisel bilgi (kare silindi)')
        elif y == 'q':
            reddet(yollar, foto['foto_id'], gecici, 'çekim bırakıldı')
            raise KeyboardInterrupt
        else:
            reddet(yollar, foto['foto_id'], gecici, 'bulanık/kaymış')
            notlar.append('bulanık/kaymış: yeniden çekildi')
    ek = sor('  Not (parlama vb.; boş geçilebilir): ').strip()
    foto.update(isik_lx=luks, cekim_zamani=o.simdi(), kenar_px=yayilma(jpeg) or '',
                cekim_notu='; '.join([*notlar, *([ek] if ek else [])]))
    if hedef.exists():        # --yeniden: eski kare silinmez
        reddet(yollar, foto['foto_id'], hedef, 'yerine yenisi çekildi (--yeniden)')
    gecici.replace(hedef)


def okunmus(yollar, foto_id):
    if not yollar.okumalar.exists():
        return False
    return any(k['foto_id'] == foto_id for k in o.csv_satirlari(yollar.okumalar, ['foto_id'])[1])


def netlik_kareleri(yollar, kopru, n, sor=input):
    import deney_a_punto
    klasor = yollar.klasor / 'netlik' / time.strftime('%Y%m%dT%H%M%S')
    kart = {s['punto']: s['altin_metin'] for s in deney_a_punto.netlik_karti()}
    print(f'Netlik ön denemesi: {n} kare, N kartı (duzenek/punto_kartlari.pdf), 15 cm, 0°, ≈300 lx.')
    for i in range(1, n + 1):
        sor(f'  {i}/{n}: hazır olunca Enter ')
        jpeg = kopru.cek()
        o.atomik_yaz(klasor / f'{i}.jpg', jpeg)
        print(f'  Kenar yayılması: {yayilma(jpeg) or "ölçülemedi"} px')
    print(f'Şimdi: {o.PYTHON} scripts/tubitak/deney_a_netlik.py {o.goster(klasor)}/*.jpg '
          f'--metin "{kart[8]}" --metin "{kart[10]}" --kaydet\n(8 ve 10 puntoluk satırlar; N kartından başka bir şey '
          'çektiyseniz --metin karedeki gerçek yazı olmalı)')


def main(argv=None, sor=input, punto=False):
    """punto=True: deney_a_punto.py'nin dokuz karesi. 10 ve 20 cm odak dışıdır; bulanıklık orada ölçülen şeydir, yeniden
    çekim önerilmez."""
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], epilog=__doc__.split('\n', 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--klasor', help='çalışma klasörü (varsayılan release/deney-a)')
    ap.add_argument('--kopru', default=KOPRU, help='masa köprüsünün adresi (yalnız bu bilgisayar)')
    ap.add_argument('--goster', action='store_true', help='her kareyi resim görüntüleyicide aç')
    ap.add_argument('--yeniden', metavar='F012', help='okunmamış bir fotoğrafı yeniden çek')
    ap.add_argument('--netlik', type=int, metavar='N', help='lens ön denemesi için N kare çek (kuraya girmez)')
    a = ap.parse_args(argv)
    yollar = o.Yollar(a.klasor)
    sonraki = 'deney_a_sunucu.py, sonra deney_a_punto.py oku' if punto else 'deney_a_hazirla.py denetle'
    fotolar, sutunlar = None, None

    def kaydet():
        o.atomik_yaz(yollar.fotolar, o.csv_metni(sutunlar, fotolar))
    try:
        if a.netlik:
            kopru = Kopru(a.kopru)
            kopru.hazirla()
            netlik_kareleri(yollar, kopru, a.netlik, sor)
            return 0
        sutunlar, fotolar = o.csv_satirlari(yollar.fotolar, o.FOTO_SUTUNLARI)
        sutunlar += [s for s in o.FOTO_EK_SUTUNLARI if s not in sutunlar]
        if a.yeniden:
            sirada = [f for f in fotolar if f['foto_id'] == a.yeniden]
            if not sirada:
                raise o.DeneyHatasi(f'{a.yeniden} çekim listesinde yok.')
            if okunmus(yollar, a.yeniden):
                raise o.DeneyHatasi(f'{a.yeniden} okunmuş; okumadan sonra yeniden çekim yapılmaz (protokol A.6.2).')
        else:
            sirada = [f for f in fotolar if not o.foto_yolu(yollar, f).exists() or not f['isik_lx']]
        print(f'{len(fotolar)} fotoğraftan {len(fotolar) - len(sirada)} tanesi hazır.')
        if not sirada:
            print(f'Çekilecek fotoğraf kalmadı. Şimdi: {sonraki}')
            return 0
        kopru = Kopru(a.kopru)
        kopru.hazirla()
        print('Köprü hazır, flaş kapalı. Bırakmak için Ctrl+C.')
        referans = (o.json_oku(yollar.netlik) or {}).get('kenar_px')
        if not referans and not punto:
            print('UYARI: netlik ön denemesi kaydı yok (deney_a_netlik.py --kaydet).')
        blok = None
        for i, foto in enumerate(sirada, 1):
            if foto['isik_hedef_lx'] != blok:
                blok = foto['isik_hedef_lx']
                print(f'\n=== IŞIK {blok} lx ===')
            bir_kare(foto, yollar, kopru, referans, a.goster, sor)
            kaydet()
            print(f'  Kaydedildi. Bu listede kalan: {len(sirada) - i}')
        print(f'\nBütün kareler çekildi. Şimdi: {sonraki}')
        return 0
    except (KeyboardInterrupt, EOFError):
        print('\nBırakıldı. Kaydedilen kareler güvende; aynı komut kaldığı yerden sürer.')
        return 130
    except o.DeneyHatasi as e:
        print(f'HATA: {e}')
        return 1
    except OSError as e:
        print(o.disk_hatasi(e))
        return 1


if __name__ == '__main__':
    sys.exit(main())
