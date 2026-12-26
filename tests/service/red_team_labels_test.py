"""The 345 core labels of the independent red team review (22 Dec 2026): what is said is the whole printed meaning.

Both OCR channels read these texts right; the mistakes were in the rules that take the dose, the price and the expiry date
out of them, so the second reading agreed with every one ("Haftada 1 kez 4 tablet" was spoken as "4 tablet"). The answers
in red_team_labels.tsv were checked one by one. A wrong or a cut answer fails; staying silent about a printed value is
counted and may only go down.
"""
import collections
import datetime
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import app  # noqa: E402
from scene import tr_fold  # noqa: E402

TODAY = datetime.date(2026, 12, 22)
ASK = {'dosage': 'dozu ne', 'price': 'fiyatı ne', 'expiry': 'son kullanma tarihi ne'}
TABLE = Path(__file__).with_name('red_team_labels.tsv')
# Printed, unambiguous, and still not said (all of them "doğrulayamadım", never "görünmedi"). Lower it when a rule improves.
SILENT = {'dosage': 0, 'expiry': 16, 'price': 8}


def rows():
    for line in TABLE.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            group, kind, text, expected, _, note = (line.split('\t') + [''] * 6)[:6]
            yield group, kind, text.replace('\\n', '\n'), expected, note


def said(kind, text):
    """(value as the table writes it or None, the kinds that were seen but not sure)."""
    hi = app.extract_smart_highlights(text, today=TODAY)
    value = hi.get('expiry_iso' if kind == 'expiry' else kind)
    return value, hi.get('unsure', [])


def verdict(kind, text, expected):
    value, unsure = said(kind, text)
    strength, _, usage = expected.partition(', ?')
    if value is None:
        return 'right' if expected in ('', '?') else 'silent' if kind in unsure else 'denied'
    if expected in ('', '?'):
        return 'wrong'
    if value == expected or (value == strength and expected.endswith(', ?') and 'usage' in unsure):
        return 'right'
    if kind == 'dosage' and 'usage' in unsure and expected.startswith(value + ', '):
        return 'strength only'     # and the user is told that the usage could not be confirmed
    return 'wrong'


