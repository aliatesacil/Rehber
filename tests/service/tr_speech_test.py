"""services/ocr/tr_speech.py: written Turkish -> spoken Turkish before TTS."""
import os
import random
import re
import sys
import time
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import tr_speech as ts  # noqa: E402


class NumberWords(unittest.TestCase):
    def test_numbers(self):
        cases = {0: 'sıfır', 1: 'bir', 10: 'on', 11: 'on bir', 19: 'on dokuz', 20: 'yirmi', 99: 'doksan dokuz',
                 100: 'yüz', 101: 'yüz bir', 200: 'iki yüz', 999: 'dokuz yüz doksan dokuz', 1000: 'bin',
                 1001: 'bin bir', 1250: 'bin iki yüz elli', 2000: 'iki bin', 2026: 'iki bin yirmi altı',
                 10000: 'on bin', 100000: 'yüz bin', 1000000: 'bir milyon', 2500000: 'iki milyon beş yüz bin',
                 1000000000: 'bir milyar', -3: 'eksi üç'}
        for n, words in cases.items():
            self.assertEqual(ts.number_words(n), words, n)

    def test_digits_and_letters(self):
        self.assertEqual(ts.digits_words('0532'), 'sıfır beş üç iki')
        self.assertEqual(ts.spell_letters('PTT'), 'pe te te')
        self.assertEqual(ts.spell_letters('qr'), 'kü re')


