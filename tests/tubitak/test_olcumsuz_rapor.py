"""Ölçümsüz yedek rapor ve ekip beyanı dosyası. Metin testleri yalnız standart kütüphane ister;
DOCX testleri python-docx yoksa atlanır. Buradaki cevaplar deneme içindir, dosyaya yazılmaz."""
import contextlib
import hashlib
import importlib.util
import io
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/tubitak'))
import ekip_beyani as eb  # noqa: E402
import olcumsuz_rapor as olc  # noqa: E402
import rapor_denetle as rd  # noqa: E402

RAPOR = olc.RAPOR.read_text(encoding='utf-8')
BELGE = olc.TABLO.read_text(encoding='utf-8')
TUTUCU = re.compile(r'⟦([^⟧]*)⟧')
DOCX_VAR = importlib.util.find_spec('docx') is not None


def beyan(**cevaplar):
    """Gerçek dosyanın satırları, cevaplar boş; yer adının başı → cevap."""
    out = [{**s, 'cevap': ''} for s in eb.oku()]
    for bas, c in cevaplar.items():
        hedef = [s for s in out if s['yer'].startswith(bas)]
        assert len(hedef) == 1, bas
        hedef[0]['cevap'] = c
    return out


def uret(toplandi=False, satirlar=None):
    return olc.olcumsuz_metin(RAPOR, BELGE, satirlar or beyan(), toplandi)


# Deney A, B ya da C ölçülünce rapor dolar ve bu sürüm artık kullanılmaz; betik kendisi durur.
OLCULDU = olc.olcum_var()


