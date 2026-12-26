"""Masadaki alarm: rehber_masa.py açıkken bilgisayar çalar (TELEFONSUZ_AJAN.md §4.17).

Cümleyi alarms.py anlar; çalma düzeni bileklikle aynıdır (AlarmClock.h, PocRuntime.h): bir dakika çalar, beş dakika
susar, üç tur sonra "kaçan alarm" der. "Kapat", "dur" ya da Durdur düğmesi kapatır, "ertele" beş dakika susturur.
Bilgisayar uykudaysa çalamaz: on dakikadan geç kalan alarm çalmaz, yalnız söylenir. Bilgisayarın uyku ve ses ayarına
dokunulmaz. Alarmlar yalnız bu bilgisayarda, 0600 bir dosyada durur.
"""
import datetime
import io
import json
import math
import os
import pathlib
import shutil
import struct
import subprocess
import tempfile
import threading
import wave

import alarms

RING_S, PAUSE_S, ROUNDS, LATE_S = 60, 300, 3, 600       # = PocRuntime.h / AlarmClock.h
TONE_EVERY_S, WORDS_EVERY_S = 2.5, 20
ANSWER_S = 30                                           # "Kaça kurayım?" sorusunun cevabı bu kadar beklenir
DEFAULT_FILE = pathlib.Path.home() / '.local/share/rehber-kopru/alarmlar.json'
STAY_ON = 'Bilgisayar açık kalmalı; uykudayken çalmaz.'
_RATE = 22050


def tone(level):
    """İki kısa nota; her seferinde biraz daha yüksek (level 0..5). Ani, en yüksek sesle başlamaz."""
    volume = 0.25 + 0.12 * min(5, max(0, level))
    out = bytearray()
    for freq, seconds in ((880, 0.18), (0, 0.07), (1175, 0.30)):
        n = int(_RATE * seconds)
        for i in range(n):
            edge = min(1.0, i / 200, (n - i) / 200)     # no clicks
            out += struct.pack('<h', int(32767 * volume * edge * math.sin(2 * math.pi * freq * i / _RATE)))
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_RATE)
        w.writeframes(bytes(out))
    return buf.getvalue()


def player():
    """Sistemin ses çalıcısı: wav baytı -> çalar ve biter; yoksa None."""
    exe = next((shutil.which(p) for p in ('pw-play', 'paplay', 'aplay') if shutil.which(p)), None)
    if exe is None:
        return None

    def play(wav):
        with tempfile.NamedTemporaryFile(prefix='rehber-alarm-', suffix='.wav') as f:
            f.write(wav)
            f.flush()
            subprocess.run([exe, f.name], timeout=20, check=True, capture_output=True)
    return play