class Normalize(unittest.TestCase):
    def check(self, cases):
        for written, spoken in cases.items():
            self.assertEqual(ts.normalize(written), spoken, written)

    def test_medicine_label(self):
        self.check({
            'SKT: 12.2027. Doz: 500 mg, günde 2x1.':
                'son kullanma tarihi: Aralık iki bin yirmi yedi. Doz: beş yüz miligram, günde iki kere bir.',
            'S.K.T. 03/2028': 'son kullanma tarihi Mart iki bin yirmi sekiz',
            'EXP 03/27': 'son kullanma Mart iki bin yirmi yedi',
            'Son kullanma tarihi: 09/26': 'Son kullanma tarihi: Eylül iki bin yirmi altı',
            'PARASETAMOL 500 MG': 'parasetamol beş yüz miligram',
            '2,5 ml şurup': 'iki virgül beş mililitre şurup',
            '5 mg/ml': 'beş miligram bölü mililitre',
            '1/2 tablet': 'yarım tablet',          # "ikide bir" is also "every now and then"
            '3/4 tablet': 'dörtte üç tablet',
            '3-5 gün': 'üç ile beş gün',
            'Ateş 37,5°C': 'Ateş otuz yedi virgül beş derece',
        })

    def test_dates_and_times(self):
        self.check({
            '15.03.2027 tarihinde': 'on beş Mart iki bin yirmi yedi tarihinde',
            '2027-03-15': 'on beş Mart iki bin yirmi yedi',
            'Bugün 10 Aralık 2026, Perşembe.': 'Bugün on Aralık iki bin yirmi altı, Perşembe.',
            'Saat 23:50.': 'Saat yirmi üç elli.',
            'Saat 09:05': 'Saat dokuz sıfır beş',
            'Saat 10:00': 'Saat on',
            'saat 14.30 gibi': 'saat on dört otuz gibi',
        })

    def test_money_and_percent(self):
        self.check({
            'Fiyat 12,50 TL': 'Fiyat on iki lira elli kuruş',
            '₺1.250,00': 'bin iki yüz elli lira',
            'Toplam: 1.250,90 TL': 'Toplam: bin iki yüz elli lira doksan kuruş',
            'Bu 50 TL banknot.': 'Bu elli lira banknot.',
            '12,5 TL': 'on iki lira elli kuruş',
            '%20 indirim': 'yüzde yirmi indirim',
            '%2,5 faiz': 'yüzde iki virgül beş faiz',
            'KDV dahil': 'ka de ve dahil',
        })

    def test_numbers_in_text(self):
        self.check({
            '1.000.000 kişi': 'bir milyon kişi',
            "2027'de": 'iki bin yirmi yedide',
            "4'e kadar": 'dörde kadar',
            "24'te": 'yirmi dörtte',
            '3. kat': 'üçüncü kat',
            '100 yaşında': 'yüz yaşında',
            'Hava -5 derece': 'Hava eksi beş derece',
            'Barkod 8690504012345': 'Barkod sekiz altı dokuz sıfır beş sıfır dört sıfır bir iki üç dört beş',
            'No: 007': 'numara sıfır sıfır yedi',
            'Telefon: 0532 123 45 67': 'Telefon: sıfır beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi',
            '+90 532 123 45 67': 'artı doksan, beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi',
        })

    def test_abbreviations_links_and_capitals(self):
        self.check({
            "PTT'ye git": 'pe te teye git',
            'USB kablo': 'u se be kablo',
            'QR kod': 'kü ar kod',
            'Dr. Ayşe, Cad. No: 5': 'doktor Ayşe, caddesi numara beş',
            'ornek.com.tr': 'ornek nokta kom nokta te re',
            'https://www.saglik.gov.tr/ilac': 'saglik nokta gov nokta te re',
            'ELLİ TÜRK LİRASI': 'elli türk lirası',
            'Ekmek & su': 'Ekmek ve su',
            'Kapak (500 mg)': 'Kapak, beş yüz miligram,',
        })

    def test_plain_prose_is_untouched(self):
        for text in ('Kim var? Ali.', 'Görüntü bulanık. Biraz daha uzaklaştırın.',
                     'Hâlâ çalışıyorum, az kaldı.', 'Işık açık mı?', 'Koyu gri.'):
            self.assertEqual(ts.normalize(text), text)

    def test_no_digit_survives_common_answers(self):
        for text in ('SKT 12.2027, 500 mg, 2x1, %10, 12,50 TL, 23:50, 15.03.2027, 0532 123 45 67, 3-5, 1/2, 4\'e',
                     'Saat 23:50. Bugün 11 Aralık 2026.', 'Tutar 1.250,90 TL. KDV %20.'):
            spoken = ts.normalize(text)
            self.assertFalse(any(ch.isdigit() for ch in spoken), spoken)

    def test_empty(self):
        self.assertEqual(ts.normalize(''), '')
        self.assertEqual(ts.normalize(None), '')

    # --- 20 Dec 2026: the improvement report's list and what was found next to it ------------------------------
    def test_decimal_dot_is_never_thousands(self):
        self.check({
            '0.5 mg': 'sıfır virgül beş miligram',
            '0.125 mg': 'sıfır virgül yüz yirmi beş miligram',       # was "yüz yirmi beş miligram": 1000 times the dose
            '0.0125 mg': 'sıfır virgül sıfır yüz yirmi beş miligram',
            '3.5 km': 'üç virgül beş kilometre',
            '2.5 ml': 'iki virgül beş mililitre',
            '37.5°C': 'otuz yedi virgül beş derece',
            '0.05%': 'yüzde sıfır virgül sıfır beş',
            '%0.05': 'yüzde sıfır virgül sıfır beş',
            '0.9% NaCl': 'yüzde sıfır virgül dokuz NaCl',
            '12.50 TL': 'on iki lira elli kuruş',
            '₺12.50': 'on iki lira elli kuruş',
            '12.50 lira': 'on iki lira elli kuruş',
            '$5.99': 'beş dolar doksan dokuz sent',
            'Pi 3.14': 'Pi üç nokta on dört',                        # no unit: as printed
        })

    def test_thousands_and_both_separators(self):
        self.check({
            '1.250 TL': 'bin iki yüz elli lira',
            '12.500 TL': 'on iki bin beş yüz lira',
            '1.250.000 TL': 'bir milyon iki yüz elli bin lira',
            '1,250.90 TL': 'bin iki yüz elli lira doksan kuruş',
            '1.250.90 TL': 'bin iki yüz elli lira doksan kuruş',
            '€1,234.56': 'bin iki yüz otuz dört avro elli altı sent',
            '50.000 IU': 'elli bin ünite',
            '1.200.000 IU': 'bir milyon iki yüz bin ünite',
            '1.000 mg tablet': 'bin miligram tablet',
            '1.500 mg': 'bin beş yüz miligram',
            '1250.5 ml': 'bin iki yüz elli virgül beş mililitre',
            '42,505 TL': 'kırk iki virgül beş yüz beş lira',          # was "kırk iki,beş yüz beş lira"
        })

    def test_an_ambiguous_dose_also_says_how_it_is_written(self):
        self.check({
            'Doz: 1.250 mg, günde 2x1.':
                'Doz: bin iki yüz elli miligram, yazılışı bir nokta iki yüz elli, günde iki kere bir.',
            '1.125 mg tablet': 'bin yüz yirmi beş miligram, yazılışı bir nokta yüz yirmi beş, tablet',
            '1.500 kg elma': 'bin beş yüz kilogram, yazılışı bir nokta beş yüz, elma',      # a shop scale prints three decimals
            '(1.250 ml)': 'bin iki yüz elli mililitre, yazılışı bir nokta iki yüz elli,',
            '%12.500': 'yüzde on iki bin beş yüz, yazılışı on iki nokta beş yüz',
        })
        for text in ('1.250 TL', '1.250 m', '1.250 kcal', '1.250 adet', '1.250 IU', '1.500 mg', '1,250 mg', '1250 mg'):
            self.assertNotIn('yazılışı', ts.normalize(text), text)

    def test_split_digits_are_not_joined(self):
        self.check({
            '5 00 mg': 'beş, sıfır sıfır miligram',
            '2 50 mg': 'iki, elli miligram',
            '1 250 TL': 'bir, iki yüz elli lira',
            'Vitamin D3 1000 IU': 'Vitamin D üç, bin ünite',          # never "üç bin ünite"
            'SKT 12.2027 500 mg': 'son kullanma tarihi Aralık iki bin yirmi yedi, beş yüz miligram',
            '10.12.2026 18:42': 'on Aralık iki bin yirmi altı, on sekiz kırk iki',
            '05 mg': 'sıfır beş miligram',
        })

    def test_expiry_date_formats(self):
        march = 'son kullanma tarihi: Mart iki bin yirmi sekiz'
        self.check({
            'SKT: 2028/03': march, 'SKT: 2028-03': march, 'SKT: 2028.03': march, 'SKT: 03-2028': march, 'SKT: 03 2028': march,
            'SKT: 032028': march, 'SKT: 03-28': march, 'SKT: 03/28': march, 'S.K.T.: 03.2028': march, 'skt: 03.28': march,
            'Son Kul. Tar.: 03/28': march,
            'STT: 03.2028': 'son tüketim tarihi: Mart iki bin yirmi sekiz',
            'EXP. DATE: 03/2028': 'son kullanma: Mart iki bin yirmi sekiz',
            'EXP JUN 2027': 'son kullanma Haziran iki bin yirmi yedi',
            '2027.03.15': 'on beş Mart iki bin yirmi yedi', '2027/03/15': 'on beş Mart iki bin yirmi yedi',
            '03-2028': 'Mart iki bin yirmi sekiz',
            '01.03.2027-15.03.2027': 'bir Mart iki bin yirmi yedi ile on beş Mart iki bin yirmi yedi',
            "15.03.2027'den": 'on beş Mart iki bin yirmi yediden',
            'Randevu tarihi: 10.12': 'Randevu tarihi: on nokta on iki',      # not October 2012
            '13.2027': 'on üç nokta iki bin yirmi yedi',              # no such month: as printed
        })
        # the same shapes that are not dates
        self.check({
            '10-2000 mg': 'on ile iki bin miligram', '2028.03 TL': 'iki bin yirmi sekiz lira üç kuruş',
            '2026-2027': 'iki bin yirmi altı ile iki bin yirmi yedi', '2026/2027 sezonu': 'iki bin yirmi altı iki bin yirmi yedi sezonu',
            'Exp Kargo': 'Exp Kargo',
        })

    def test_money_next_to_other_numbers(self):
        self.check({
            '2 x 12,50 TL': 'iki kere on iki lira elli kuruş',         # was "iki x" / "iki kere on iki,elli lira"
            '3x12.50 TL': 'üç kere on iki lira elli kuruş',
            '12,50 ₺ 3 adet': 'on iki lira elli kuruş üç adet',        # was "elli üç lira"
            '₺12 ₺15': 'on iki lira on beş lira',
            '24 saat 12.50 TL': 'yirmi dört saat on iki lira elli kuruş',
            '0,50 TL': 'elli kuruş', '0,00 TL': 'sıfır lira',
            '45,90 TL/kg': 'kırk beş lira doksan kuruş bölü kilogram',
            '-12,50 TL': 'eksi on iki lira elli kuruş',
            "50 TL'lik": 'elli liralık', "12,50 TL'ye": 'on iki lira elli kuruşa', "50 TL'den": 'elli liradan',
        })

    def test_ranges_and_signs(self):
        self.check({
            '100-200 mg': 'yüz ile iki yüz miligram', '0.5-1 mg': 'sıfır virgül beş ile bir miligram',
            '100 mg-200 mg': 'yüz miligram ile iki yüz miligram',
            '2-8°C': 'iki ile sekiz derece', '2°C-8°C': 'iki derece ile sekiz derece', '2 °C - 8 °C': 'iki derece ile sekiz derece',
            '-2°C-8°C': 'eksi iki derece ile sekiz derece',
            '%5-10': 'yüzde beş ile on', '5-10%': 'yüzde beş ile on',
            '08:00-17:00': 'sekiz ile on yedi', '10-20 TL': 'on ile yirmi lira', '3 - 5 gün': 'üç ile beş gün',
            '3-5. gün': 'üç ile beşinci gün',
            '-18°C': 'eksi on sekiz derece', '- 18 °C': 'eksi on sekiz derece', '+4°C': 'artı dört derece', '±5': 'artı eksi beş',
            '- 500 mg tablet': 'beş yüz miligram tablet', 'Parol -500 mg': 'Parol, beş yüz miligram',   # a list dash
            '5 yıldız - 3 oda': 'beş yıldız, üç oda',
            '≤5 mg': 'en çok beş miligram', '-%5': 'eksi yüzde beş',
        })

    def test_slashes(self):
        self.check({
            '1x1/2': 'bir kere yarım', '1x1/2 tablet': 'bir kere yarım tablet', '1 1/2 tablet': 'bir buçuk tablet',
            '½ tablet': 'yarım tablet', '2½ ölçek': 'iki buçuk ölçek', '1/4 tablet': 'dörtte bir tablet', '1/2': 'ikide bir',
            '200 mg / 5 ml': 'iki yüz miligram bölü beş mililitre', '250mg/5ml': 'iki yüz elli miligram bölü beş mililitre',
            '875/125 mg': 'sekiz yüz yetmiş beş bölü yüz yirmi beş miligram',
            '5/10 mg tablet': 'beş bölü on miligram tablet',           # two drugs, not "onda beş" (a tenth of it)
            '2/1000 mg': 'iki bölü bin miligram', '1/10 mg': 'bir bölü on miligram', '1 5/10 mg': 'bir, beş bölü on miligram',
            '1/10': 'onda bir', '2/5': 'iki bölü beş', '1/2-1 tablet': 'yarım ile bir tablet',
            '1.250 mg/5 ml': 'bin iki yüz elli miligram bölü beş mililitre, yazılışı bir nokta iki yüz elli',
            '875 mg/125 mg': 'sekiz yüz yetmiş beş miligram, yüz yirmi beş miligram',
            '5 mg/kg/gün': 'beş miligram bölü kilogram bölü gün', '160/4,5 mcg': 'yüz altmış bölü dört virgül beş mikrogram',
            'Tansiyon 120/80 mmHg': 'Tansiyon yüz yirmi bölü seksen milimetre cıva',       # was "seksende yüz yirmi"
            '7/24 açık': 'yedi yirmi dört açık', 'No: 12/3': 'numara on iki bölü üç', 'No: 3/5': 'numara üç bölü beş',
            '1:1000': 'bir bölü bin',
        })

    def test_times_phones_and_codes(self):
        phone = 'sıfır beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi'
        self.check({
            '0532-123-4567': phone, '0532 123 4567': phone, '0532.123.45.67': phone, '05321234567': phone,
            '+905321234567': 'artı doksan, beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi',
            '+90 (532) 123 45 67': 'artı doksan, beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi',
            '0(312) 444 12 34': 'sıfır üç yüz on iki, dört yüz kırk dört, on iki, otuz dört',
            '444 0 333': 'dört yüz kırk dört, sıfır, üç yüz otuz üç', '444 08 33': 'dört yüz kırk dört, sıfır sekiz, otuz üç',
            '0850 222 0 100': 'sıfır sekiz yüz elli, iki yüz yirmi iki, sıfır, yüz',
            "14:30'da": 'on dört otuzda', '12:30:15': 'on iki otuz on beş saniye', '24:00': 'yirmi dört',
            '192.168.1.1': 'yüz doksan iki nokta yüz altmış sekiz nokta bir nokta bir',
            'B12': 'B on iki', '5G': 'beş ge', '500 G': 'beş yüz gram', '10x20x30 cm': 'on kere yirmi kere otuz santimetre',
            '3x500 mg': 'üç kere beş yüz miligram', '2*1': 'iki kere bir', 'Hız (1.50x)': 'Hız, bir nokta elli kere,', 'Faktör X 500 IU': 'Faktör X beş yüz ünite',
            '2 AD X 3,25 TL': 'iki AD kere üç lira yirmi beş kuruş'.replace('AD', 'ad'),
        })

    def test_abbreviations_acronyms_and_suffixes(self):
        self.check({
            '2. Cad. No. 5': 'ikinci cadde numara beş', 'Atatürk Cad. No: 5': 'Atatürk caddesi numara beş',
            '1453. Sk. No:7': 'bin dört yüz elli üçüncü sokak numara yedi', '5.Kat': 'beşinci Kat',
            'COVID-19': 'kovid on dokuz', "SGK'ya": 'se ge kaya', 'İTS': 'i te se', 'SOS': 'es o es', 'ACI SOS': 'acı sos', "SMS'lerinde": 'es em eslerinde', 'LED lamba': 'led lamba',
            'TCKN': 'te ce ka ne', 'pH 5.5': 'pe ha beş nokta beş', 'X Ltd. Şti.': 'X limitet şirketi',
            'KAPI EKRANI ADRESI': 'kapı ekranı adresi', 'VITAMIN': 'vitamin', 'İLACI': 'ilacı',
            "%20'si": 'yüzde yirmisi', "%4'ü": 'yüzde dördü', "500 mg'lık": 'beş yüz miligramlık', "5 kg'lik": 'beş kilogramlık',
            "100 ml'de": 'yüz mililitrede', "30°C'de": 'otuz derecede',
            'Yol bitti.Trafik yoğun': 'Yol bitti.Trafik yoğun',        # was read as a ".tr" address
            'eczane.com.tr': 'eczane nokta kom nokta te re',
        })

    def test_a_number_without_its_first_digit_keeps_the_mark(self):
        # ".5 mg" was said "beş miligram". The digit may be missing from the box or lost by the reader (2.5): say the mark.
        self.check({
            '.5 mg': 'nokta beş miligram', 'Doz: ,5 mg': 'Doz: virgül beş miligram', '.25mg tablet': 'nokta yirmi beş miligram tablet',
            '(.5 ml)': 'nokta beş mililitre,', '%.5': 'yüzde nokta beş', '2x.5 mg': 'iki kere nokta beş miligram',
            '0.25-.5 mg': 'sıfır nokta yirmi beş-nokta beş miligram',
            'Son.5 tablet': 'Son.beş tablet', '... 5 mg': '. beş miligram', 'bitti. 5 mg': 'bitti. beş miligram',
        })

    def test_three_strengths_are_three_numbers(self):
        self.check({                 # was "yüz altmış on iki virgül beş": two strengths heard as one number
            '10/160/12,5 mg': 'on bölü yüz altmış bölü on iki virgül beş miligram',
            '5/160/12.5 mg': 'beş bölü yüz altmış bölü on iki virgül beş miligram',
            '%0.1/0.5': 'yüzde sıfır virgül bir bölü sıfır nokta beş',
        })

    def test_dates_as_the_reader_returns_them(self):
        march, full = 'son kullanma tarihi Mart iki bin yirmi sekiz', 'son kullanma tarihi: on beş Mart iki bin yirmi sekiz'
        self.check({
            'SKT12.2027': 'son kullanma tarihi Aralık iki bin yirmi yedi', 'SKT.12.2027': 'son kullanma tarihi Aralık iki bin yirmi yedi',
            'EXP12.2027': 'son kullanma Aralık iki bin yirmi yedi',
            'SKT 03 / 2028': march, 'SKT 03/ 2028': march, 'SKT 03. 2028': march, 'SKT 03 - 2028': march,
            'SKT: 15 / 03 / 2028': full, 'SKT: 15. 03. 2028': full, 'SKT: 15 03 2028': full,
            'SKT: 15MAR2028': full, 'SKT: 15 MAR 2028': full, 'SKT: 15.MAR.2028': full, 'SKT MAR2028': march,
            '03.2025/03.2028': 'Mart iki bin yirmi beş, Mart iki bin yirmi sekiz',
            '03/2025-03/2028': 'Mart iki bin yirmi beş ile Mart iki bin yirmi sekiz',
            '2025.03-2028.03': 'Mart iki bin yirmi beş ile Mart iki bin yirmi sekiz',
            '15.03.2027/16.03.2027': 'on beş Mart iki bin yirmi yedi, on altı Mart iki bin yirmi yedi',
            'ÜRT: 03.2025': 'üretim tarihi: Mart iki bin yirmi beş',
            '3. 5. 2028': 'üç Mayıs iki bin yirmi sekiz',
        })

    def test_opening_hours_with_dots(self):
        self.check({
            'Saat 10.30-12.00 arası': 'Saat on otuz ile on iki arası', '09.00-18.00': 'dokuz ile on sekiz',
            '9.30 - 17.00 açık': 'dokuz otuz ile on yedi açık',
            '10.50-12.50 TL': 'on virgül elli ile on iki lira elli kuruş',       # an amount is not a time
            '1.15-2.00 mg': 'bir virgül on beş ile iki virgül sıfır sıfır miligram',
            '1.25-2.50': 'bir nokta yirmi beş ile iki nokta elli',
        })

    def test_rates_without_a_unit_and_ordinals_without_a_space(self):
        self.check({
            'Nabız: 72/dk': 'Nabız: yetmiş iki bölü dakika', '3/gün': 'üç bölü gün', '%-5': 'eksi yüzde beş',
            '5.kat': 'beşinci kat', '1.gün': 'birinci gün', '2.ci kat': 'ikinci kat', '3.üncü': 'üçüncü', '15.sokak': 'on beşinci sokak',
            'Parol bitti 5.sonra': 'Parol bitti beş.sonra',
        })

    def test_every_ambiguous_dose_says_how_it_is_written(self):
        # 21 Dec 2026: the note was only added when the short unit stood right behind the number.
        written = ', yazılışı bir nokta iki yüz elli'
        self.check({
            '1.250 miligram': 'bin iki yüz elli miligram' + written, '1.250 MİLİGRAM': 'bin iki yüz elli miligram' + written,
            '1.250 miligramlık tablet': f'bin iki yüz elli miligramlık{written}, tablet',
            "1.250 mg'lık": 'bin iki yüz elli miligramlık' + written, "1.250 mg'dır.": f'bin iki yüz elli miligramdır{written}.',
            '1.250 kilo': 'bin iki yüz elli kilo' + written, 'yüzde 1.250': 'yüzde bin iki yüz elli' + written,
            '1.250-2 mg': f'bin iki yüz elli{written}, ile iki miligram',                  # was "bin iki yüz elli ile iki miligram"
            '1.250-1.500 miligram': f'bin iki yüz elli{written}, ile bin beş yüz miligram',
            '1.250/125 mg': f'bin iki yüz elli{written}, bölü yüz yirmi beş miligram',
            '1.250/5/2 mg': f'bin iki yüz elli{written}, bölü beş bölü iki miligram',
            "%1.250'lik": f'yüzde bin iki yüz ellilik{written}',
            '0.5 miligram': 'sıfır virgül beş miligram', '0.5-1 miligram': 'sıfır virgül beş ile bir miligram',
            "500 mg'lık": 'beş yüz miligramlık', '500 miligramlık': 'beş yüz miligramlık', '1.500 miligram': 'bin beş yüz miligram',
            '1.250-1.300 TL': 'bin iki yüz elli ile bin üç yüz lira',
            '1.250 kilometre': 'bin iki yüz elli kilometre', '1.250 kiloluk': 'bin iki yüz elli kiloluk' + written,
            '2-1.250 kilokalori': 'iki ile bin iki yüz elli kilokalori', '1.250 kere': 'bin iki yüz elli kere',
        })

    def test_two_drugs_are_not_a_month_and_a_year(self):
        self.check({
            '5/2000 mg': 'beş bölü iki bin miligram', '10/2000 IU': 'on bölü iki bin ünite',         # was "Mayıs iki bin mg"
            '10-2000 miligram': 'on ile iki bin miligram', '1.2000 mg': 'bir virgül iki bin miligram',
            # ... but after an expiry label it is a date, and the L behind it is the lot, not litres
            'SKT 12.2027 L 1234': 'son kullanma tarihi Aralık iki bin yirmi yedi L bin iki yüz otuz dört',
            'SKT 2028/03 L 12': 'son kullanma tarihi Mart iki bin yirmi sekiz L on iki',
            'SKT 03-2028 L 12': 'son kullanma tarihi Mart iki bin yirmi sekiz L on iki',
            '12.2027 L 1234': 'Aralık iki bin yirmi yedi L bin iki yüz otuz dört',
            '1:10.000': 'bir bölü on bin', '1:100.000 adrenalin': 'bir bölü yüz bin adrenalin',      # was "bir on.sıfır sıfır sıfır"
        })

    def test_abbreviations_without_a_space(self):
        self.check({
            'Dr.Ayşe': 'doktor Ayşe', 'Prof.Dr.Ali': 'profesör doktor Ali', 'Atatürk Cad.No:5': 'Atatürk caddesi numara beş',
            'T.C.Sağlık Bakanlığı': 'Türkiye Cumhuriyeti Sağlık Bakanlığı', 'vb.şeyler': 've benzeri şeyler',
            'Tel.0532 123 45 67': 'telefon: sıfır beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi',
        })

    def test_a_piece_may_be_normalised_twice(self):
        # 21 Dec 2026: found with 40 000 random texts. A rule ran before the text it needs was there, so only the
        # second pass (the server speaks an already normalised piece) applied it.
        self.check({
            '% =': 'yüzde eşittir', '%+': 'yüzde artı', '%\n500': 'yüzde beş yüz', '% * 1/2': 'yüzde ikide bir',
            '%/ 23:50': 'yüzde yirmi üç elli', '% % mg': 'yüzde yüzde mg', '%%20': 'yüzde yüzde yirmi', '‰ & ‰5': 'binde ve binde beş',
            ': % / = mg-5 2028/03 ': 'yüzde eşittir mg beş, Mart iki bin yirmi sekiz',
            'oran %.': 'oran yüzde.',
            '500Dr. Ayşe': 'beş yüz doktor Ayşe', '3-5Cad.': 'üç ile beş caddesi', 'COVID19': 'kovid on dokuz', 'KDV20': 'ka de ve yirmi',
            '12345EXP 03/27': 'on iki bin üç yüz kırk beş son kullanma Mart iki bin yirmi yedi',
            'LOT1234SKT12.2027': 'lot bin iki yüz otuz dört son kullanma tarihi Aralık iki bin yirmi yedi',
            'SKT:12.2027LOT 45': 'son kullanma tarihi:Aralık iki bin yirmi yedi lot kırk beş',
            'KDV%20': 'ka de ve yüzde yirmi', 'Tutar₺12,50': 'Tutar on iki lira elli kuruş',      # was "KDVyüzde", "Tutaron"
            'TARİH12.2027': 'tarih Aralık iki bin yirmi yedi', '2x1- .tr': 'iki kere bir- .tr',
            'x .tr': 'x .tr', 'Bitti .com': 'Bitti .com', 'Bitti...Trafik': 'Bitti.Trafik', '5‰.tr': 'binde beş .tr', 'Cad..tr': 'caddesi .tr',
            'ornek.com.tr-5': 'ornek nokta kom nokta te re beş', 'EXP / 03/27': 'son kullanma Mart iki bin yirmi yedi',
        })
        for text in ('% =', '%/ 0.5', '% % 12.2027', '500Dr.', '0.5EXP:', 'x .tr', '500 …tr', 'COVID19', '% ≤ 5 mg', '2028/03SKT'):
            said = ts.normalize(text)
            self.assertEqual(ts.normalize(said), said, text)


