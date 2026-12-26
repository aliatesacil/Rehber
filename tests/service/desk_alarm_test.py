#!/usr/bin/env python3
"""Masadaki alarm (services/ocr/desk_alarm.py) ve onu köprüye bağlayan başlatıcı (scripts/hardware/rehber_masa.py)."""
import datetime
import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'scripts' / 'hardware')]

import alarms        # noqa: E402
import desk_alarm    # noqa: E402

TR = datetime.timezone(datetime.timedelta(hours=3))
NIGHT = datetime.datetime(2026, 12, 23, 23, 0, tzinfo=TR)      # Wednesday


class Clock:
    def __init__(self, now=NIGHT):
        self.now = now

    def __call__(self):
        return self.now

    def go(self, **kw):
        self.now += datetime.timedelta(**kw)


class DeskAlarmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='rehber-masa-alarm-')
        self.addCleanup(tmp.cleanup)
        self.path = pathlib.Path(tmp.name) / 'alt' / 'alarmlar.json'
        self.clock = Clock()
        self.rung, self.said = [], []
        self.alarm = self.make()

    def make(self):
        return desk_alarm.DeskAlarm(self.path, ring=self.rung.append, say=self.said.append, clock=self.clock)

    def run_for(self, seconds, step=1):
        for _ in range(0, seconds, step):
            self.clock.go(seconds=step)
            self.alarm.step()

    def test_a_sentence_sets_an_alarm_and_it_rings_with_its_words(self):
        self.assertIn('yarın sabah yedide çalacak', self.alarm.command('yarın sabah yedide ilaç için alarm kur'))
        self.assertEqual(len(self.alarm.table()), 1)
        self.clock.now = datetime.datetime(2026, 12, 24, 6, 59, 58, tzinfo=TR)
        self.alarm.step()
        self.assertEqual(self.rung, [])
        self.run_for(4)
        self.assertTrue(self.alarm.ringing)
        self.assertGreaterEqual(len(self.rung), 1)
        self.assertIn('ilaç için', self.said[0])
        self.assertEqual(self.alarm.command('kapat'), 'Alarm kapandı. Bu alarmı ilaç için kurmuştunuz.')
        self.assertFalse(self.alarm.ringing)
        self.assertEqual(self.alarm.table(), [])               # it was for one morning
        count = len(self.rung)
        self.run_for(600, 5)
        self.assertEqual(len(self.rung), count)

    def test_it_rings_a_minute_waits_five_and_gives_up_after_three(self):
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 0, tzinfo=TR)
        starts, before = [], 0
        for second in range(1500):
            self.alarm.step()
            if len(self.rung) > before and (not starts or second - last > 100):
                starts.append(second)
            if len(self.rung) > before:
                last = second
            before = len(self.rung)
            self.clock.go(seconds=1)
        self.assertEqual(len(starts), 3)
        self.assertEqual([round((b - a) / 60) for a, b in zip(starts, starts[1:])], [6, 6])
        self.assertFalse(self.alarm.ringing)
        self.assertEqual(self.said[-1], 'Kaçan alarm var: sabah yedide çalacaktı.')

    def test_snooze(self):
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 0, tzinfo=TR)
        self.run_for(5)
        self.assertEqual(self.alarm.command('on dakika ertele'), 'On dakika ertelendi.')
        count = len(self.rung)
        self.run_for(590)
        self.assertEqual(len(self.rung), count)
        self.run_for(15)
        self.assertGreater(len(self.rung), count)

    def test_a_repeating_alarm_stays_and_a_restart_forgets_nothing(self):
        self.alarm.command('hafta içi her gün altı buçukta alarm kur')
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)
        self.alarm = self.make()
        self.clock.now = datetime.datetime(2026, 12, 24, 6, 30, 0, tzinfo=TR)
        self.run_for(3)
        self.assertTrue(self.alarm.ringing)
        self.assertTrue(self.alarm.stop())
        self.assertFalse(self.alarm.stop())
        self.assertEqual(len(self.alarm.table()), 1)
        self.clock.now = datetime.datetime(2026, 12, 25, 6, 30, 1, tzinfo=TR)
        self.alarm.step()
        self.assertTrue(self.alarm.ringing)

    def test_a_computer_that_slept_through_says_so_and_does_not_ring_late(self):
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 9, tzinfo=TR)
        self.alarm.step()
        self.assertTrue(self.alarm.ringing)                    # nine minutes late still helps
        self.alarm.stop()
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 25, 9, 30, tzinfo=TR)
        count = len(self.rung)
        self.alarm.step()
        self.assertFalse(self.alarm.ringing)
        self.assertEqual((len(self.rung), self.said[-1]), (count, 'Kaçan alarm var: sabah yedide çalacaktı.'))
        self.assertEqual(self.alarm.table(), [])

    def test_a_question_is_finished_by_the_next_sentence(self):
        self.assertIn('Kaça kurayım', self.alarm.command('alarm kur'))
        self.assertIsNotNone(self.alarm.command('sabah yedi buçuğa'))
        self.assertEqual(alarms.unpack(self.alarm.table()[0])[0], 450)
        self.alarm.command('alarm kur')
        self.clock.go(seconds=60)
        self.assertIsNone(self.alarm.command('sabah yedi buçuğa'))    # too late: not an alarm sentence by itself

    def test_other_sentences_are_not_alarms(self):
        for text in ('önümde ne var', 'dur', 'evet', 'saat kaç', '', 'maillerimi oku'):
            self.assertIsNone(self.alarm.command(text), text)

    def test_a_broken_file_is_no_alarm_and_a_failing_speaker_stops_nothing(self):
        self.path.parent.mkdir(parents=True)
        for bad in ('{', '[]', '{"alarms": [{"spec": "x"}, {"spec": 7}, 3]}'):
            self.path.write_text(bad)
            self.assertEqual(self.make().table(), [])

        def broken(_):
            raise OSError('ses aygıtı yok')
        self.path.write_text(json.dumps({'alarms': []}))
        alarm = desk_alarm.DeskAlarm(self.path, ring=broken, say=broken, clock=self.clock)
        alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 1, tzinfo=TR)
        alarm.step()
        self.assertTrue(alarm.ringing)

    def test_the_tone_is_a_wav_with_sound_in_it(self):
        for level in (0, 1, 5):
            wav = desk_alarm.tone(level)
            self.assertEqual(wav[:4], b'RIFF')
            self.assertGreater(len(set(wav[44:2000])), 20)


