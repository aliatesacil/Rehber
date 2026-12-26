"""Çalar saat (services/ocr/alarms.py, TELEFONSUZ_AJAN.md §4.17): sözden alarma, alarmdan söze.

NOW Pazartesi 7 Aralık 2026, 14:35. Her satır bir cümle ve beklenen alarmlar: "tek 08 07:30" = 8 Aralık'ta bir kez;
"her PSÇPCCP 07:00" = yazılan günlerde her hafta.
"""
import datetime
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))
import alarms  # noqa: E402
import reminders  # noqa: E402
import tr_dates  # noqa: E402

NOW = datetime.datetime(2026, 12, 7, 14, 35, tzinfo=datetime.timezone(datetime.timedelta(hours=3)))
ALL, WORK, END = 'PSÇPCCP', 'PSÇPC--', '-----CP'

SET = '''
sabah yediye alarm kur|tek 08 07:00
yarın sabah yedi buçuğa alarm kur|tek 08 07:30
yedi için alarm kur|tek 07 19:00
saat 7'ye alarm kurar mısın|tek 07 19:00
alarmı yediye kur|tek 07 19:00
07:30'a alarm kur|tek 08 07:30
19.45'e alarm kur|tek 07 19:45
sabah 6.45'e alarm kur|tek 08 06:45
beni yedide kaldır|tek 08 07:00
beni yarın sekizde uyandır|tek 08 08:00
uyandır beni altıda|tek 08 06:00
beni dörtte uyandır|tek 07 16:00
yarın akşam sekize alarm kur|tek 08 20:00
yarın yediye alarm kur|tek 08 07:00
her sabah yedide alarm kur|her PSÇPCCP 07:00
her gün yediye alarm kur|her PSÇPCCP 07:00
hafta içi her gün 6 buçukta uyandır|her PSÇPC-- 06:30
hafta sonu dokuzda uyandır|her -----CP 09:00
pazartesi sabah dokuza alarm kur|tek 14 09:00
salı günü sekize alarm kur|tek 08 08:00
her salı sabah sekize alarm kur|her -S----- 08:00
pazartesi ve çarşamba sekizde alarm kur|her P-Ç---- 08:00
pazartesileri on birde alarm kur|her P------ 11:00
cumartesi hariç her gün alarm kur yediye|her PSÇPC-P 07:00
yarım saate alarm kur|tek 07 15:05
yirmi dakikaya alarm kur|tek 07 14:55
on dakika sonraya alarm kur|tek 07 14:45
bir saat sonraya kur alarmı|tek 07 15:35
bir buçuk saat sonra uyandır beni|tek 07 16:05
fırın için yirmi dakikalık alarm kur|tek 07 14:55
saati yediye kur|tek 07 19:00
gece on ikiye alarm kur|tek 08 00:00
gece yarısına alarm kur|tek 08 00:00
gece bire alarm kur|tek 08 01:00
öğlen bire alarm kur|tek 08 13:00
öğleden sonra dörde alarm kur|tek 07 16:00
sekiz buçuğa bir alarm|tek 07 20:30
altıya çeyrek kala uyandır beni|tek 08 05:45
sekizi on geçe alarm kur|tek 07 20:10
sabaha karşı dörde alarm kur|tek 08 04:00
on yedi otuza alarm kur|tek 07 17:30
her gün sabah sekizde ve akşam sekizde alarm kur|her PSÇPCCP 08:00,her PSÇPCCP 20:00
ayın onunda sabah sekize alarm kur|tek 10 08:00
11 Aralık sabah dokuza alarm kur|tek 11 09:00
Rehber, yarın sabah altıya alarm kur lütfen.|tek 08 06:00
yarın yedide kalkmam lazım, alarm kur|tek 08 07:00
beni yarım saat sonra uyandırır mısın|tek 07 15:05
sabah alarm kur yedi buçuk|tek 08 07:30
her akşam dokuza ilaç alarmı kur|her PSÇPCCP 21:00
alarmı yarın sabah beşe ayarla|tek 08 05:00
sabahın beşine alarm kur|tek 08 05:00
çarşamba akşamı dokuza alarm kur|tek 09 21:00
bugün beşe alarm kur|tek 07 17:00
hafta içi yedide hafta sonu dokuzda alarm kur|her PSÇPC-- 07:00,her -----CP 09:00
pazartesiden cumaya yedide alarm kur|her PSÇPC-- 07:00
yarın öğlen uyandır|tek 08 12:00
yarın öğlene alarm kur|tek 08 12:00
her akşam alarm kur dokuza|her PSÇPCCP 21:00
cuma gecesi ikiye alarm kur|tek 12 02:00
sabah yedide akşam dokuzda alarm kur|tek 08 07:00,tek 07 21:00
'''.strip().splitlines()