# ------------------------------------------------------------------------------------- properties on random numbers
_VALUES = {w: i for i, w in enumerate('sıfır bir iki üç dört beş altı yedi sekiz dokuz'.split())}
_VALUES |= {w: 10 * i for i, w in enumerate('on yirmi otuz kırk elli altmış yetmiş seksen doksan'.split(), 1)}


def heard_int(words):
    """What a listener understands: Turkish number words -> (leading zeros, integer). Written apart from the module."""
    zeros = 0
    while words and words[0] == 'sıfır':
        zeros, words = zeros + 1, words[1:]
    total = part = 0
    for w in words:
        if w == 'yüz':
            part = (part or 1) * 100 if part < 10 else part + 100
        elif w in ('bin', 'milyon', 'milyar', 'trilyon'):
            total += (part or 1) * {'bin': 10 ** 3, 'milyon': 10 ** 6, 'milyar': 10 ** 9, 'trilyon': 10 ** 12}[w]
            part = 0
        else:
            part += _VALUES[w]
    return zeros, total + part, bool(words)


def heard_decimal(text):
    whole, mark, frac = re.fullmatch(r'(.+?)(?: (virgül|nokta) (.+))?', text).groups()
    zeros, n, _ = heard_int(whole.split())
    if mark is None:
        return Decimal(n)
    fzeros, f, some = heard_int(frac.split())
    return Decimal(f'{n}.{"0" * fzeros}{f if some else ""}')