class FakeReader:
    profile = 'yetiskin'

    def __call__(self, jpeg, question=None):
        raise AssertionError('alarm fotoğraf çekmez')


class FakePort:
    in_waiting = 0

    def read(self, n):
        return b''

    def write(self, data):
        return len(data)


class DeskLauncherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import rehber_masa
        except ImportError as e:
            raise unittest.SkipTest(f'köprünün Python\'u gerekli: {e}') from e
        cls.masa = rehber_masa

    def setUp(self):
        self.clock = Clock()
        self.rung = []
        self.alarm = desk_alarm.DeskAlarm(None, ring=self.rung.append, say=lambda t: None, clock=self.clock)
        self.bridge = self.masa.DeskBridge(FakePort(), FakeReader(), log=lambda *a: None)
        self.bridge.alarm = self.alarm

    def ring(self):
        self.bridge.ask('yarın sabah yedide ilaç için alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 1, tzinfo=TR)
        self.alarm.step()
        self.assertTrue(self.alarm.ringing)

    def test_an_alarm_sentence_takes_no_photo(self):
        out = self.bridge.ask('yarın sabah yedide alarm kur')
        self.assertEqual((out['ok'], out['kind']), (True, 'alarm'))
        self.assertIn('Bilgisayar açık kalmalı', out['answer'])
        self.assertEqual(len(self.alarm.table()), 1)

    def test_the_stop_button_closes_the_alarm(self):
        self.ring()
        self.bridge.cancel_read()          # Durdur, Escape, spoken "dur", the board's long press
        self.assertFalse(self.alarm.ringing)

    def test_typed_stop_and_snooze(self):
        self.ring()
        self.assertEqual(self.bridge.ask('beş dakika ertele')['answer'], 'Beş dakika ertelendi.')
        self.assertIn('Alarm kapandı', self.bridge.ask('kapat')['answer'])

    def test_a_waiting_yes_is_not_taken_by_the_alarm(self):
        self.bridge.ask('bundan sonra kısa cevap ver')
        self.assertIsNotNone(self.bridge.pending)
        self.assertEqual(self.bridge.ask('evet')['kind'], 'confirm')

    def test_the_options_of_the_bridge_still_work(self):
        own, rest = self.masa.split_args(['--auto', '--alarm-file', '/x', '--vlm', 'm'])
        self.assertEqual((own.alarm_file, rest), ('/x', ['--auto', '--vlm', 'm']))


if __name__ == '__main__':
    unittest.main()