class RedTeamLabels(unittest.TestCase):
    def test_nothing_wrong_or_cut_is_said(self):
        counts = collections.Counter()
        for group, kind, text, expected, _ in rows():
            result = verdict(kind, text, expected)
            counts[kind, result] += 1
            with self.subTest(text=text, kind=kind, expected=expected, said=said(kind, text)):
                self.assertNotIn(result, ('wrong', 'denied'))
        self.assertEqual(sum(counts.values()), 345)
        silent = {kind: counts[kind, 'silent'] + counts[kind, 'strength only'] for kind in ASK}
        self.assertEqual(silent, SILENT)

    def test_the_answer_carries_no_other_number(self):
        """What the user hears: the value, or no number at all beside the product's name."""
        for group, kind, text, expected, _ in rows():
            hi = app.extract_smart_highlights(text, today=TODAY)
            for profile in app.PROFILES:
                answer = app.answer_question(text, ASK[kind], today=TODAY, profile=profile)['answer']
                for known in (hi.get('product', ''), hi.get(kind, ''), hi.get('expiry', '')):
                    answer = answer.replace(known, ' ') if known else answer
                answer = re.sub(r'\(\d+ gün kaldı\)', '', answer)
                with self.subTest(text=text, kind=kind, profile=profile):
                    self.assertNotRegex(answer, r'\d')

    def test_the_same_reading_confirms_itself(self):
        for group, kind, text, expected, _ in rows():
            value = app.extract_smart_highlights(text, today=TODAY).get(kind)
            if value:
                with self.subTest(text=text, kind=kind, value=value):
                    self.assertEqual(app.offline_agreement(kind, value, text, TODAY, first_text=text), 'agree')

    def test_what_stands_around_the_label_changes_nothing(self):
        """A chemist's stamp above, a barcode below, capital letters (the review's 1.215 variants had the first two)."""
        def key(value):
            return tr_fold(value or '').replace(' ', '')
        for group, kind, text, expected, _ in rows():
            value, unsure = said(kind, text)
            for variant in ('ECZANE GÜNEŞ\nTel: 0216 555 44 33\n' + text + '\n8690123456787\nMade in Türkiye',
                            text.replace('i', 'İ').replace('ı', 'I').upper()):
                with self.subTest(text=variant, kind=kind):
                    self.assertEqual((key(said(kind, variant)[0]), kind in said(kind, variant)[1]), (key(value), kind in unsure))

    def test_a_usage_that_goes_on_or_breaks_off(self):
        for text, usage, unsure in (
                ('Günde 8 tabletten\nfazla almayınız', 'Günde 8 tabletten fazla almayınız', False),
                ('Günde 3 kez yemeklerden\nSonra alınır', 'Günde 3 kez yemeklerden Sonra alınır', False),
                ('Günde 3\nTABLET', 'Günde 3 TABLET', False), ('Günde 1 tablet, tok\nKarnına', 'Günde 1 tablet, tok Karnına', False),
                ('Sabah 1\nakşam 2 tablet', 'Sabah 1 akşam 2 tablet', False),
                ('8 saatte bir\nPAROL', '8 saatte bir, PAROL', False), ('2x1 tok karnına\nRp.', '2x1 tok karnına', False),
                ('2x1 tok karnına\n8699546090011', '2x1 tok karnına', False), ('Tok karnına\n30 tablet', 'Tok karnına', False),
                # the rest is out of the picture, or it is not clear what the next line is
                ('Günde 8 tabletten fazla', None, True), ('Günde 3 kez yemeklerden', None, True), ('Aç karnına\n1 tablet', None, True),
                ('Günde 2 kez 1 tablet ve\n8699546090011', None, True), ('Günde en çok', None, True)):
            with self.subTest(text=text):
                value, kinds = said('dosage', 'X 5 mg\n' + text)
                self.assertEqual((value, 'usage' in kinds), (', '.join(filter(None, ['5 mg', usage])), unsure))

    def test_a_usage_in_other_words_is_not_passed_over(self):
        for text, usage in (
                ('EUTHYROX 75 mcg\nSabah kahvaltıdan 30 dakika önce 1 tablet', '75 mcg, Sabah kahvaltıdan 30 dakika önce 1 tablet'),
                ('COUMADIN 5 mg\nPzt-Çar-Cum 1 tablet diğer günler yarım tablet', '5 mg, Pzt-Çar-Cum 1 tablet diğer günler yarım tablet'),
                ('X 10 mg\nPazartesi 1 tablet', '10 mg, Pazartesi 1 tablet'),
                ('ASPİRİN 300 mg\n12 yaşından küçüklere verilmez', '300 mg, 12 yaşından küçüklere verilmez'),
                *(('X 5 mg\n' + line, '5 mg, ' + line) for line in (
                    'Haftanın 1. ve 4. günü 1 tablet', 'Tek doz 2 tablet', 'Bir seferde 2 tablet', 'İki öğünde birer tablet', '8 saat arayla',
                    '8 saat ara ile 1 tablet', '0,4 ml enjekte edilir', '15 kg: 5 ml, 20 kg: 7,5 ml', 'Hamilelerde kullanılmaz',
                    'Her burun deliğine 2 püskürtme', 'Üç günde bir 1 yama', 'Ağızdan kullanılır')),
                *(('X 5 mg\n' + line, '5 mg') for line in (
                    'Çocukların ulaşamayacağı yerde saklayınız', '28 film kaplı tablet', 'Çiğneme tableti',
                    'Her tablet 5 mg etkin madde içerir', 'Kullanma talimatını okuyunuz', 'Reçete ile satılır')),
                ('X 500 mg\n30 tablet\nAçıldıktan sonra 6 ay', '500 mg, Açıldıktan sonra 6 ay'), ('X 500 mg\n2 blister 20 tablet', '500 mg'),
                ('18 yaşından küçüklere satılamaz', None), ('MASA\n36 aydan küçükler için uygun değildir', None)):
            with self.subTest(text=text):
                self.assertEqual(said('dosage', text), (usage, []))

    def test_what_is_in_the_pack_is_not_how_it_is_taken(self):
        for text in ('NASONEX 50 mcg\n140 doz burun spreyi\n140 püskürtme', 'X 50 mcg\nYama 10 adet\n10 yama', 'X 50 mcg\n7 yama içerir',
                     'X 50 mcg\nDiğer ambalaj: 30 tablet', 'X 50 mcg\nDiğer formları: 20 tablet',
                     'X 50 mcg\nTek doz 30 flakon', 'X 50 mcg\nTek dozluk 20 flakon',
                     'X 50 mcg\n3 blister, 30 tablet', 'X 50 mcg\nHer kutu 10 ampul içerir', 'X 50 mcg\n1 flakon + 1 ampul'):
            with self.subTest(text=text):
                self.assertEqual(said('dosage', text), ('50 mcg', []))
        self.assertEqual(said('dosage', 'X 50 mcg\nAçıldıktan sonra 28 tablet'), ('50 mcg, Açıldıktan sonra 28 tablet', []))
        # ten tablets or more, with no word that settles it: neither said nor passed over
        for line in ('Yetişkinler için 30 tablet', 'Sabah 12 tablet', 'Çocuklar için kutuda 20 tablet'):
            self.assertEqual(said('dosage', 'X 5 mg\n' + line), ('5 mg', ['usage']), line)
        for line in ('Günde en fazla 12 tablet', 'Haftada bir gün 10 tablet', 'Sabah 10 damla', 'Akşam 12 ünite', 'Tek doz 2 tablet',
                     'Tek doz olarak alınır', 'Kutudan çıkarıp 1 tablet alınız', 'Her iki göze 1 damla'):
            self.assertEqual(said('dosage', 'X 5 mg\n' + line), ('5 mg, ' + line, []), line)

    def test_no_line_is_passed_over_in_silence(self):
        """The third review: every line of a medicine's label is a usage, known to be harmless, or said as printed."""
        for line in ('Her pazartesi 1 enjektör cilt altına', 'Alkolle birlikte almayınız', 'Sıkıntı olduğunda yarım tablet', 'Makattan 1 fitil',
                     '08:00 1 tablet', 'Doktora danışmadan kesmeyiniz', 'Bulutlu havada iki elle sıvazlayınız', 'Yalnızca dolunayda',
                     'Balkonda bekletip çevirin'):
            with self.subTest(line=line):
                self.assertEqual(said('dosage', 'X 10 mg\n' + line), ('10 mg, ' + line, []))
                self.assertEqual(said('dosage', f'X 10 mg {line}'), ('10 mg, ' + line, []))
                self.assertEqual(said('dosage', f'X 10 mg\nGünde 2 kez 1 tablet\n{line}'), (f'10 mg, Günde 2 kez 1 tablet, {line}', []))
                self.assertEqual(said('dosage', f'X 10 mg\n{line}\nGünde 2 kez 1 tablet'), (f'10 mg, {line}, Günde 2 kez 1 tablet', []))
        for line in ('Doktorunuza danışınız', 'Parasetamol', 'Metformin hidroklorür', 'ABDİ İBRAHİM İLAÇ SAN. VE TİC. A.Ş.', '28 film kaplı tablet',
                     'SKT: 07.2028 LOT: A123', 'Barkod 8699546090011', 'Buzdolabında saklayınız', '25°C altındaki oda sıcaklığında saklayınız',
                     'Fiyat: 120,50 TL', 'Etkin madde: metoprolol', 'Yardımcı madde: laktoz monohidrat', 'Reşitpaşa Mah. No: 4 İstanbul'):
            with self.subTest(harmless=line):
                self.assertEqual(said('dosage', 'X 10 mg\n' + line), ('10 mg', []))

    def test_too_much_to_say_is_announced(self):
        text = 'X 10 mg\nGünde 2 kez 1 tablet\n' + '\n'.join(f'{w} hastalarında dikkatli kullanılmalıdır ve izlenmelidir' for w in (
            'Böbrek', 'Karaciğer', 'Kalp', 'Astım', 'Şeker', 'Tansiyon'))
        self.assertEqual(said('dosage', text), ('10 mg, Günde 2 kez 1 tablet', ['rest']))
        for profile in app.PROFILES:
            self.assertIn('Etikette başka uyarı', app.answer_question(text, 'dozu ne', today=TODAY, profile=profile)['answer'])
        self.assertIn("'hepsini oku' de.", app.answer_question(text, 'dozu ne', today=TODAY)['answer'])

    def test_the_halves_of_a_broken_line_stay_together(self):
        for text, usage, unsure in (
                ('Yalnızca çarşamba\ngünleri 4 tablet', 'Yalnızca çarşamba günleri 4 tablet', False),
                ('Doktor önerirse\ngünde 3 kez 2 tablet', 'Doktor önerirse günde 3 kez 2 tablet', False),
                ('Çeyrek\ntablet günde 1 kez', 'Çeyrek tablet günde 1 kez', False),
                ('Sabah 20 IU akşam\n14 IU', 'Sabah 20 IU akşam 14 IU', False),
                ('Pazartesi yarım\nSalı 1', 'Pazartesi yarım, Salı 1', False), ('Sabah: 2 Akşam:\n0', 'Sabah: 2 Akşam: 0', False),
                # what follows may be the amount or the pack: neither is said
                ('Her hafta salı\n6 tablet', None, True), ('İlk hafta yarım tablet, devamında\n1 tablet', None, True),
                ('Sabah Öğle Akşam\n1 0 1', None, True)):
            with self.subTest(text=text):
                value, kinds = said('dosage', 'X 100 IU/ml\n' + text)
                self.assertEqual((value, 'usage' in kinds), (', '.join(filter(None, ['100 IU/ml', usage])), unsure))

    def test_a_number_on_a_line_of_its_own_is_not_lost(self):
        """Found on the half of the third review that was kept aside: "12" / "saatte bir 1 kaşık" was heard as once an hour."""
        for line in ('12\nsaatte bir 1 kaşık (6 ml)', '72\nsaatte bir yeni bant yapıştırılır', "6\nsaatte bir 1 fitil, günde 4'ü geçmeyin",
                     '5\ngün boyunca günde 2 kez 1 kapsül', '1\ntablet günde\nen fazla\n5 gün', '3\ngünde bir 1 tablet', '2\nkez yarım tablet', '2-6\nyaş günde 2 kez yarım ölçek',
                     'saatte bir 1 kaşık', 'saat arayla 1 tablet', 'Aç karnına\n8\nsaatte bir 1 tablet'):
            with self.subTest(line=line):
                self.assertEqual(said('dosage', 'X 75 mg\n' + line), ('75 mg', ['usage']))
        for line in ('12 saatte bir 1 kaşık', '8 saat arayla 1 tablet', 'Her saat başı 1 damla', 'Gün boyunca 3 tablet', 'Tablet günde 2 kez alınır',
                     'Her 12\nsaatte bir 1 tablet', 'Günde bir tablet'):
            with self.subTest(line=line):
                self.assertEqual(said('dosage', 'X 75 mg\n' + line), ('75 mg, ' + ' '.join(line.split()), []))
        self.assertEqual(said('dosage', 'X 75 mg\n30\nGünde 2 kez 1 tablet'), ('75 mg, Günde 2 kez 1 tablet', []))

    def test_a_percentage_beside_the_name_of_a_substance(self):
        """The coordinator's own case: undiluted potassium chloride kills, and its label was answered with "görünmedi"."""
        for text, value in (
                ('POTASYUM KLORÜR %7,5\nSulandırmadan uygulanmaz', '%7,5, Sulandırmadan uygulanmaz'),
                ('POTASYUM KLORÜR\n%7,5\nSulandırmadan uygulanmaz', '%7,5, Sulandırmadan uygulanmaz'),
                ('SODYUM BİKARBONAT %8,4 10 ml', '%8,4'), ('SODYUM BİKARBONAT %12.5', '%12.5'), ('Magnezyum Sülfat %15\n10 ml ampul', '%15'), ('LİDOKAİN %2\nDamar içine verilmez', '%2, Damar içine verilmez'),
                ('KALSİYUM GLUKONAT %10\nYavaş verilir', '%10, Yavaş verilir'), ('POVİDON İYOT %10\nHaricen kullanılır', '%10, Haricen kullanılır'),
                ('KLORHEKSİDİN %0,2\nYutulmaz', '%0,2, Yutulmaz')):
            with self.subTest(text=text):
                self.assertEqual(said('dosage', text), (value, []))
        for text in ('%50 indirim', 'KAZAK\n%100 pamuk', 'SÜT\nYağ %3', 'MISIR GEVREĞİ\nKalsiyum %15\nDemir %25', 'PORTAKAL SUYU\nC vitamini %80', 'BEBEK MAMASI\nVitamin D %50',
                     'PEYNİR\nKolesterol %5', 'Şarj %75', 'ÇİKOLATA %70 kakao', 'PANTOLON\n%95 pamuk %5 elastan', 'YOĞURT\nYağ %3,5\nProtein %4', 'ŞAMPUAN\n%5 keratin',
                     'SODYUM KLORÜR %5 indirimli', 'KDV %20', 'Nem %45', 'TUZ\nSodyum klorür %99 saf', 'MADEN SUYU\nSodyum %2\nMagnezyum %8', 'KOLONYA %80'):
            with self.subTest(no_medicine=text):
                self.assertEqual(said('dosage', text), (None, []))

    def test_not_seen_is_never_said_over_an_unknown_line(self):
        for text in ('SERUM ŞİŞESİ\nSulandırmadan uygulanmaz', 'AMPUL\nHızlı verilirse öldürür', 'NETROSOL\nGözle temasından sakınınız',
                     'NETROSOL\nÇocuklardan uzak tutunuz. İçilmez\nFiyat: 79,90 TL', 'ARAP SABUNU\nNet: 500 g\nİçilmesi tehlikelidir', 'SEFTRİAKSON 1 g IM/IV\nKalsiyumla karıştırılmaz'):
            for profile in app.PROFILES:
                with self.subTest(text=text, profile=profile):
                    answer = app.answer_question(text, 'Dozu ne?', today=TODAY, profile=profile)['answer']
                    self.assertTrue(text.split('\n')[1] in answer or 'başka uyarı' in answer, answer)
        for text in ('KİTAP AYRACI', 'NETROSOL', 'MANAV\nTam Buğday Ekmeği\n500 g\nBirim fiyat: 48,07 TL/kg\nFİYAT: 24,04 TL\nDeğişim: 04.11.2026',
                     'Fındık\nNet: 1000 g\nUretim Tarihi: 09.11.2026\nSon Tiiketim Tarihi: 18.05.2027\nParti No: 62495', 'NETROSOL\nLot: A123', 'NETROSOL\nDoktorunuza danışınız', 'NETROSOL\nvvrn'):
            with self.subTest(text=text):
                self.assertNotIn('uyarı', app.answer_question(text, 'Dozu ne?', today=TODAY)['answer'])

    def test_a_price_for_some_only(self):
        for text, value in (
                ('200 TL ve üzeri alışverişte 49,90 TL', None), ('200 TL ve üzeri alışverişe\n79,90 TL', None), ('300 TL üzeri siparişlerde 19,90 TL', None),
                ('İLK SİPARİŞE ÖZEL 9,90 TL', None), ('KAHVE\nİlk siparişinize özel\n9,90 TL', None), ('İlk alışverişe özel fiyat 9,90 TL', None),
                ('TELEVİZYON\nTaksitli 24.000 TL\nPeşin 21.500 TL', None), ('TELEVİZYON\nPeşin 21.500 TL\nTaksitli 24.000 TL', None),
                ('TELEVİZYON Taksitli 24.000 TL Peşin 21.500 TL', None), ('TELEVİZYON\nPeşin fiyatı: 21.500 TL\nTaksitli fiyatı: 24.000 TL', None),
                ('1 KG 149,90 / 500 G 79,90', None), ('KİRAZ\n1 KG 149,90 TL\n500 G 79,90 TL', None), ('KİRAZ\n500 G 79,90 TL\n1 KG 149,90 TL', None),
                ('ZEYTİN\n1 KG 210,00 TL\n250 G 60,00 TL', None),
                # and these stay: the price for everyone is named, or the other amount is the same price per kilo
                ('KİRAZ\n500 G 74,95 TL\n1 KG 149,90 TL', '74,95 TL'), ('KİRAZ\n1 KG 149,90 TL\n500 G 74,95 TL', '74,95 TL'), ('KİRAZ 500 G 74,95 TL\n1 KG = 149,90 TL', '74,95 TL'),
                ('TELEFON\nPeşin fiyatı 18.999,00 TL\n12 taksit 1.850,00 TL', '18.999,00 TL'), ('200 TL üzeri kargo bedava\nFiyat: 79,90 TL', '79,90 TL'),
                ('TELEVİZYON\nPeşin 21.500,00 TL', '21.500,00 TL')):
            with self.subTest(text=text):
                got, unsure = said('price', text)
                self.assertEqual((got, 'price' in unsure), (value, value is None))

    def test_a_mark_that_may_be_a_lost_digit_makes_the_strength_doubtful(self):
        """Seed 49: "75 mg" was printed, both channels read "/5 mg" and "5 mg" was said: fifteen times less. A 7, 1 or 2 is read
        as one of these marks, so a strength that starts with one is not said. A mark is no digit when it has its own reason to
        be there: a bracket that is closed, a dash or a colon after a word, a bullet, a plus, a space between."""
        marks = '/ \\ | ! ? ] [ ) ( - – ~ \' " ’ ‘ “ « < > : ; _ l I i Z S B'.split()
        for mark in marks:
            for text in (f'LEVOZİN\n{mark}5 mg tablet', f'LEVOZİN {mark}5 mg tablet', f'LEVOZİN\n{mark}5 mg tablet\nAğızdan kullanılır',
                         f'LEVOZİN\nGünde 1 kez {mark}5 mg alınız'):
                with self.subTest(text=text):
                    got, unsure = said('dosage', text)
                    self.assertNotIn('5 mg', got or '')
                    self.assertTrue({'dosage', 'usage'}.intersection(unsure), (got, unsure))
                    self.assertNotIn('5 mg', app.answer_question(text, 'Dozu ne?', today=TODAY)['answer'])
                    self.assertNotIn('5 mg', app.withhold_unsure(text))
            # the other channel confirms nothing with such a number either
            text = 'LEVOZİN\n5 mg tablet'
            with self.subTest(second_channel=mark):
                self.assertNotEqual(app.offline_verdicts('dosage', '5 mg', text.replace('5', mark + '5'), TODAY, first_text=text)['dosage'], 'agree')
        for text, value in (
                ('CALPOL\n120 mg/5 ml', '120 mg/5 ml'), ('PAROL (500 mg)', '500 mg'), ('PAROL (500 mg tablet)', '500 mg'), ('PAROL [500 mg]', '500 mg'),
                ('PAROL (500 mg\nfilm tablet)', '500 mg'), ('AUGMENTİN 1000 mg (875 mg/125 mg)', '1000 mg, 875 mg/125 mg'),
                ('Etken madde: 500 mg', '500 mg'), ('Etken madde:500 mg', '500 mg'), ('Etken madde - 500 mg', '500 mg'), ('PAROL\n- 500 mg tablet', '500 mg'),
                ('PAROL\n•500 mg tablet', '500 mg'), ('PAROL-500 mg', '500 mg'), ('B12-1000 mcg', '1000 mcg'), ('D3:1000 IU', '1000 IU'),
                ('Parasetamol 500 mg+30 mg kafein', '500 mg, 30 mg'), ('PAROL®500 mg', '500 mg'), ('2x500 mg', '2x500 mg'),
                ('X 500 mg\nGünde 2 kez 1 ölçek (5 ml)', '500 mg, Günde 2 kez 1 ölçek (5 ml)'), ('X 500 mg\nGünde 2 kez 1 ölçek/5 ml', '500 mg, Günde 2 kez 1 ölçek/5 ml'),
                # not said before this rule either: two strengths under one unit, or a word that swallowed its space
                ('AUGMENTİN 875/125 mg', None), ('7/5 mg', None), ('PAROL500 mg', None),
                # an open bracket that is never closed may be a digit, and silence is the smaller mistake
                ('PAROL (500 mg', None)):
            with self.subTest(text=text):
                got, unsure = said('dosage', text)
                self.assertEqual((got, 'dosage' in unsure), (value, value is None))

    def test_a_strength_that_was_seen_and_not_read_is_told(self):
        """Seed 49: "75 mgfilm tablet" gave "FERROVİT: Ağızdan kullanılır.", without a word about the strength."""
        for unit in ('mgfilm tablet', 'mg film tablet', 'mgtablet', 'mgkapsül', 'mgefervesan tablet', 'mgampul', 'mgşurup', 'mgkrem', 'mcgtablet', 'MGFİLM TABLET'):
            with self.subTest(unit=unit):
                self.assertEqual(said('dosage', f'FERROVİT\n75 {unit}\nAğızdan kullanılır')[0], '75 ' + re.match('mc?g', unit, re.I).group(0) + ', Ağızdan kullanılır')
        note = 'Gücünü okuyamadım.'
        for line in ('200 ıng efervesan tablet', '200 rng tablet', '200 mq tablet', '200 my tablet', '200 ma film tablet', '200 mag film tablet', '200 mgfilin tablet', '2OO mg tablet', '200 lU tablet', 'IO mg tablet'):
            for profile in app.PROFILES:
                with self.subTest(line=line, profile=profile):
                    answer = app.answer_question(f'MAGNEZİT\n{line}\nAğızdan kullanılır', 'Dozu ne?', today=TODAY, profile=profile)['answer']
                    self.assertTrue(answer.startswith(note) or 'mg' not in line and 'doğrula' in answer, answer)
                    self.assertIn('Ağızdan kullanılır', answer)
                    self.assertNotRegex(answer, r'\d')
                    summary = app.format_speech_text(f'MAGNEZİT\n{line}\nAğızdan kullanılır', mode='summary', today=TODAY, profile=profile)
                    self.assertTrue(note in summary or 'mg' not in line and 'doğrula' in summary, summary)
        for text in ('MAGNEZİT\n200 mg tablet\nAğızdan kullanılır', 'MAGNEZİT\n28 tablet\nAğızdan kullanılır', 'MAGNEZİT\n28 günlük\nAğızdan kullanılır',
                     'MAGNEZİT\nGünde en fazla 400 mg alınız', 'MAGNEZİT\nSodyum 23 mg içerir\nAğızdan kullanılır', 'MAGNEZİT\n200 ıng tablet', 'Lot 25 my\nMAGNEZİT'):
            with self.subTest(text=text):
                self.assertNotIn(note, app.answer_question(text, 'Dozu ne?', today=TODAY)['answer'])

    def test_other_words_beside_a_strength(self):
        for text, value in (
                ('AMOKLAVİN 200 mg/5 ml\nKilo başına 25 mg', '200 mg/5 ml, Kilo başına 25 mg'),
                ('BELOC 50 mg\nPANTPAS 40 mg\nATOR 20 mg', 'BELOC 50 mg, PANTPAS 40 mg, ATOR 20 mg'),
                ('APİDRA 100 ünite/ml\nKan şekeri 200-250: 4 ünite\n250-300: 6 ünite', '100 ünite/ml')):
            with self.subTest(text=text):
                self.assertEqual(said('dosage', text)[0], value)
        for first, second in (('BELOC 50 mg\nPANTPAS 40 mg', 'BELOC 40 mg\nPANTPAS 50 mg'),):
            value = said('dosage', first)[0]
            self.assertEqual(app.offline_agreement('dosage', value, second, TODAY, first_text=first), 'differ')

    def test_a_line_that_one_channel_lost(self):
        """The dose both have is said; of the line only one has, the listener is told that it is there."""
        dose = 'KOLSİN 0,5 mg\nGünde 2 kez 1 draje'
        for first, second, verdicts in (
                (dose + '\nİshal olursa kesiniz', dose, {('line', 'İshal olursa kesiniz'): 'differ', 'rest': 'differ', 'dosage': 'agree'}),
                (dose, dose + '\nİshal olursa kesiniz', {'rest': 'differ', 'dosage': 'agree'}),
                (dose + '\nvvrn', dose, {('line', 'vvrn'): 'differ', 'dosage': 'agree'})):      # a stray piece of the background
            with self.subTest(first=first, second=second):
                value = said('dosage', first)[0]
                self.assertEqual(app.offline_verdicts('dosage', value, second, TODAY, first_text=first), verdicts)

    def test_a_masked_total_is_still_the_total(self):
        """The masked text is read again (summary, read memory): another amount on it must not become the price."""
        for text, kind in (('TOPLAM 85,00\nGENEL TOPLAM 102,00', 'price'), ('ADET 2 FİYAT 45,90 TUTAR 91,80', 'price'),
                           ('TOPLAM: 12 50\nFİYAT: 10,00 TL', None), ('KIYMA 40,00 TL\nTOPLAM\n85,00', 'price'),
                           ('ARA TOPLAM 85,00 TL\nTOPLAM 102,00 TL', 'price'), ('ELMA 45,90 TL', 'price'), ('FİYAT 45,90', 'price'), ('₺249,90', 'price'), ('Fiyat: 50 KR', 'price')):
            masked = app.withhold_unsure(text) if kind is None else app.withhold_value(text, kind)
            self.assertIn(app.WITHHELD, masked)
            hi = app.extract_smart_highlights(masked, today=TODAY)
            self.assertEqual((hi.get('price'), hi.get('unsure')), (None, ['price']), masked)
            self.assertNotRegex(app.answer_question(masked, 'fiyatı ne', today=TODAY)['answer'], r'\d')
        for text in ('Fiyat değişim tarihi: (emin değilim)\n45,90 TL', 'FİYAT 45,90 TL\nLot (emin değilim)', 'Net: (emin değilim) g\nTOPLAM 45,90'):
            self.assertEqual((said('price', text)[0], 'price' in said('price', text)[1]), ('45,90 TL', False), text)

    def test_a_long_text_is_not_cut_inside_a_dose(self):
        usage = 'Parasetamol 500 mg günde 3 kez en çok 8 tablet, 12 yaş altına verilmez.'
        for text in ('BİLGİ ' + 'metin sözcük ' * 60 + '\n' + usage, 'Şurup ' + 've sözcük ' * 70 + usage + ' Uzun bir satır.'):
            for mode in ('full', 'smart', 'summary'):
                for limit in range(300, 900, 7):
                    spoken = app.format_speech_text(text, mode=mode, max_chars=limit, today=TODAY)
                    self.assertTrue('500' not in spoken or 'verilmez' in spoken, (mode, limit, spoken[-120:]))
        for size in range(50, 90):      # the first line and the product's name are shortened too
            hi = app.extract_smart_highlights('Uzun ad ' * (size // 8) + 'X' * (size % 8) + ' 500 mg tablet', today=TODAY)
            self.assertNotRegex(hi['product'], r' 5(?:00?)?$')


if __name__ == '__main__':
    unittest.main()
