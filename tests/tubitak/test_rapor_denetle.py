#!/usr/bin/env python3
"""rapor_denetle.py: yükleme öncesi denetim, "sonra güncellenecek" notunu da yer tutucu gibi hata saymalı."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAPOR = ROOT / 'docs/tubitak-2204a/PROJE_RAPORU.md'
FORM = ROOT / 'docs/tubitak-2204a/OZET_VE_BASVURU_FORMU.md'
sys.path.insert(0, str(ROOT / 'scripts/tubitak'))
import rapor_denetle as rd  # noqa: E402


def denetle(metin, *secenek):
    with tempfile.TemporaryDirectory() as td:
        yol = Path(td) / 'r.md'
        yol.write_text(metin, encoding='utf-8')
        return subprocess.run([sys.executable, str(ROOT / 'scripts/tubitak/rapor_denetle.py'), *secenek, str(yol)],
                              capture_output=True, text=True)


class ErtelemeNotuTest(unittest.TestCase):
    def setUp(self):
        self.dolu = re.sub(r'⟦[^⟧]*⟧', 'dolu', RAPOR.read_text(encoding='utf-8'))
        self.notsuz = re.sub(r'sonra güncellenecektir|raporun sonraki sürümünde verilecektir', 'gelecek çalışmadır', self.dolu)

    def test_not_kalirsa_yukleme_denetimi_hata_verir(self):
        for cumle in ('Bu madde sonra güncellenecektir.', 'Bulguları raporun sonraki sürümünde verilecektir.'):
            sonuc = denetle(self.notsuz + f'\n{cumle}\n', '--son')
            self.assertEqual(sonuc.returncode, 1, sonuc.stdout)
            self.assertRegex(sonuc.stdout, r'HATA +Ertelenmiş')

    def test_not_kalkinca_hata_kalmaz(self):
        sonuc = denetle(self.notsuz, '--son')
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)

    def test_taslakta_yalniz_uyari(self):
        sonuc = denetle(self.notsuz + '\nBu madde sonra güncellenecektir.\n')
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)
        self.assertRegex(sonuc.stdout, r'UYARI +Ertelenmiş')



class YarimKalanTest(unittest.TestCase):
    """Bir tablo ya da ölçüm silinince metinde kalan izler."""
    setUp = ErtelemeNotuTest.setUp

    def test_silinen_tabloya_atif_hata_verir(self):
        sonuc = denetle(self.notsuz + '\nSonuçlar Tablo 47\'de ve Şekil 31\'dedir.\n', '--son')
        self.assertEqual(sonuc.returncode, 1, sonuc.stdout)
        self.assertRegex(sonuc.stdout, r'HATA .*Tablo 47')
        self.assertRegex(sonuc.stdout, r'HATA .*Şekil 31')

    def test_bos_kalan_liste_hata_verir(self):
        sonuc = denetle(self.notsuz + '\nKullanılan aletler:\n\n## Son\n', '--son')
        self.assertRegex(sonuc.stdout, r'HATA .*Kullanılan aletler:')

    def test_iki_noktadan_sonra_liste_ya_da_tablo_varsa_sorun_yok(self):
        for devam in ('- bir', '1. bir', '| a | b |', '> alıntı', '**Tablo 1.** x', '![Şekil](x.png)', 'düz metin'):
            sonuc = denetle(self.notsuz + f'\nBunlar kullanıldı:\n\n{devam}\n', '--son')
            self.assertNotIn('Bunlar kullanıldı:', sonuc.stdout, devam)


class FormTest(unittest.TestCase):
    """Rapordaki özet, anahtar kelimeler ve ad başvuru formuyla aynı olmalı."""

    def setUp(self):
        self.rapor, self.form = RAPOR.read_text(encoding='utf-8'), FORM.read_text(encoding='utf-8')

    def test_bugunku_belgeler_ayni(self):
        self.assertEqual(rd.form_denetle(self.rapor, self.form), [])

    def test_fark_yakalanir(self):
        ozet = self.rapor.split('\n## Özet', 1)[1].strip()
        for parca, soz in ((ozet[:40], 'Özet'), ('**Anahtar Kelimeler:** ', 'Anahtar'), ('**Proje Adı (Başlığı):** ', 'Proje adı')):
            self.assertEqual(self.rapor.count(parca), 1, parca)
            fark = rd.form_denetle(self.rapor.replace(parca, parca + 'Başka '), self.form)
            self.assertEqual(len(fark), 1, fark)
            self.assertTrue(fark[0].startswith(soz), fark)


class KimlikVeEkTest(unittest.TestCase):
    setUp = ErtelemeNotuTest.setUp

    def hatalar(self, metin, **secenek):
        return '\n'.join(rd.denetle(metin, son=True, **secenek)[0])

    def test_okul_adi_ve_e_posta(self):
        self.assertNotIn('Kimlik', self.hatalar(self.notsuz))
        for soz in ('Deneyler Örnek Anadolu Lisesi laboratuvarında yapıldı.', 'Bize ekip@ornek.com adresinden yazın.'):
            self.assertIn('Kimlik', self.hatalar(self.notsuz.replace('\n## Bulgular', f'\n{soz}\n\n## Bulgular', 1)))

    def test_verilen_ad_bicimden_bagimsiz_bulunur(self):
        metin = self.notsuz + '\nÇizim: **Şule** ÖRNEKOĞLU\n'
        self.assertIn('Şule Örnekoğlu', self.hatalar(metin, adlar=['Şule Örnekoğlu']))
        self.assertEqual(self.hatalar(self.notsuz, adlar=['Şule Örnekoğlu', '']), '')

    def test_ek_iki_yonlu(self):
        self.assertIn('Ek 9 metinde', self.hatalar(self.notsuz.replace('\n## Bulgular', '\nAyrıntı Ek 9\'dadır.\n\n## Bulgular', 1)))
        self.assertIn('Ek 8 metinde anılmıyor', self.hatalar(self.notsuz.rstrip() + '\n- **Ek 8.** Yeni tablo.\n'))

    def test_atifsiz_kaynak_son_denetimde_hata(self):
        fazla = self.notsuz.replace('\n## Ekler', '\nZzz, A. (2020). Atıfsız kaynak. *Dergi*, 1(1), 1–2.\n\n## Ekler', 1)
        self.assertRegex(self.hatalar(fazla), 'Zzz')


def mini_pdf(yol, satirlar, yazar='Proje ekibi', sayfa=2):
    """Yalnız ASCII metinli küçük PDF."""
    akis = 'BT /F1 9 Tf 40 800 Td 12 TL ' + ' '.join(f'({s}) Tj T*' for s in satirlar) + ' ET'
    kids = ' '.join(f'{5 + i} 0 R' for i in range(sayfa))
    nesne = ['<< /Type /Catalog /Pages 2 0 R >>', f'<< /Type /Pages /Kids [{kids}] /Count {sayfa} >>',
             '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', f'<< /Length {len(akis)} >>\nstream\n{akis}\nendstream']
    nesne += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >>'
              + (' /Contents 4 0 R' if i == 0 else '') + ' >>' for i in range(sayfa)] + [f'<< /Author ({yazar}) >>']
    cikti, yerler = '%PDF-1.4\n', []
    for i, n in enumerate(nesne, 1):
        yerler.append(len(cikti))
        cikti += f'{i} 0 obj\n{n}\nendobj\n'
    xref = len(cikti)
    cikti += f'xref\n0 {len(nesne) + 1}\n0000000000 65535 f \n' + ''.join(f'{y:010d} 00000 n \n' for y in yerler)
    cikti += f'trailer << /Size {len(nesne) + 1} /Root 1 0 R /Info {len(nesne)} 0 R >>\nstartxref\n{xref}\n%%EOF\n'
    yol.write_text(cikti, encoding='latin-1')
    return yol


@unittest.skipUnless(shutil.which('pdftotext') and shutil.which('pdfinfo'), 'poppler yok')
class PdfTest(unittest.TestCase):
    METIN = '## Bulgular\n\nBirinci cumle burada.\n\n| a | 12,5 |\n| :--- | :-: |\n| kutle | %98,4 |\n'
    SATIR = ['Bulgular', 'Birinci cumle', 'burada.', 'a 12,5', 'kutle %98,4']

    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.yer = Path(td.name)

    def hatalar(self, ad='REHBER_rapor.pdf', satirlar=SATIR, adlar=(), **secenek):
        return rd.pdf_denetle(self.METIN, mini_pdf(self.yer / ad, satirlar, **secenek), son=True, adlar=adlar)[0]

    def test_ayni_metin_gecer(self):
        self.assertEqual(self.hatalar(), [])

    def test_eski_pdf(self):
        for degisen in (['Bulgular', 'Birinci cumle', 'eskidir.', 'a 12,5', 'kutle %98,4'],
                        ['Bulgular', 'Birinci cumle', 'burada.', 'a 12,5', 'kutle %97,1']):
            self.assertRegex('\n'.join(self.hatalar(satirlar=degisen)), 'eski olabilir')

    def test_silinen_paragraf_pdfte_kalmis(self):
        pdf = mini_pdf(self.yer / 'r.pdf', [*self.SATIR, *['Silinen eski paragraf burada duruyor.'] * 8])
        self.assertIn('silinen bir paragraf', '\n'.join(rd.pdf_denetle(self.METIN, pdf, son=True)[1]))

    def test_sari_yer_pdfte_kalmis(self):
        self.assertIn('DOLDUR', '\n'.join(self.hatalar(satirlar=[*self.SATIR, 'DOLDUR: sonuc'])))

    def test_yazar_yol_ve_kisi_adi(self):
        self.assertIn('Ayse Ornek', '\n'.join(self.hatalar(yazar='Ayse Ornek')))
        self.assertIn('dosya yolu', '\n'.join(self.hatalar(yazar='/home/x/rapor')))
        self.assertIn('Ornekoglu', '\n'.join(self.hatalar(satirlar=[*self.SATIR, 'Ornekoglu'], adlar=['Ornekoglu'])))

    def test_sayfa_ad_ve_boyut_siniri(self):
        self.assertIn('sayfa sayısı 21', '\n'.join(self.hatalar(sayfa=21)))
        self.assertIn('dosya adı', '\n'.join(self.hatalar(ad='REHBER_rapor_son_surum_2.pdf')))
        buyuk = mini_pdf(self.yer / 'b.pdf', self.SATIR)
        with buyuk.open('ab') as f:
            f.write(b'\n%' + b'x' * rd.AZAMI_BAYT)
        self.assertIn('en çok 10 MB', '\n'.join(rd.dosya_denetle(buyuk)))

    def test_olmayan_pdf(self):
        self.assertIn('bulunamadı', rd.pdf_denetle(self.METIN, self.yer / 'yok.pdf')[0][0])

    def test_ekler_gunlukle_ve_olcumle_ayni_olmali(self):
        (self.yer / 'veri').mkdir()
        gunluk = self.yer / 'PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md'
        gunluk.write_text('## 2. Karar günlüğü\n\n| Tarih | Karar |\n| --- | --- |\n| 1 Ara | ilk karar |\n| ⟦tarih⟧ | baskı |\n',
                          encoding='utf-8')
        pdf = mini_pdf(self.yer / 'e.pdf', ['Tarih Karar', '1 Ara ilk karar'])
        self.assertEqual(rd.ekler_denetle(pdf, self.yer), [])
        (self.yer / 'veri/deney_a.csv').write_text('# not\nurun,sonuc\n1,2\n', encoding='utf-8')
        self.assertIn('deney_a.csv', '\n'.join(rd.ekler_denetle(pdf, self.yer)))
        gunluk.write_text(gunluk.read_text(encoding='utf-8') + '| 2 Ara | yeni karar |\n', encoding='utf-8')
        self.assertIn('günlükte', '\n'.join(rd.ekler_denetle(pdf, self.yer)))
        self.assertIn('okunamadı', rd.ekler_denetle(self.yer / 'yok.pdf', self.yer)[0])


if __name__ == '__main__':
    unittest.main()
