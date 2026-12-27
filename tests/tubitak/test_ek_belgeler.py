#!/usr/bin/env python3
"""ek_belgeler.py Ek 4: dolu Deney A tablosu A4'e sığan sütunlarla ve doğru satır sayısıyla basılır.

Veriler geçici klasörde uydurulur; docs/tubitak-2204a/veri/ okunmaz.
  .tools/report-python/bin/python -m unittest tests/tubitak/test_ek_belgeler.py
"""
import csv
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/tubitak'))

try:
    import ek_belgeler
except ImportError:  # python-docx yok
    ek_belgeler = None

HEADER = (ROOT / 'docs/tubitak-2204a/veri/deney_a_okumalar.csv').read_text(encoding='utf-8').splitlines()[0].split(',')


@unittest.skipIf(ek_belgeler is None, 'python-docx yok')
class RawTableTest(unittest.TestCase):
    def ek4(self, name, header, rows):
        with tempfile.TemporaryDirectory() as tmp:
            veri = Path(tmp) / 'veri'
            veri.mkdir()
            with (veri / name).open('w', encoding='utf-8', newline='') as fh:
                csv.writer(fh).writerows([header] + rows)
            with mock.patch.object(ek_belgeler, 'DOCS', Path(tmp)):
                return ek_belgeler.ek4()

    def test_reading_table_keeps_only_columns_that_fit(self):
        text = self.ek4('deney_a_okumalar.csv', HEADER, [[f'h{i}' for i in range(len(HEADER))]])
        head = next(line for line in text.splitlines() if line.startswith('| '))
        shown = [c.strip() for c in head.strip('|').split('|')]
        self.assertLessEqual(len(shown), 10)
        self.assertEqual([c for c in shown if c not in HEADER], [])
        for needed in ('foto_id', 'altin_deger', 'yol', 'okunan_deger', 'seslendirildi_mi', 'dogru_mu'):
            self.assertIn(needed, shown)
        self.assertIn(f'h{HEADER.index("okunan_deger")}', text)
        self.assertNotIn('| not |', text)
        self.assertIn('sütun', text)  # eksik sütunların nerede olduğu yazılır

    def test_other_tables_keep_every_column(self):
        text = self.ek4('deney_b_tezgah.csv', ['olcum', 'deger'], [['kutle', '1']])
        self.assertIn('| olcum | deger |', text)

    def test_table_saved_by_turkish_excel_is_read_the_same(self):
        """Türkçe Excel BOM, ';' ayırıcı ve boş satır yazar; ekte boş tablo ya da fazla satır çıkmamalı."""
        satir = [f'h{i}' for i in range(len(HEADER))]
        beklenen = self.ek4('deney_a_okumalar.csv', HEADER, [satir])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'veri').mkdir()
            (Path(tmp) / 'veri/deney_a_okumalar.csv').write_text(
                '\ufeff' + ';'.join(HEADER) + '\r\n' + ';'.join(satir) + '\r\n' + ';' * (len(HEADER) - 1) + '\r\n', encoding='utf-8')
            with mock.patch.object(ek_belgeler, 'DOCS', Path(tmp)):
                self.assertEqual(ek_belgeler.ek4(), beklenen)

    def test_long_table_shows_exactly_the_stated_number_of_rows(self):
        text = self.ek4('deney_b_tezgah.csv', ['olcum', 'deger'], [[f'satir{i}', '1'] for i in range(201)])
        self.assertEqual(sum(line.startswith('| satir') for line in text.splitlines()), 200)
        self.assertIn('ilk 200 satır gösterildi; toplam 201', text)

    def test_table_of_exactly_200_rows_has_no_cut_note(self):
        text = self.ek4('deney_b_tezgah.csv', ['olcum', 'deger'], [[f'satir{i}', '1'] for i in range(200)])
        self.assertEqual(sum(line.startswith('| satir') for line in text.splitlines()), 200)
        self.assertNotIn('gösterildi', text)


    def test_no_measurement_is_stated_plainly(self):
        """Ölçüm yapılmadıysa yüklenecek ekte yer tutucu ya da depo yolu değil, düz cümle durmalı."""
        text = self.ek4('deney_a_okumalar.csv', HEADER, [])
        self.assertNotRegex(text, r'⟦|DOLDUR|docs/|\.csv')
        self.assertRegex(text, r'Deney A, B ve C .*yapılmadı')

    def test_seed_list_in_appendix_3_matches_the_results_it_prints(self):
        text = ek_belgeler.ek3()
        shown = {int(n) for n in re.findall(r'(?m)^- Tohum (\d+) ', text)}
        self.assertGreater(len(shown), 2)
        intro = text.split('**Çift okuyucu, tohum bazında**')[0]
        self.assertEqual(shown - {int(n) for n in re.findall(r'\d+', intro)}, set())

    def test_unfilled_journal_rows_stay_out_of_appendix_7(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md').write_text(
                '## 2. Karar günlüğü (x)\n\n| Tarih | Karar |\n|---|---|\n| 5 Ara | Sözlük |\n| ⟦tarih⟧ | ⟦Baskı⟧ |\n',
                encoding='utf-8')
            with mock.patch.object(ek_belgeler, 'DOCS', Path(tmp)), mock.patch('builtins.print') as said:
                text = ek_belgeler.ek7()
        self.assertIn('| 5 Ara | Sözlük |', text)
        self.assertNotIn('⟦', text)
        self.assertIn('1 satır', said.call_args.args[0])

    def test_form_templates_show_blank_fields_not_todo_marks(self):
        self.assertEqual(ek_belgeler.blank_fields('Tarih: ⟦DOLDUR: gün⟧, no ⟦DOLDUR⟧'), 'Tarih: [……… (gün)], no [………]')
        self.assertEqual(ek_belgeler.blank_fields('⟦⟧ ⟦İzin verdiyseniz: Başlıyorum.⟧'), '[………] [İzin verdiyseniz: Başlıyorum.]')
        self.assertNotRegex(ek_belgeler.ek6(), r'⟦|DOLDUR|\]\(')

    def test_consent_is_signed_apart_from_the_information_text(self):
        """Aydınlatma metni ile açık rıza ayrı bölüm, ayrı sayfa ve ayrı imzadır (Aydınlatma Tebliği m. 5/1-f)."""
        for name, consent in (('GONULLU_KATILIM_FORMU.md', '# Katılım Onayı ve Açık Rıza'),
                              ('VELI_ONAM_FORMU.md', '# Veli Onayı ve Açık Rıza')):
            text = (ROOT / 'docs/tubitak-2204a/etik' / name).read_text(encoding='utf-8')
            info, rest = text.split('\n# Aydınlatma Metni')[1].split('\n---\n\n' + consent)
            for part in (info, rest):
                self.assertIn('| | Ad soyad | İmza | Tarih |', part, name)
            self.assertNotIn('izin veriyorum', info, name)
            for item in ('Veri sorumlusu', 'Amaç', 'Kime aktarılır', 'Nasıl toplanır', 'Hukuki sebep'):
                self.assertIn(f'**{item}:**', info, name)
            self.assertEqual(sum(ln.startswith('- ') and not ln.startswith('- **') for ln in info.split('\n')), 9, name)

    def test_signed_forms_carry_no_participant_code(self):
        """İmzalı formda ad var; kod da olursa ad–kod listesi yok edilse bile kayıt kişiye bağlanır."""
        for name in ('GONULLU_KATILIM_FORMU.md', 'VELI_ONAM_FORMU.md'):
            text = (ROOT / 'docs/tubitak-2204a/etik' / name).read_text(encoding='utf-8')
            self.assertNotRegex(text, r'(?i)kodu:\*\*|⟦[^⟧]*[GEU]-\d\d', name)
            self.assertNotIn('isimsiz', text.lower(), name)
            for item in ('baskın el', 'baston ve ekran okuyucu', 'iletişim bilgi', 'yerel yapay zekâ modeli', 'm. 15/3'):
                self.assertIn(item, text.replace('Baskın', 'baskın'), f'{name}: {item}')

    def test_exhibition_label_is_the_same_everywhere(self):
        label = ('"Deneme prototipidir; yalnız sunum, tanıtım ve uygulamalı anlatım içindir. İlgili yönetmeliklere uygun '
                 'hâle getirilinceye kadar piyasaya arz edilmeyecek, piyasada bulundurulmayacak, hizmete sunulmayacaktır."')
        for name in ('UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md', 'etik/RISK_DEGERLENDIRMESI.md', 'POSTER_VE_SUNUM_TASLAGI.md'):
            text = (ROOT / 'docs/tubitak-2204a' / name).read_text(encoding='utf-8')
            self.assertEqual(text.count(label), 1, name)

    def test_model_assumptions_are_printed_in_turkish(self):
        part = ek_belgeler.ek5().split('**Bedenle')[0]
        self.assertNotRegex(part, r'[a-z]_[a-zA-Z]|[{}]')


if __name__ == '__main__':
    unittest.main()