MORE = int(os.environ.get('REHBER_TR_SPEECH_FUZZ', '1'))     # 10: the long run (about 90 000 texts)


class RandomNumbers(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(20261220 if MORE == 1 else None)

    def number(self):
        return self.rng.randrange(10 ** self.rng.randrange(1, 13))

    def test_integers_survive_the_round_trip(self):
        for n in list(range(2100)) + [self.number() for _ in range(1000 * MORE)]:
            self.assertEqual(heard_int(ts.number_words(n).split())[1], n)

    def test_decimals_keep_their_size_with_dot_and_comma(self):
        units = {' mg': 'miligram', 'ml': 'mililitre', ' kg': 'kilogram', ' km': 'kilometre', ' mcg': 'mikrogram', '°C': 'derece', '': ''}
        for _ in range(1500 * MORE):
            whole = self.rng.choice((0, 0, self.rng.randrange(1, 10), self.rng.randrange(1, 1000), self.number() % 10 ** 6))
            digits = self.rng.randrange(1, 5)
            frac = f'{self.rng.randrange(10 ** digits):0{digits}d}'
            mark, (unit, spoken) = self.rng.choice('.,'), self.rng.choice(list(units.items()))
            if mark == '.' and digits == 3 and 0 < whole < 1000:
                continue                                   # 1.250: the next test
            if mark == '.' and 1 <= whole <= 12 and digits == 4 and frac[:2] in ('19', '20'):
                continue                                   # 12.2027: a date
            if 1900 <= whole < 2100:
                continue                                   # 2028.03: a date
            said = ts.normalize(f'{whole}{mark}{frac}{unit}')
            if spoken:
                self.assertTrue(said.endswith(' ' + spoken), said)
                said = said[:-len(spoken) - 1]
                self.assertNotIn('nokta', said)
            self.assertEqual(heard_decimal(said), Decimal(f'{whole}.{frac}'), (whole, mark, frac, unit, said))
            said = ts.normalize(f'%{whole}{mark}{frac}')
            self.assertEqual(heard_decimal(said.removeprefix('yüzde ')), Decimal(f'{whole}.{frac}'), said)

    def test_thousands_keep_their_size_and_say_when_they_may_be_decimals(self):
        for _ in range(500 * MORE):
            n = self.rng.randrange(1000, 10 ** self.rng.randrange(4, 10))
            dotted = f'{n:,}'.replace(',', '.')
            for unit, spoken in (('mg', 'miligram'), ('kg', 'kilogram'), ('TL', 'lira'), ('IU', 'ünite'), ('adet', 'adet')):
                said = ts.normalize(f'{dotted} {unit}')
                value, _, note = said.partition(', yazılışı ')
                self.assertEqual(heard_int(value.removesuffix(' ' + spoken).split())[1], n, said)
                ambiguous = n < 10 ** 6 and (unit == 'kg' or unit == 'mg' and n % 100)
                self.assertEqual(bool(note), bool(ambiguous), said)
                if note:
                    self.assertEqual(heard_decimal(note), Decimal(dotted), said)

    def test_prices_in_four_notations(self):
        for _ in range(400 * MORE):
            lira, kurus = self.rng.choice((self.rng.randrange(100), self.rng.randrange(10 ** 6))), self.rng.randrange(100)
            turkish = f'{lira:,}'.replace(',', '.') + f',{kurus:02d} TL'
            for text in (turkish, '₺' + turkish[:-3], f'{lira},{kurus:02d} TL', f'{lira}.{kurus:02d} TL', f'{lira:,}.{kurus:02d} TL'):
                said = ts.normalize(text)
                m = re.fullmatch(r'(?:(.+) lira)? ?(?:(.+) kuruş)?', said)
                self.assertIsNotNone(m, said)
                got = tuple(heard_int((part or 'sıfır').split())[1] for part in m.groups())
                self.assertEqual(got, (lira, kurus), (text, said))

    def test_ranges_keep_both_ends(self):
        for _ in range(500 * MORE):
            a, b = sorted(self.rng.randrange(1, 900) for _ in range(2))
            da, db_ = self.rng.choice(('', '.5', ',25')), self.rng.choice(('', ',5', '.75'))
            said = ts.normalize(f'{a}{da}-{b}{db_} mg')
            left, _, right = said.removesuffix(' miligram').partition(' ile ')
            self.assertEqual((heard_decimal(left), heard_decimal(right)),
                             (Decimal(f'{a}{da}'.replace(',', '.')), Decimal(f'{b}{db_}'.replace(',', '.'))), said)

    def test_every_way_to_print_a_phone_number_says_the_same(self):
        for _ in range(200 * MORE):
            a, b, c, d = (self.rng.choice((212, 216, 312, 532, 555, 850)), self.rng.randrange(1000), self.rng.randrange(100),
                          self.rng.randrange(100))
            b, c, d = f'{b:03d}', f'{c:02d}', f'{d:02d}'
            spoken = ts.normalize(f'0{a} {b} {c} {d}')
            for text in (f'0{a}-{b}-{c}-{d}', f'(0{a}) {b} {c} {d}', f'0({a}) {b} {c} {d}', f'0 ({a}) {b} {c} {d}', f'0{a}{b}{c}{d}',
                         f'0{a} {b} {c}{d}', f'0{a}-{b}-{c}{d}', f'0{a}.{b}.{c}.{d}'):
                self.assertEqual(ts.normalize(text), spoken, text)
            for text in (f'+90 {a} {b} {c} {d}', f'+90 ({a}) {b} {c} {d}', f'+90{a}{b}{c}{d}', f'+90-{a}-{b}-{c}-{d}'):
                self.assertEqual(ts.normalize(text), 'artı doksan, ' + spoken.removeprefix('sıfır '), text)

    def test_numbers_side_by_side_are_heard_apart(self):
        for _ in range(500 * MORE):
            a, b = self.number() % 10 ** 5, self.number() % 10 ** 5
            left, _, right = ts.normalize(f'{a} {b} mg').removesuffix(' miligram').partition(', ')
            self.assertEqual((heard_int(left.split())[1], heard_int(right.split())[1]), (a, b))

    def test_nothing_numeric_is_left_and_the_text_is_stable(self):
        pieces = ['1.250', '0.5', '12,50', '500', '2x1', '1/2', '%20', '12.2027', '2028/03', '23:50', '0532 123 45 67', '3-5', '-5', '15.03.2027',
                  '1.2.3', '007', '8690504012345', 'mg', 'TL', '₺', '°C', 'ml', 'kg', '/', '-', '+', 'x', '.', ',', ':', '(', ')', "'de", "'lik", 'SKT',
                  'No:', 'tablet', 'Parol', 'günde', 'B12', 'COVID-19', 'SGK', '\n', '½', '%', '€', '*', '=',
                  '&', '@', '‰', '≤', '±', '<', '~', '…', '3.', 'Cad.', 'Dr.', 'Kat', 'EXP', 'JUN', '5G', '1:1000', 'saat', 'derece', '°F', 'yüz',
                  'X', 'KDV', 'mg/ml', '.tr', 'eczane.com.tr', 'LOT', 'İLACI', 'SOS']
        for _ in range(1000 * MORE):
            text = ''.join(self.rng.choice(pieces) + self.rng.choice(('', ' ', ' ')) for _ in range(self.rng.randrange(1, 9)))
            said = ts.normalize(text)
            self.assertFalse(any(ch.isdigit() for ch in said), (text, said))
            self.assertEqual(ts.normalize(said), said, text)        # the server may normalise a piece twice

    def test_any_characters_and_long_texts(self):
        alphabet = '0123456789.,:/-+%x× \nabcçğıİIŞ\'’"@#₺$€°²½…–()[]*_'
        for _ in range(1000 * MORE):
            self.assertIsInstance(ts.normalize(''.join(self.rng.choice(alphabet) for _ in range(self.rng.randrange(60)))), str)
        for text in ('1.250 mg, ' * 300, '1' * 2000, '1.' * 1000, '1-' * 1000, '1/' * 1000, ' ' * 2000 + '1', '5 mg/' * 400, 'A' * 2000):
            t0 = time.process_time()
            ts.normalize(text)
            self.assertLess(time.process_time() - t0, 2.0, text[:20])


if __name__ == '__main__':
    unittest.main()
