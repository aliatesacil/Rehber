"""Optional on-disk state for the server (REHBER_STATE_DB): reminder words, the SOS limits, the
user's standing instructions, what the user asked to be remembered (memory.MemoryStore, §4.13) and the home the user
saved for the walking route (walk_route.Homes, YOL_TARIFI.md).

Without it a server restart forgets what the wristband's reminders were for (the wristband keeps
the timers, so at the due time it only hears "Hatırlatma zamanı."), resets the hourly SOS limit and
forgets the standing instructions (TELEFONSUZ_AJAN.md §4.11). With REHBER_STATE_DB set,
`ReminderStore`, `SosGate` and `agent.InstructionStore` write through to one SQLite file and reload
it at start.

What is stored, and only this: per wristband key (a hash, never the token) the reminder due times,
minutes, the user's own reminder words, the times SOS alerts were delivered (and, for the wristband's repeats, the
random number of each and which channel did not answer: never who it is), and at most 5 standing
instructions (the user's own words, each at most 160 characters, kept only after they said "evet") and
at most 200 memory items (§4.13: the user's own "bunu hatırla: …" words, each at most 200 characters; never
card, IBAN, ID numbers or passwords). Read text, audio, images, locations, contacts and the conversation are
never written, with one exception: the one point the user saved with "burayı ev olarak kaydet" (latitude and longitude,
no name, no address, no time). It stays until "ev adresimi sil", "unut" or "hafızanı tamamen sil" deletes it. What an alarm was set for (§4.17, the user's own words, at most 60 characters) is kept until that
alarm is deleted. Reminder and SOS rows older than 24 hours are dropped on every write; instructions and memory
items stay until the user deletes them ("talimatları sil", "X'i unut", "hafızanı tamamen sil"). Times are
wall-clock (epoch seconds) on disk and monotonic in RAM; conversion happens here. The file is created 0600
(only its owner reads it; SQLite gives its -wal / -shm files the same mode).

The desk bridge keeps its memory items in a file of its own through the same class (memory.open_store).
"""
import json
import os
import sqlite3
import threading
import time

KEEP_S = 24 * 3600

_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS reminders (key TEXT NOT NULL, due REAL NOT NULL, minutes INTEGER NOT NULL, '
    'label TEXT NOT NULL, timer INTEGER NOT NULL, at TEXT)',
    'CREATE TABLE IF NOT EXISTS sos_sends (key TEXT NOT NULL, t REAL NOT NULL)',
    'CREATE TABLE IF NOT EXISTS sos_last (key TEXT NOT NULL, kind TEXT NOT NULL, t REAL NOT NULL, '
    'delivered INTEGER NOT NULL, PRIMARY KEY (key, kind))',
    'CREATE TABLE IF NOT EXISTS sos_events (key TEXT NOT NULL, event TEXT NOT NULL, kind TEXT NOT NULL, t REAL NOT NULL, '
    'seen REAL NOT NULL, delivered INTEGER NOT NULL, place INTEGER NOT NULL, open TEXT NOT NULL, PRIMARY KEY (key, event))',
    'CREATE TABLE IF NOT EXISTS instructions (key TEXT NOT NULL, pos INTEGER NOT NULL, text TEXT NOT NULL, '
    'PRIMARY KEY (key, pos))',
    'CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY, key TEXT NOT NULL, text TEXT NOT NULL, '
    'at REAL NOT NULL)',
    'CREATE TABLE IF NOT EXISTS alarm_labels (key TEXT NOT NULL, spec INTEGER NOT NULL, label TEXT NOT NULL, '
    'PRIMARY KEY (key, spec))',
    'CREATE TABLE IF NOT EXISTS homes (key TEXT PRIMARY KEY, lat REAL NOT NULL, lon REAL NOT NULL)',
)


def _private_file(path):
    """Create the database file 0600 (or tighten an existing one); a path SQLite opens itself (':memory:') is left."""
    if str(path) == ':memory:' or str(path).startswith('file:'):
        return
    try:
        os.close(os.open(str(path), os.O_CREAT | os.O_RDWR, 0o600))
        os.chmod(str(path), 0o600)
    except OSError:
        pass   # a read-only or foreign-owned mount: SQLite reports what it cannot open