NOT_ALARM = '''
alarm dinle
duman alarmı çalıyor
duman alarmını kapat
yangın alarmı nedir
araba alarmı çalıyor
yanlış alarm
çevre sesi dinlemeyi aç
saat kaç
on dakika sonra hatırlat
saat dokuzda ilacımı hatırlat
sesi kaldır
beni eve götür
kapıyı kapat
bunu kaldır
beş dakikalık zamanlayıcı kur
alarm nedir
hırsız alarmı çalışıyor mu
masadaki bardağı kaldır
hatırlatıcıları sil
ertele
sadece alarmları dinle
saat kaçta kalktın
'''.strip().splitlines()


def show(spec, now=NOW):
    minute, days, once = alarms.unpack(spec)
    clock = f'{minute // 60:02d}:{minute % 60:02d}'
    if once:
        return f'tek {alarms.next_ring(spec, now):%d} {clock}'
    return 'her ' + ''.join(ch if days >> i & 1 else '-' for i, ch in enumerate(ALL)) + ' ' + clock


def plan(text, table=(), now=NOW, **kw):
    return alarms.understand(text, now, list(table), **kw)


def spec(text):
    return plan(text).add[0]


class Setting(unittest.TestCase):
    def test_every_sentence_sets_exactly_what_was_said(self):
        wrong = []
        for row in SET:
            text, want = row.split('|')
            got = plan(text)
            shown = ','.join(show(s) for s in got.add) if got is not None and got.kind == 'set' else repr(got)
            if shown != want:
                wrong.append(f'{text!r}: {shown} (beklenen {want})')
        self.assertEqual(wrong, [], '\n' + '\n'.join(wrong))

    def test_other_requests_are_left_alone(self):
        self.assertEqual([t for t in NOT_ALARM if plan(t) is not None], [])

    def test_the_answer_says_the_day_and_the_time(self):
        for text, words in (('yarın sabah yedi buçuğa alarm kur', 'yarın sabah yedi buçukta'),
                            ('her sabah yedide alarm kur', 'her gün sabah yedide'),
                            ('hafta içi altı buçukta uyandır', 'hafta içi her gün sabah altı buçukta'),
                            ('pazartesi sabah dokuza alarm kur', 'haftaya pazartesi sabah dokuzda'),
                            ('pazartesi ve çarşamba sekizde alarm kur', 'her pazartesi ve çarşamba sabah sekizde'),
                            ('yirmi dakikaya alarm kur', 'bugün öğleden sonra iki elli beşte')):
            said = plan(text).say[0]
            self.assertIn(words, said)
            self.assertIn('çal', said)

    def test_seconds_never_make_a_countdown_alarm_early(self):
        got = plan('on dakika sonraya alarm kur', now=NOW.replace(second=40))
        self.assertEqual(show(got.add[0]), 'tek 07 14:46')

    def test_no_time_asks_and_takes_the_next_sentence(self):
        got = plan('ilaç için alarm kur')
        self.assertEqual((got.kind, got.add), ('ask', []))
        self.assertIn('kaça', got.say[0].lower())
        later = alarms.answer('sabah sekize', NOW, [], got.pending)
        self.assertEqual((show(later.add[0]), later.label), ('tek 08 08:00', 'ilaç için'))
        self.assertEqual(show(alarms.answer('yedi buçuk', NOW, [], got.pending).add[0]), 'tek 07 19:30')
        daily = plan('her gün alarm kur')
        self.assertEqual(show(alarms.answer('sekizde', NOW, [], daily.pending).add[0]), 'her PSÇPCCP 08:00')
        self.assertIsNone(alarms.answer('bu ne renk', NOW, [], got.pending))
        self.assertEqual(alarms.answer('vazgeçtim', NOW, [], got.pending).kind, 'none')

    def test_what_it_cannot_do_is_said_not_guessed(self):
        for text in ('iki saatte bir alarm kur', 'her saat başı alarm kur', 'gün aşırı sekizde alarm kur',
                     'ayın 28 inde sabah dokuza alarm kur', 'cumaya kadar her gün sekize alarm kur', 'haftaya salı dokuza alarm kur', 'saat 27 ye alarm kur'):
            got = plan(text)
            self.assertIn(got.kind, ('refuse', 'ask'), text)
            self.assertEqual(got.add, [], text)

    def test_label_is_the_wearers_own_words(self):
        for text, label in (('ilaç için sekize alarm kur', 'ilaç için'), ('annemi ara diye dokuza alarm kur', 'annemi ara diye'),
                            ('sabah yediye alarm kur', ''), ('her akşam dokuza ilaç alarmı kur', 'ilaç için'),
                            ('yarın yedide kalkmam lazım, alarm kur', ''), ('erkenden uyandır beni', ''), ('fırın için yirmi dakikalık alarm kur', 'fırın için')):
            self.assertEqual(plan(text).label, label, text)

    def test_full_and_double(self):
        table = [spec(f'her gün {h} de alarm kur') for h in (6, 7, 8, 9, 10, 11)]
        self.assertEqual(len(table), alarms.MAX_ALARMS)
        self.assertEqual(plan('yarın sabah beşe alarm kur', table).kind, 'refuse')
        again = plan('her gün yediye alarm kur', table[:2])
        self.assertEqual((again.kind, again.add), ('none', []))
        self.assertIn('zaten', again.say[0])