@unittest.skipIf(OLCULDU, f'ölçüm var, yedek sürüm geçersiz: {OLCULDU}')
class OlcumsuzMetin(unittest.TestCase):
    def test_table_applies_and_only_the_team_places_stay(self):
        ekip = {s['yer_tutucu'] for s in beyan()}
        self.assertEqual(len(ekip), 12)
        for toplandi in (False, True):
            metin, kalan = uret(toplandi)
            self.assertEqual(sorted(TUTUCU.findall(metin)), sorted(ekip))
            self.assertEqual(len(kalan), 12)

    def test_no_measurement_claim_survives(self):
        for toplandi in (False, True):
            metin, _ = uret(toplandi)
            for soz in ('Tablo 8', 'Tablo 9', 'Kullanılan ölçüm aletleri', 'Deney A (fiziksel', 'fiziksel ölçümler ekibimize',
                        'Hipotezler deneysel', 'iki tür deneyle', 'Ek 4\'te (fiziksel)', 'telefonsuz ve doğrulayarak okuyan'):
                self.assertNotIn(soz, metin)
            self.assertIn('Deney A başvuru tarihine kadar yapılamadı.', metin)
            self.assertIn('Deney A, B ve C yapılmamıştır.', metin)
            self.assertNotRegex(metin, r'  \S|\n\n\n| \n| [.,;]')

    def test_star_rows_follow_the_prototype(self):
        self.assertIn('1. prototip henüz toplanmamıştır', uret(False)[0])
        self.assertNotRegex(uret(True)[0], r'henüz toplanma|tasarım düzeyinde kal')
        self.assertIn('prototip toplanmıştır', uret(True)[0])
        self.assertNotIn('prototip toplanmıştır', uret(False)[0])

    def test_next_design_is_not_presented_as_built(self):
        """Stantta duran modüllü saat raporda yalnız çizim olarak geçer; her sürümde."""
        for metin in (RAPOR, uret(False)[0], uret(True)[0]):
            self.assertIn('saat biçimli bir sonraki tasarım da çizilmiştir; bu tasarım henüz üretilmemiş ve ölçülmemiştir.', metin)

    def test_checker_accepts_both_versions(self):
        for toplandi in (False, True):
            metin, _ = uret(toplandi)
            hatalar, uyarilar, _ = rd.denetle(metin)
            self.assertEqual(hatalar, [])
            self.assertEqual(len(uyarilar), 1, uyarilar)
            for ad in ('Tablo', 'Şekil'):
                nolar = [int(n) for n in re.findall(rf'^\*\*{ad} (\d+)\.\*\*', metin, re.M)]
                self.assertEqual(nolar, list(range(1, 8)), ad)

    def test_changed_report_stops_the_script(self):
        for no, yildiz, yer, bul, _ in olc.satirlari_oku(BELGE):
            parca = bul[0].replace(olc.BOLUM_SONU, '').split('…')[0].strip()
            with self.subTest(no=no), self.assertRaisesRegex(olc.OlcumsuzHatasi, rf'^{no}\. satır .*0 kez'):
                olc.olcumsuz_metin(RAPOR.replace(parca, 'BAŞKA CÜMLE'), BELGE, beyan())
        with self.assertRaisesRegex(olc.OlcumsuzHatasi, '2 kez'):
            olc.uygula('Aynı söz. Aynı söz.', [(1, False, 'x', ['Aynı söz.'], ['y'])])

    def test_new_placeholder_or_broken_table_stops(self):
        with self.assertRaisesRegex(olc.OlcumsuzHatasi, 'yer tutucu kaldı'):
            olc.olcumsuz_metin(RAPOR + '\n⟦DOLDUR: yeni ölçüm⟧\n', BELGE, beyan())
        with self.assertRaisesRegex(olc.OlcumsuzHatasi, 'sırayla'):
            olc.satirlari_oku(re.sub(r'(?m)^\| 7\. .*\n', '', BELGE, count=1))
        with self.assertRaisesRegex(olc.OlcumsuzHatasi, 'eşit olmalı'):
            olc.satirlari_oku(BELGE.replace('Deney C (planlandı', '<br>Deney C (planlandı', 1))

    def test_script_holds_no_report_sentence(self):
        """Cümleler yalnız belgede durur; betiğe kopyalanırsa ikisi zamanla ayrışır."""
        betik = Path(olc.__file__).read_text(encoding='utf-8')
        for no, _, _, bul, yerine in olc.satirlari_oku(BELGE):
            for soz in bul + yerine:
                if soz not in (olc.SIL,) and len(soz) > 25:
                    self.assertNotIn(soz, betik, no)

    def test_summary_is_ready_in_the_application_form(self):
        ozet = olc.ozet(uret()[0])
        self.assertTrue(150 <= len(ozet.split()) <= 250)
        self.assertNotIn('⟦', ozet)
        form = olc.FORM.read_text(encoding='utf-8')
        self.assertEqual(form.count(f'\n> {ozet}\n'), 1)
        self.assertIn(f'Uzunluk: {len(ozet.split())} kelime', form)

    def test_documents_say_it_is_only_a_backup(self):
        for ad in ('OLCUM_YETISMEZSE.md', 'KALAN_ISLER.md', 'README.md', 'OZET_VE_BASVURU_FORMU.md'):
            metin = (olc.PAKET / ad).read_text(encoding='utf-8')
            with self.subTest(ad):
                self.assertRegex(metin, r'(?i)elenme riskini (\*\*)?kaldırmaz')
                self.assertRegex(metin, r'(?i)asıl hedef[^.\n]*Deney A')