class StateStore:
    def __init__(self, path, wall_clock=time.time, mono_clock=time.monotonic):
        self._wall = wall_clock
        self._mono = mono_clock
        self._lock = threading.Lock()
        _private_file(path)
        self._db = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self._db.execute('PRAGMA journal_mode=WAL')
        for statement in _SCHEMA:
            self._db.execute(statement)

    def close(self):
        with self._lock:
            self._db.close()

    # Monotonic (RAM) <-> wall (disk).
    def to_wall(self, mono):
        return self._wall() + (mono - self._mono())

    def to_mono(self, wall):
        return self._mono() + (wall - self._wall())

    def _prune(self):
        cutoff = self._wall() - KEEP_S
        self._db.execute('DELETE FROM reminders WHERE due < ?', (cutoff,))
        self._db.execute('DELETE FROM sos_sends WHERE t < ?', (cutoff,))
        self._db.execute('DELETE FROM sos_last WHERE t < ?', (cutoff,))
        self._db.execute('DELETE FROM sos_events WHERE seen < ?', (cutoff,))

    # --- reminders -------------------------------------------------------------------------
    def save_reminders(self, key, items):
        """Replace `key`'s reminders: items are (due_mono, minutes, label, timer, at_iso_or_None)."""
        rows = [(key, self.to_wall(due), int(minutes), label or '', 1 if timer else 0, at)
                for due, minutes, label, timer, at in items]
        with self._lock, self._db:   # a write that fails is rolled back; left open, it would refuse every later one
            self._db.execute('BEGIN')
            self._db.execute('DELETE FROM reminders WHERE key = ?', (key,))
            self._db.executemany('INSERT INTO reminders VALUES (?, ?, ?, ?, ?, ?)', rows)
            self._prune()
            self._db.execute('COMMIT')

    def load_reminders(self):
        """{key: [(due_mono, minutes, label, timer, at_iso_or_None)]}, earliest first."""
        with self._lock:
            rows = self._db.execute(
                'SELECT key, due, minutes, label, timer, at FROM reminders WHERE due >= ? ORDER BY due',
                (self._wall() - KEEP_S,)).fetchall()
        out = {}
        for key, due, minutes, label, timer, at in rows:
            out.setdefault(key, []).append((self.to_mono(due), minutes, label, bool(timer), at))
        return out

    # --- alarm labels (§4.17) -----------------------------------------------------------------
    def save_alarm_labels(self, key, labels):
        """Replace `key`'s {alarm number: words}; the alarms themselves are kept by the wristband."""
        with self._lock, self._db:
            self._db.execute('BEGIN')
            self._db.execute('DELETE FROM alarm_labels WHERE key = ?', (key,))
            self._db.executemany('INSERT INTO alarm_labels VALUES (?, ?, ?)', [(key, int(s), str(t)) for s, t in labels.items()])
            self._db.execute('COMMIT')

    def load_alarm_labels(self):
        with self._lock:
            rows = self._db.execute('SELECT key, spec, label FROM alarm_labels').fetchall()
        out = {}
        for key, spec, label in rows:
            out.setdefault(key, {})[spec] = label
        return out

    # --- the saved home (YOL_TARIFI.md §3.1) ---------------------------------------------------
    def save_home(self, key, lat, lon):
        with self._lock, self._db:
            self._db.execute('BEGIN')
            self._db.execute('INSERT OR REPLACE INTO homes VALUES (?, ?, ?)', (key, float(lat), float(lon)))
            self._db.execute('COMMIT')

    def delete_home(self, key):
        """True when there was one."""
        with self._lock, self._db:
            self._db.execute('BEGIN')
            gone = self._db.execute('DELETE FROM homes WHERE key = ?', (key,)).rowcount > 0
            self._db.execute('COMMIT')
        return gone

    def load_homes(self):
        """{key: (lat, lon)}"""
        with self._lock:
            return {key: (lat, lon) for key, lat, lon in self._db.execute('SELECT key, lat, lon FROM homes').fetchall()}

    # --- SOS gate ---------------------------------------------------------------------------
    def record_sos(self, key, kind, mono, delivered):
        wall = self.to_wall(mono)
        with self._lock, self._db:
            self._db.execute('BEGIN')
            self._db.execute('INSERT INTO sos_sends VALUES (?, ?)', (key, wall))
            self._db.execute('INSERT OR REPLACE INTO sos_last VALUES (?, ?, ?, ?)', (key, kind, wall, int(delivered)))
            self._prune()
            self._db.execute('COMMIT')

    def load_sos(self):
        """({key: [mono]}, {(key, kind): (mono, delivered)}). Nothing from the future: after a restart with the wall clock
        behind (no battery, no network yet) such a row would answer a new alert with "sent a moment ago"."""
        span = self._wall() - KEEP_S, self._wall() + 1
        with self._lock:
            sends = self._db.execute('SELECT key, t FROM sos_sends WHERE t BETWEEN ? AND ? ORDER BY t', span).fetchall()
            last = self._db.execute('SELECT key, kind, t, delivered FROM sos_last WHERE t BETWEEN ? AND ?', span).fetchall()
        out_sends = {}
        for key, t in sends:
            out_sends.setdefault(key, []).append(self.to_mono(t))
        return out_sends, {(key, kind): (self.to_mono(t), delivered) for key, kind, t, delivered in last}

    def save_sos_events(self, key, items):
        """Replace `key`'s numbered alerts: items are (event, kind, mono, seen_mono, delivered, place, {channel: mono})."""
        rows = [(key, event, kind, self.to_wall(t), self.to_wall(seen), int(delivered), int(place),
                 json.dumps({name: self.to_wall(at) for name, at in unsure.items()}))
                for event, kind, t, seen, delivered, place, unsure in items]
        with self._lock, self._db:
            self._db.execute('BEGIN')
            self._db.execute('DELETE FROM sos_events WHERE key = ?', (key,))
            self._db.executemany('INSERT INTO sos_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)', rows)
            self._prune()
            self._db.execute('COMMIT')

    def load_sos_events(self):
        """{key: [item, ...]} as given to save_sos_events."""
        with self._lock:
            rows = self._db.execute('SELECT key, event, kind, t, seen, delivered, place, open FROM sos_events '
                                    'WHERE seen BETWEEN ? AND ? ORDER BY seen', (self._wall() - KEEP_S, self._wall() + 1)).fetchall()
        out = {}
        for key, event, kind, t, seen, delivered, place, unsure in rows:
            out.setdefault(key, []).append((event, kind, self.to_mono(t), self.to_mono(seen), delivered, place,
                                            {name: self.to_mono(at) for name, at in json.loads(unsure).items()}))
        return out

    # --- standing instructions (§4.11) ----------------------------------------------------------
    def save_instructions(self, key, texts):
        """Replace `key`'s standing instructions (an empty list deletes them). Never pruned by age."""
        rows = [(key, pos, str(text)) for pos, text in enumerate(texts)]
        with self._lock, self._db:
            self._db.execute('BEGIN')
            self._db.execute('DELETE FROM instructions WHERE key = ?', (key,))
            self._db.executemany('INSERT INTO instructions VALUES (?, ?, ?)', rows)
            self._db.execute('COMMIT')

    def load_instructions(self):
        """{key: [text, ...]} in the order they were saved."""
        with self._lock:
            rows = self._db.execute('SELECT key, text FROM instructions ORDER BY key, pos').fetchall()
        out = {}
        for key, text in rows:
            out.setdefault(key, []).append(text)
        return out

    # --- memory items (§4.13, memory.MemoryStore) ----------------------------------------------------
    def add_memory(self, key, text, at):
        """Keep one item; returns its id. Never pruned by age."""
        with self._lock:
            return self._db.execute('INSERT INTO memories (key, text, at) VALUES (?, ?, ?)',
                                    (key, str(text), float(at))).lastrowid

    def delete_memories(self, key, ids):
        with self._lock, self._db:
            self._db.execute('BEGIN')
            self._db.executemany('DELETE FROM memories WHERE key = ? AND id = ?', [(key, int(i)) for i in ids])
            self._db.execute('COMMIT')

    def clear_memories(self, key):
        with self._lock:
            return self._db.execute('DELETE FROM memories WHERE key = ?', (key,)).rowcount

    def load_memories(self):
        """{key: [(id, text, at)]}, oldest first."""
        with self._lock:
            rows = self._db.execute('SELECT id, key, text, at FROM memories ORDER BY key, id').fetchall()
        out = {}
        for row_id, key, text, at in rows:
            out.setdefault(key, []).append((row_id, text, at))
        return out