class Managing(unittest.TestCase):
    def setUp(self):
        self.once = spec('yarın sabah yedi buçuğa alarm kur')
        self.daily = spec('her sabah sekize alarm kur')

    def test_list(self):
        for text in ('alarmım var mı', 'alarmlarım neler', 'alarm kaçta çalacak', 'kurulu alarm var mı', 'alarm kurulu mu',
                     'hangi alarmlar kurulu', 'alarmları söyle'):
            got = plan(text, [self.once, self.daily])
            self.assertEqual(got.kind, 'list', text)
            self.assertIn('yarın sabah yedi buçukta', got.say[0])
            self.assertIn('her gün sabah sekizde', got.say[0])
        self.assertIn('yok', plan('alarmlarım neler').say[0])

    def test_close_and_delete(self):
        for text in ('alarmı iptal et', 'alarmı kapat', 'yarınki alarmı sil', 'alarmı kaldır', 'alarm istemiyorum',
                     'yedi buçuk alarmını iptal et', 'alarmdan vazgeçtim'):
            got = plan(text, [self.once])
            self.assertEqual((got.kind, got.remove), ('cancel', [self.once]), text)
            self.assertIn('arın sabah yedi buçuk', got.say[0])
        both = [self.once, self.daily]
        self.assertEqual(plan('sekiz alarmını sil', both).remove, [self.daily])
        self.assertEqual(plan('yedi buçuktaki alarmı iptal et', both).remove, [self.once])
        self.assertEqual(sorted(plan('bütün alarmları sil', both).remove), sorted(both))
        self.assertEqual(sorted(plan('alarmların hepsini kapat', both).remove), sorted(both))
        which = plan('alarmı sil', both)
        self.assertEqual((which.kind, which.remove), ('ask', []))
        self.assertEqual(alarms.answer('sekizdeki', NOW, both, which.pending).remove, [self.daily])
        self.assertEqual(alarms.answer('ikincisi', NOW, both, which.pending).remove, [self.daily])
        self.assertEqual(sorted(alarms.answer('hepsini', NOW, both, which.pending).remove), sorted(both))
        none = plan('dokuz alarmını sil', both)
        self.assertEqual((none.kind, none.remove), ('none', []))
        self.assertIn('yok', plan('alarmı iptal et').say[0])

    def test_a_no_never_sets_or_deletes(self):
        for text in ('alarm kurma', 'alarm kurmanı istemiyorum', 'sakın alarm kurma', 'yarın sekize alarm kurma', 'alarmı silme',
                     'alarmı sakın kapatma', 'alarmı iptal etme'):
            got = plan(text, [self.once])
            self.assertTrue(got is None or (got.kind == 'none' and not got.add and not got.remove), (text, got))

    def test_asking_when_it_will_wake(self):
        for text in ('beni kaçta uyandıracaksın', 'alarmım kaçta', 'yarın alarmım var mı'):
            self.assertEqual(plan(text, [self.once]).kind, 'list', text)

    def test_move(self):
        got = plan('alarmı sekize al', [self.once])
        self.assertEqual((got.kind, got.remove, show(got.add[0])), ('set', [self.once], 'tek 08 08:00'))
        got = plan('alarmı yarım saat ileri al', [self.once])
        self.assertEqual(show(got.add[0]), 'tek 08 08:00')
        got = plan('alarmı on dakika geri al', [self.daily])
        self.assertEqual(show(got.add[0]), 'her PSÇPCCP 07:50')
        self.assertEqual(plan('alarmı sekize al', [self.once, self.daily]).kind, 'ask')

    def test_while_it_rings(self):
        table = [self.daily]
        for text in ('alarmı kapat', 'kapat', 'dur', 'uyandım', 'tamam uyandım', 'sus', 'alarmı sustur', 'tamam'):
            got = plan(text, table, ringing=True)
            self.assertEqual((got.kind, got.remove), ('dismiss', []), text)     # yarın yine çalar
        for text, minutes in (('ertele', 5), ('on dakika ertele', 10), ('on dakika daha uyuyayım', 10), ('biraz daha', 5),
                              ('yarım saat sonra tekrar çal', 30), ('beş dakika daha', 5)):
            got = plan(text, table, ringing=True)
            self.assertEqual((got.kind, got.snooze), ('snooze', minutes), text)
        self.assertIsNone(plan('saat kaç', table, ringing=True))
        self.assertIsNone(plan('kapat', table))