class OlcumVarsaDur(unittest.TestCase):
    def test_measured_rows_stop_the_script(self):
        with tempfile.TemporaryDirectory() as d:
            for ad in olc.OLCUMLER:
                (Path(d) / ad).write_text('a,b\n,\n', encoding='utf-8')
            self.assertEqual(olc.olcum_var(d), [])
            (Path(d) / 'deney_a_okumalar.csv').write_text('# not\na,b\n', encoding='utf-8')
            self.assertEqual(olc.olcum_var(d), [])
            (Path(d) / 'deney_b_tezgah.csv').write_text('a,b\nkutle,1\n', encoding='utf-8')
            self.assertEqual(olc.olcum_var(d), ['Deney B: 1 satır (deney_b_tezgah.csv)'])

    def test_main_writes_nothing_on_error(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'yedek.docx'
            with mock.patch.object(olc, 'olcum_var', return_value=['Deney A: 3 satır']), \
                    contextlib.redirect_stdout(io.StringIO()) as s:
                self.assertEqual(olc.main(['--out', str(out)]), 1)
            self.assertIn('Durum 2', s.getvalue())
            self.assertEqual(list(Path(d).iterdir()), [])
            out.write_text('kullanıcının dosyası', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(olc.main(['--out', str(out)]), 1)
            self.assertEqual(out.read_text(encoding='utf-8'), 'kullanıcının dosyası')


class EkipBeyani(unittest.TestCase):
    def test_empty_answers_change_nothing(self):
        self.assertEqual(eb.uygula(RAPOR, beyan()), RAPOR)

    def test_rows_match_the_report(self):
        for s in beyan():
            self.assertEqual(RAPOR.count(f'⟦{s["yer_tutucu"]}⟧'), 1, s['yer'])
            self.assertTrue(s['soru'].endswith((')', '?', '.')) and s['evet_olursa'] and s['hayir_olursa'], s['yer'])

    def test_yes_keeps_no_deletes_and_text_replaces(self):
        m = eb.uygula(RAPOR, beyan(**{'Beyan, insan müdahalesi: testler': 'Evet'}))
        self.assertIn('otomatik testlerden geçirildi. Ölçümleri kendimiz', m)
        m = eb.uygula(RAPOR, beyan(**{'Beyan, insan müdahalesi: testler': 'HAYIR'}))
        self.assertIn('**İnsan müdahalesi:** Ölçümleri kendimiz', m)
        m = eb.uygula(RAPOR, beyan(**{'Beyan, insan müdahalesi: kaynaklar': 'Kaynakların on ikisini açıp okuduk.'}))
        self.assertIn('Kaynakların on ikisini açıp okuduk. Rapor metnini', m)
        self.assertNotIn('Bütün kaynakları DOI', m)
        m = eb.uygula(RAPOR, beyan(**{'Beyan, araçlar': 'hayır'}))
        self.assertIn('telefonun içinde çevrimdışı çalışır.\n', m)

    def test_answers_that_need_a_sentence_are_refused(self):
        for yer, cevap in (('Beyan, araçlar', 'evet'), ('Beyan, son cümle', 'hayır'), ('Tablo 4', 'hayır'),
                           ('Beyan, araçlar', 'yok'), ('Beyan, insan müdahalesi: testler', 'Evet, çalıştırdık.')):
            with self.subTest(yer=yer, cevap=cevap), self.assertRaises(eb.BeyanHatasi):
                eb.uygula(RAPOR, beyan(**{yer: cevap}))

    def test_answer_without_a_place_is_refused(self):
        s = beyan(**{'Tablo 4': 'evet'})
        with self.assertRaisesRegex(eb.BeyanHatasi, '0 kez'):
            eb.uygula(eb.uygula(RAPOR, s), s)

    @unittest.skipIf(OLCULDU, 'ölçüm var')
    def test_all_answers_close_every_place(self):
        """Deneme cevapları. Asıl raporda yalnız ölçüm yerleri, ölçümsüz sürümde hiç yer kalmaz."""
        cevap = {'Beyan, araçlar': 'hayır', 'Beyan, insan müdahalesi: ne kadarını': 'hayır'}
        for hepsi in ('evet', 'hayır'):
            s = beyan(**cevap)
            for x in s:
                if not x['cevap']:
                    olmaz = x['evet_olursa' if hepsi == 'evet' else 'hayir_olursa'].startswith(eb.OLMAZ)
                    x['cevap'] = 'evet' if olmaz else hepsi
            self.assertEqual(len(TUTUCU.findall(eb.uygula(RAPOR, s))), len(TUTUCU.findall(RAPOR)) - 12)
            toplandi, _ = olc.prototip_secimi(None, s)
            self.assertEqual(toplandi, hepsi == 'evet')
            metin, kalan = uret(toplandi, s)
            self.assertEqual((TUTUCU.findall(metin), kalan), ([], []))
            self.assertEqual(rd.denetle(metin, son=True)[0], [])
            self.assertNotRegex(metin, r'  \S| \n| \.')
            self.assertEqual(metin.count('1. prototip henüz toplanmamıştır'), 0 if toplandi else 1)

    def test_prototype_choice(self):
        self.assertEqual(olc.prototip_secimi(None, beyan())[0], False)
        self.assertEqual(olc.prototip_secimi('toplandi', beyan())[0], True)
        with self.assertRaisesRegex(olc.OlcumsuzHatasi, 'çelişiyor'):
            olc.prototip_secimi('toplanmadi', beyan(**{'Sınırlılıklar': 'evet'}))
        with self.assertRaisesRegex(olc.OlcumsuzHatasi, '--prototip'):
            olc.prototip_secimi(None, beyan(**{'Sınırlılıklar': 'Kasa basıldı, kart takılmadı.'}))

    def test_excel_copies_are_read(self):
        with tempfile.TemporaryDirectory() as d:
            y = Path(d) / 'b.csv'
            ham = eb.BEYAN.read_text(encoding='utf-8')
            y.write_bytes(b'\xef\xbb\xbf' + ham.replace('\n', '\r\n').encode())
            self.assertEqual(eb.oku(y), eb.oku())
            y.write_bytes((';'.join(eb.SUTUNLAR) + '\na;b;hayır;c;ığüşöç;ek;d\n').encode('cp1254'))
            self.assertEqual(eb.oku(y)[0]['hayir_olursa'], 'ığüşöç')
            y.write_text('yer,cevap\na,b\n', encoding='utf-8')
            with self.assertRaisesRegex(eb.BeyanHatasi, 'sütunlar'):
                eb.oku(y)


@unittest.skipUnless(DOCX_VAR, 'python-docx yok (.tools/report-python)')
class Docx(unittest.TestCase):
    def xml(self, yol):
        with zipfile.ZipFile(yol) as z:
            return z.read('word/document.xml')

    def test_main_report_is_identical_while_answers_are_empty(self):
        import rapor_docx
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / 'a.docx', Path(d) / 'b.docx'
            rapor_docx.build(olc.RAPOR, a, 10)
            rapor_docx.build(olc.RAPOR, b, 10, md=eb.uygula(RAPOR, beyan()))
            self.assertEqual(self.xml(a), self.xml(b))

    @unittest.skipIf(OLCULDU, 'ölçüm var')
    def test_command_builds_the_backup_and_leaves_the_report_alone(self):
        import rapor_docx
        once = hashlib.sha256(olc.RAPOR.read_bytes()).digest()
        with tempfile.TemporaryDirectory() as d, mock.patch.object(rapor_docx, 'to_pdf', return_value=None), \
                mock.patch.object(eb, 'oku', return_value=beyan()), mock.patch.object(olc, 'olcum_var', return_value=[]), \
                contextlib.redirect_stdout(io.StringIO()) as s:
            out = Path(d) / 'yedek.docx'
            self.assertEqual(olc.main(['--out', str(out)]), 0)
            xml = self.xml(out).decode()
            out.unlink()
            self.assertEqual(olc.main(['--out', str(out), '--son']), 1)   # 12 boş yer yüklemede hatadır
        self.assertIn('Ekipte kalan yer: 12', s.getvalue())
        self.assertIn('Asıl hedef Deney A', s.getvalue())
        self.assertIn('Prototip Maliyeti ve Fiziksel Ölçümlerin Durumu', xml)
        self.assertEqual(once, hashlib.sha256(olc.RAPOR.read_bytes()).digest())


if __name__ == '__main__':
    unittest.main()
