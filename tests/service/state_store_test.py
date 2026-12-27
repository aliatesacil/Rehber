"""REHBER_STATE_DB: reminder words and SOS limits survive a server restart; nothing else is written."""
import datetime
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import reminders  # noqa: E402
import sos  # noqa: E402
from state_store import KEEP_S, StateStore  # noqa: E402


class Clock:
    def __init__(self, t):
        self.t = float(t)

    def __call__(self):
        return self.t


class Restart(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'state.db'
        self.wall = Clock(1_800_000_000)

    def tearDown(self):
        self.tmp.cleanup()

    def boot(self, mono_start):
        """A fresh process: its monotonic clock starts somewhere else, the wall clock goes on."""
        mono = Clock(mono_start)
        state = StateStore(self.path, wall_clock=self.wall, mono_clock=mono)
        self.addCleanup(state.close)
        return mono, state

    def test_reminders_keep_their_words_and_wall_time(self):
        mono, state = self.boot(100.0)
        store = reminders.ReminderStore(clock=mono, state=state)
        at = datetime.datetime(2026, 12, 11, 20, 0)
        store.add('k1', 30, label='ilacımı iç')
        store.add('k1', 90, label='', timer=True)
        store.add('k2', 10, label='fırını kapat', at=at)
        self.wall.t += 600          # 10 minutes later the server restarts
        mono2, state2 = self.boot(5.0)
        store2 = reminders.ReminderStore(clock=mono2, state=state2)
        k1 = store2.pending('k1')
        self.assertEqual([(r.label, r.minutes, r.timer) for r in k1], [('ilacımı iç', 30, False), ('', 90, True)])
        self.assertEqual(store2.remaining_minutes(k1[0]), 20)
        self.assertEqual(store2.pending('k2')[0].at, at)
        # Due now: fires once, and is gone after the next restart too.
        self.wall.t += 1200
        mono2.t += 1200
        self.assertEqual(store2.take_due('k1').label, 'ilacımı iç')
        _, state3 = self.boot(0.0)
        self.assertEqual([r.label for r in reminders.ReminderStore(clock=Clock(0.0), state=state3).pending('k1')], [''])

    def test_a_write_that_failed_does_not_block_the_next_one(self):
        """A full disk for a moment: afterwards reminders and alerts are kept again, and the old rows are still there."""
        mono, state = self.boot(0.0)
        store = reminders.ReminderStore(clock=mono, state=state)
        store.add('a', 5, label='x')
        state._db.execute('PRAGMA query_only = 1')
        for write in (lambda: state.save_reminders('a', []), lambda: state.record_sos('a', 'sos', 0.0, 1),
                      lambda: state.save_sos_events('a', []), lambda: state.save_alarm_labels('a', {}),
                      lambda: state.save_instructions('a', [])):
            with self.assertRaises(sqlite3.Error):
                write()
            self.assertFalse(state._db.in_transaction)
        state._db.execute('PRAGMA query_only = 0')
        store.add('b', 5, label='y')
        _, state2 = self.boot(0.0)
        self.assertEqual(set(state2.load_reminders()), {'a', 'b'})

    def test_clear_reconcile_and_24h_pruning(self):
        mono, state = self.boot(0.0)
        store = reminders.ReminderStore(clock=mono, state=state)
        store.add('a', 5, label='x')
        store.add('b', 5, label='y')
        store.clear('a')
        store.reconcile('b', 0)  # the wristband rebooted and holds no reminders
        self.assertEqual(state.load_reminders(), {})
        store.add('c', 5, label='z')
        self.wall.t += KEEP_S + 3600
        _, state2 = self.boot(0.0)
        state2.record_sos('other', 'sos', 0.0, 1)  # any write prunes
        self.assertEqual(state2.load_reminders(), {})

    def test_sos_limit_and_dedupe_survive(self):
        mono, state = self.boot(1000.0)
        gate = sos.SosGate(clock=mono, state=state)
        for _ in range(sos.MAX_SENDS_PER_HOUR):
            gate.record('k', 'sos', 1)
            mono.t += sos.DEDUPE_WINDOW_S + 1
            self.wall.t += sos.DEDUPE_WINDOW_S + 1
        mono2, state2 = self.boot(3.0)
        gate2 = sos.SosGate(clock=mono2, state=state2)
        self.assertEqual(gate2.check('k', 'sos'), ('rate_limited', None))
        self.assertEqual(gate2.check('other', 'sos'), ('allow', None))
        gate2.record('k', 'fall', 2)
        _, state3 = self.boot(0.0)
        self.assertEqual(sos.SosGate(clock=Clock(0.0), state=state3).check('k', 'fall'), ('duplicate', 2))
        gate2.record('k', 'sos', 0)  # nothing delivered: never recorded, never blocks a retry
        self.assertEqual(len(state3.load_sos()[0]['k']), sos.MAX_SENDS_PER_HOUR + 1)

    def test_only_reminders_sos_times_and_instructions_are_on_disk(self):
        mono, state = self.boot(0.0)
        reminders.ReminderStore(clock=mono, state=state).add('k', 5, label='ilaç')
        sos.SosGate(clock=mono, state=state).record('k', 'sos', 1)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        # instructions: the user's standing instructions (TELEFONSUZ_AJAN.md §4.11, live_agent_test.py);
        # memories: what the user asked to be remembered (§4.13, memory_test.py)
        # alarm_labels: what an alarm was set for (§4.17, alarm_agent_test.py)
        # sos_events: the wristband's repeats of one alert (PROTOKOL.md): random number, kind, times, counts; no person, no place
        # homes: the home the wearer asked to be saved (YOL_TARIFI.md §3.1, walk_route_test.py); destinations are never written
        self.assertEqual(tables, {'reminders', 'sos_sends', 'sos_last', 'sos_events', 'instructions', 'memories', 'alarm_labels', 'homes'})
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)   # only its owner reads it

    def test_create_app_uses_the_file_when_set(self):
        import app as app_module
        env = {'REHBER_TOKEN': 'c3' * 32, 'REHBER_STATE_DB': str(self.path)}
        with patch.dict(os.environ, env):
            application = app_module.create_app()
        self.addCleanup(application.agent.reminders._state.close)
        self.assertIsNotNone(application.agent.reminders._state)
        self.assertIsNotNone(application.sos.gate._state)
        with patch.dict(os.environ, {'REHBER_TOKEN': 'c3' * 32, 'REHBER_STATE_DB': ''}):
            self.assertIsNone(app_module.create_app().agent.reminders._state)


if __name__ == '__main__':
    unittest.main()