class Table(unittest.TestCase):
    def test_next_ring(self):
        self.assertEqual(alarms.next_ring(spec('her salı sabah sekize alarm kur'), NOW).day, 8)
        monday9 = alarms.pack(9 * 60, 1)
        self.assertEqual(alarms.next_ring(monday9, NOW).day, 14)
        self.assertEqual(alarms.next_ring(monday9, NOW.replace(hour=8)).day, 7)

    def test_the_number_fits_the_wristbands_reader(self):
        for row in SET:
            for s in plan(row.split('|')[0]).add:
                self.assertTrue(0 < s <= alarms.MAX_SPEC, s)
                self.assertEqual(alarms.pack(*alarms.unpack(s)), s)
        for bad in (0, -1, 5, 1439, alarms.MAX_SPEC + 1, 1440 * 128 + 1440 * 7):
            self.assertFalse(alarms.valid(bad), bad)

    def test_words_of_a_closed_alarm(self):
        self.assertEqual(alarms.after_ring('ilaç için')[0], 'Bu alarmı ilaç için kurmuştun.')
        self.assertEqual(alarms.after_ring('annemi ara diye')[1], 'Bu alarmı annemi ara diye kurmuştunuz.')
        self.assertEqual(alarms.after_ring('')[0], '')


class SameMistakeElsewhere(unittest.TestCase):
    """24 Aralık 2026: "yedi buçuğa" 07.00, "gece on ikiye" öğlen 12, "pazartesi" yarın sayılıyordu."""

    def test_half_past_in_reminders_and_calendar(self):
        self.assertEqual(reminders.parse_when('yarın sabah yedi buçuğa hatırlat', NOW).at.strftime('%d %H:%M'), '08 07:30')
        self.assertEqual(tr_dates.find_time('yarin sabah yedi bucuga toplanti'.split()).minute, 30)
        self.assertEqual(tr_dates.find_time('cuma uc bucuga toplanti'.split()).minute, 30)

    def test_midnight(self):
        self.assertEqual(reminders.parse_when('gece on ikide hatırlat', NOW).at.strftime('%d %H:%M'), '08 00:00')

    def test_a_named_day_is_never_moved_to_tomorrow(self):
        when = reminders.parse_when('perşembe saat dokuzda ilacımı hatırlat', NOW)
        self.assertEqual(when.at.strftime('%d %H:%M'), '10 09:00')
        self.assertGreater(when.minutes, reminders.MAX_MINUTES)          # ajan "en çok 24 saat" der, yanlış güne kurmaz


if __name__ == '__main__':
    unittest.main()