class DeskAlarm:
    """`ring(level)`: bir uyarı sesi; `say(text)`: sözü seslendirir; `clock()`: saat dilimli şimdi."""

    def __init__(self, path=DEFAULT_FILE, ring=None, say=None, clock=None, log=lambda *a: None):
        self.path = pathlib.Path(path).expanduser() if path else None
        self.ring, self.say, self.log = ring or (lambda level: None), say or (lambda text: None), log
        self.clock = clock or (lambda: datetime.datetime.now().astimezone())
        self.lock = threading.RLock()
        self.items = []            # {'spec', 'label', 'due': datetime}
        self.now_ringing = None    # {'spec', 'label', 'round', 'until', 'again', 'tone_at', 'words_at', 'tones'}
        self.pending, self.pending_until = None, None
        self._load()

    # --- the file ---------------------------------------------------------------------------------------------------
    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding='utf-8')) if self.path else {}
            rows = data['alarms'] if isinstance(data, dict) else []
        except (OSError, ValueError, KeyError):
            return
        for row in rows if isinstance(rows, list) else []:
            try:
                due = datetime.datetime.fromisoformat(row['due'])
                if alarms.valid(row['spec']) and due.tzinfo and len(self.items) < alarms.MAX_ALARMS:
                    self.items.append({'spec': row['spec'], 'label': str(row.get('label') or '')[:80], 'due': due})
            except (TypeError, KeyError, ValueError):
                continue

    def _save(self):
        if self.path is None:
            return
        rows = [{**i, 'due': i['due'].isoformat()} for i in self.items]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix='.alarm-')      # mkstemp: 0600
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'alarms': rows}, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError as e:
            self.log(f'alarm dosyası yazılamadı: {type(e).__name__}')

    # --- what the user says -----------------------------------------------------------------------------------------
    @property
    def ringing(self):
        return self.now_ringing is not None

    def table(self):
        with self.lock:
            return [i['spec'] for i in self.items]

    def command(self, text):
        """Alarmla ilgili bir cümleyse yapar ve cevabı döndürür, değilse None."""
        with self.lock:
            now, plan = self.clock(), None
            pending, self.pending = self.pending, None
            if pending is not None and now <= self.pending_until:
                plan = alarms.answer(text, now, self.table(), pending)
            plan = plan or alarms.understand(text, now, self.table(), ringing=self.ringing)
            return self._do(plan, now) if plan is not None else None

    def _do(self, plan, now):
        said = plan.say[1]
        if plan.kind == 'dismiss':
            words = alarms.after_ring(self.now_ringing['label'])[1]
            self.stop()
            return ' '.join(p for p in (said, words) if p)
        if plan.kind == 'snooze':
            self._quiet(plan.snooze * 60, now)
            return said
        if plan.pending:
            self.pending, self.pending_until = plan.pending, now + datetime.timedelta(seconds=ANSWER_S)
        if plan.remove or plan.add:
            label = plan.label or next((i['label'] for i in self.items if i['spec'] in plan.remove), '')
            gone = set(plan.remove) | set(plan.add)
            self.items = [i for i in self.items if i['spec'] not in gone]
            self.items += [{'spec': s, 'label': label, 'due': alarms.next_ring(s, now)} for s in plan.add]
            if self.ringing and self.now_ringing['spec'] in plan.remove:
                self.now_ringing = None
            self._save()
        return f'{said} {STAY_ON}' if plan.add else said

    def stop(self):
        """Çalan (ya da ertelenen) alarmı kapat; döner: kapanan bir alarm var mıydı."""
        with self.lock:
            was, self.now_ringing = self.now_ringing, None
            return was is not None

    # --- the clock --------------------------------------------------------------------------------------------------
    def step(self):
        """Yarım saniyede bir çağrılır: vakti gelen alarmı başlatır, çalanı sürdürür."""
        sounds = []
        with self.lock:
            now = self.clock()
            missed = self._due(now)
            if self.ringing:
                sounds = self._ring_step(now, missed)
        if missed:
            hours = ' ve '.join(dict.fromkeys(_clock_words(s) for s in missed))
            sounds.append((self.say, f'Kaçan alarm var: {hours} çalacaktı.'))
        for call, value in sounds:     # outside the lock: a sound takes a moment, "kapat" must not wait for it
            if call is not self.ring or self.ringing:
                try:
                    call(value)
                except Exception as e:   # noqa: BLE001  (no sound device: the alarm goes on and tries again)
                    self.log(f'alarm sesi çalınamadı: {type(e).__name__}')

    def _due(self, now):
        missed, changed = [], False
        for item in list(self.items):
            if item['due'] > now:
                continue
            changed = True
            if (now - item['due']).total_seconds() > LATE_S:
                missed.append(item['spec'])
            else:
                if self.ringing and self.now_ringing['spec'] != item['spec']:
                    item = {**item, 'label': item['label'] or self.now_ringing['label']}
                self.now_ringing = {'spec': item['spec'], 'label': item['label'], 'round': 1, 'again': now, 'until': None,
                                    'tone_at': now, 'words_at': now, 'tones': 0}
            if alarms.unpack(item['spec'])[2]:
                self.items = [i for i in self.items if i['spec'] != item['spec']]
            else:
                for i in self.items:
                    if i['spec'] == item['spec']:
                        i['due'] = alarms.next_ring(item['spec'], now)
        if changed:
            self._save()
        return missed

    def _quiet(self, seconds, now):
        self.now_ringing.update(again=now + datetime.timedelta(seconds=seconds), until=None)

    def _ring_step(self, now, missed):
        r = self.now_ringing
        if r['until'] is None:
            if now < r['again']:
                return []
            r.update(until=now + datetime.timedelta(seconds=RING_S), tone_at=now, words_at=now, tones=0)
        if now >= r['until']:
            if r['round'] >= ROUNDS:
                self.now_ringing = None
                missed.append(r['spec'])
                return []
            r['round'] += 1
            self._quiet(PAUSE_S, now)
            return []
        sounds = []
        if now >= r['tone_at']:
            r['tone_at'] = now + datetime.timedelta(seconds=TONE_EVERY_S)
            r['tones'] += 1
            sounds.append((self.ring, (r['tones'] - 1) // 4))
        if now >= r['words_at']:
            r['words_at'] = now + datetime.timedelta(seconds=WORDS_EVERY_S)
            words = alarms.after_ring(r['label'])[1]
            sounds.append((self.say, ' '.join(p for p in ('Alarm çalıyor.', words) if p)))
        return sounds

    def run(self, stop):
        while not stop.wait(0.5):
            self.step()


def _clock_words(spec):
    minute = alarms.unpack(spec)[0]
    return alarms.clock_speech(datetime.time(minute // 60, minute % 60))      # "sabah yedide"
