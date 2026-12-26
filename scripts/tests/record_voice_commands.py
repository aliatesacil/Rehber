#!/usr/bin/env python3
"""İnsan sesiyle sesli komut ölçümü için kayıt kiti.

Sesli komut ölçümleri şimdiye kadar yalnız sentetik sesle yapıldı. Bu kit, gerçek insanların aynı 75 komut
cümlesini (`eval_voice_commands.py`, 25 komut × 3 söyleyiş) söylemesini kaydeder. Ölçüm betiği bu kayıtları
`--recordings` ile, sentetik seslerle aynı yoldan geçirir: üretimdeki Whisper, üretimdeki ajan, isteğe bağlı
ESC-50 gürültüsü.

Kim kaydedilir: yalnız bilgilendirilip yazılı açık rıza veren kişiler; 18 yaş altında veli onayı da gerekir.
Kurallar: docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md, "Sesli komut kayıtları". Kit rıza sorusuna "evet"
denmeden kayıt yapmaz. Ad hiçbir yere yazılmaz: konuşmacı, belgedeki katılımcı kodudur (G-01, E-03 …). Kodla
adı eşleyen liste yalnız kâğıttadır, danışmanın dolabında durur.

Kayıt: Enter'a basınca kayıt başlar. Cümle söylenir, Enter'a yeniden basılınca biter. Bu, bileklikteki
bas-konuş gibidir; en çok 15 s sürer. Her kayıttan sonra uzunluk ve ses düzeyi denetlenir. Kayıttan sonra:
  Enter = sıradaki cümle, t = tekrar kaydet, a = atla, ç = çık.
Yarıda kalırsa aynı kodla yeniden başlatılır; kaydedilmiş cümleler atlanır.

Dosyalar `.tools/datasets/voice-human/` altında durur ve git dışıdır:
- `<kod>/NNN.wav`: 16 kHz mono 16 bit;
- `manifest.csv`: ölçüm betiğinin okuduğu liste;
- `speakers.csv`: kod, kayıt tarihi ve mikrofon. Ad yoktur; tarih, silme süresini izlemek içindir.

  python3 scripts/tests/record_voice_commands.py --speaker G-01 --mic "dizüstü iç mikrofonu"
  python3 scripts/tests/record_voice_commands.py --list
  python3 scripts/tests/record_voice_commands.py --delete G-01
  python3 scripts/tests/record_voice_commands.py --speaker G-01 --set rehber      # "Rehber" ile uyanma: 20 söz, ≈3 dakika
  .tools/agent-e2e/bin/python scripts/tests/wake_exam.py --human                  # onların ölçümü
  .tools/agent-e2e/bin/python -I scripts/tests/eval_voice_commands.py --recordings .tools/datasets/voice-human \\
      --snrs temiz,5,0,-3 --seed <yeni tohum> --out /tmp/voice-human.json
"""
import argparse
import array
import csv
import datetime
import importlib.util
import pathlib
import random
import re
import shutil
import signal
import subprocess
import sys
import wave

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / '.tools' / 'datasets' / 'voice-human'
MANIFEST = 'manifest.csv'
MANIFEST_FIELDS = ('file', 'label', 'text', 'speaker', 'variant')   # eval_voice_commands.MANIFEST_FIELDS
SPEAKERS = 'speakers.csv'
SPEAKER_FIELDS = ('speaker', 'date', 'mic')
CODE = re.compile(r'^[GEU]-\d{2}$')   # the KVKK document's participant code (G-07, E-03, U-01), never a name
RATE = 16000
MAX_SECONDS = 15                     # stt.MAX_SECONDS: the wristband's longest push-to-talk
MIN_SECONDS = 0.5
QUIET_PEAK = 1500                    # of 32767: too far from the microphone
CLIP_LEVEL = 32000
CLIP_SHARE = 0.001                   # more than 0.1 % of samples at the rail: too loud
KEEP_DAYS = 14                       # the KVKK document's deletion deadline for recordings

# --set rehber: is the desk bridge (and later the watch) woken by a real voice? Measured by wake_exam.py --human.
REHBER_START = 200                   # file numbers after the 75 commands of the first set
REHBER = {
    'rehber': ['Rehber.', 'Rehber!', 'Hey Rehber.', 'Rehber, saat kaç?', 'Rehber, bunu oku.', 'Rehber, önümde ne var?', 'Rehber, dur.',
               'Hey Rehber, bu kaç lira?', 'Rehber, bu ne renk?', 'Rehber, tekrar et.', 'Rehber, son kullanma tarihi ne?',
               'Rehber, karekodu oku.', 'Hey Rehber, bugün günlerden ne?', 'Rehber, ışık yanıyor mu?'],
    'rehbersiz': ['Rehberlik öğretmenim aradı.', 'Haberler kaçta başlıyor?', 'Beyler, biraz sessiz olun.', 'Berber bugün açık mı?',
                  'Defterimi gördün mü?', 'Yemek hazır, gelin.'],
}

CONSENT_TEXT = """Bu kayıtlar yalnız REHBER bilekliğinin sesli komutları ne kadar doğru anladığını ölçmek içindir.
- Ad söylenmez, dosyalarda ad yoktur: yalnız konuşmacı kodu ({speaker}).
- Kayıtlar bu bilgisayardan başka yere gönderilmez, internete yüklenmez.
- Ölçüm bitince ve en geç {days} gün içinde silinir; istediğin an "--delete {speaker}" ile hemen silinir.
- Yazılı açık rıza formu imzalanmadan (18 yaş altında veli onayı da) kayıt yapılmaz."""


def load_sentences():
    spec = importlib.util.spec_from_file_location('eval_voice_commands', ROOT / 'scripts/tests/eval_voice_commands.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.SENTENCES


def plan(sentences, speaker, start=0):
    """[(index, label, text, variant)] in a per-speaker shuffled order; index is stable across runs."""
    items = []
    for label, texts in sentences.items():
        for i, text in enumerate(texts):
            items.append((start + len(items), label, text, str(i + 1)))
    random.Random(speaker).shuffle(items)
    return items


# --- Files ------------------------------------------------------------------------------------------
def read_csv(path, fields):
    if not path.exists():
        return []
    with path.open(encoding='utf-8', newline='') as f:
        return [{k: row.get(k, '') for k in fields} for row in csv.DictReader(f)]


def write_csv(path, fields, rows):
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def wav_stats(path):
    """(seconds, peak, share of clipped samples) of a 16-bit mono WAV."""
    with wave.open(str(path), 'rb') as w:
        if w.getsampwidth() != 2:
            raise ValueError('16 bit değil')
        frames = w.readframes(w.getnframes())
        rate, channels = w.getframerate(), w.getnchannels()
    samples = array.array('h')
    samples.frombytes(frames)
    if sys.byteorder == 'big':
        samples.byteswap()
    if not samples:
        return 0.0, 0, 0.0
    peak = max(abs(min(samples)), max(samples))
    clipped = sum(1 for s in samples if s >= CLIP_LEVEL or s <= -CLIP_LEVEL)
    return len(samples) / channels / rate, peak, clipped / len(samples)


def check(path):
    """Problems a listener would hear, in Turkish; empty when the take is usable."""
    try:
        seconds, peak, clipped = wav_stats(path)
    except (OSError, EOFError, ValueError, wave.Error) as error:
        return [f'dosya okunamadı ({error})']
    problems = []
    if seconds < MIN_SECONDS:
        problems.append(f'çok kısa ({seconds:.1f} s)')
    if peak < QUIET_PEAK:
        problems.append('çok sessiz: mikrofona yaklaş')
    if clipped > CLIP_SHARE:
        problems.append('çok yüksek, ses bozuldu: biraz uzaklaş')
    return problems


# --- Recording -----------------------------------------------------------------------------------------
class Arecord:
    """ALSA `arecord`: starts on start(), stops on stop() (SIGINT lets it finish the WAV header)."""

    def __init__(self, device='default'):
        if not shutil.which('arecord'):
            raise SystemExit('arecord yok (alsa-utils).')
        self.device = device
        self.proc = None

    def start(self, path):
        self.proc = subprocess.Popen(['arecord', '-q', '-D', self.device, '-f', 'S16_LE', '-r', str(RATE), '-c', '1',
                                      '-t', 'wav', '-d', str(MAX_SECONDS), str(path)])

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
        if self.proc:
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.proc = None


class Session:
    def __init__(self, out, speaker, mic='', recorder=None, ask=input, say=print, today=None):
        self.out, self.speaker, self.mic = pathlib.Path(out), speaker, mic
        self.recorder, self.ask, self.say = recorder, ask, say
        self.today = today or datetime.date.today()

    def consent(self):
        self.say(CONSENT_TEXT.format(speaker=self.speaker, days=KEEP_DAYS))
        answer = self.ask('Yazılı açık rıza alındı mı? (evet/hayır) ').strip().lower()
        return answer == 'evet'

    def run(self, sentences, start=0):
        """Records every sentence of the plan not yet in the manifest; returns how many were saved."""
        if not self.consent():
            self.say('Rıza yoksa kayıt yapılmaz.')
            return 0
        folder = self.out / self.speaker
        folder.mkdir(parents=True, exist_ok=True)
        manifest = read_csv(self.out / MANIFEST, MANIFEST_FIELDS)
        done = {r['file'] for r in manifest if r['speaker'] == self.speaker}
        speakers = read_csv(self.out / SPEAKERS, SPEAKER_FIELDS)
        if not any(s['speaker'] == self.speaker for s in speakers):
            speakers.append({'speaker': self.speaker, 'date': self.today.isoformat(), 'mic': self.mic})
            write_csv(self.out / SPEAKERS, SPEAKER_FIELDS, speakers)
        items = plan(sentences, self.speaker, start)
        todo = [it for it in items if f'{self.speaker}/{it[0]:03d}.wav' not in done]
        self.say(f'{len(items) - len(todo)} cümle kayıtlı, {len(todo)} kaldı.')
        saved = 0
        for n, (index, label, text, variant) in enumerate(todo, 1):
            rel = f'{self.speaker}/{index:03d}.wav'
            path = self.out / rel
            while True:
                self.say(f'\n[{n}/{len(todo)}]  «{text}»')
                self.ask('Enter: kaydı başlat ')
                self.recorder.start(path)
                self.ask('… söyle, bitince Enter ')
                self.recorder.stop()
                problems = check(path)
                if problems:
                    self.say('  ! ' + '; '.join(problems))
                    answer = self.ask('Enter: tekrar kaydet · k: yine de kaydet · a: atla · ç: çık ')
                else:
                    answer = self.ask('Enter: sıradaki · t: tekrar · a: atla · ç: çık ')
                answer = answer.strip().lower()
                if answer in ('a', 'ç'):
                    path.unlink(missing_ok=True)
                    if answer == 'ç':
                        self.say(f'Çıkılıyor; {saved} yeni kayıt.')
                        return saved
                    break
                if answer == 't' or (problems and answer != 'k'):
                    continue
                manifest.append({'file': rel, 'label': label, 'text': text, 'speaker': self.speaker,
                                 'variant': variant})
                write_csv(self.out / MANIFEST, MANIFEST_FIELDS, manifest)
                saved += 1
                break
        self.say(f'\nBitti: {saved} yeni kayıt. Silmek için: --delete {self.speaker}')
        return saved


def delete(out, speaker, say=print):
    out = pathlib.Path(out)
    rows = read_csv(out / MANIFEST, MANIFEST_FIELDS)
    keep = [r for r in rows if r['speaker'] != speaker]
    if (out / MANIFEST).exists():
        write_csv(out / MANIFEST, MANIFEST_FIELDS, keep)
    speakers = read_csv(out / SPEAKERS, SPEAKER_FIELDS)
    if (out / SPEAKERS).exists():
        write_csv(out / SPEAKERS, SPEAKER_FIELDS, [s for s in speakers if s['speaker'] != speaker])
    folder = out / speaker
    if folder.is_dir():
        shutil.rmtree(folder)
    say(f'{speaker}: {len(rows) - len(keep)} kayıt silindi.')
    return len(rows) - len(keep)


def listing(out, today=None, say=print):
    out = pathlib.Path(out)
    today = today or datetime.date.today()
    rows = read_csv(out / MANIFEST, MANIFEST_FIELDS)
    late = []
    for s in read_csv(out / SPEAKERS, SPEAKER_FIELDS):
        count = sum(r['speaker'] == s['speaker'] for r in rows)
        try:
            age = (today - datetime.date.fromisoformat(s['date'])).days
        except ValueError:
            age = None
        note = '' if age is None or age <= KEEP_DAYS else f'  ! {KEEP_DAYS} günü geçti, silinmeli'
        if note:
            late.append(s['speaker'])
        say(f"{s['speaker']}: {count} kayıt, {s['date']} ({s['mic']}){note}")
    return late


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    ap.add_argument('--speaker', help='katılımcı kodu: G-, E- ya da U- ve iki rakam (G-01); ad değil')
    ap.add_argument('--mic', default='', help='mikrofonun kısa tarifi, ör. "dizüstü iç mikrofonu"')
    ap.add_argument('--device', default='default', help='arecord aygıtı (arecord -L)')
    ap.add_argument('--set', default='komut', choices=['komut', 'rehber'], help='komut: 75 bileklik komutu | rehber: "Rehber" ile uyanma, 20 söz')
    ap.add_argument('--list', action='store_true', help='kayıtlı konuşmacılar ve tarihleri')
    ap.add_argument('--delete', metavar='KOD', help='bu konuşmacının bütün kayıtlarını sil')
    args = ap.parse_args(argv)
    for code in (args.speaker, args.delete):
        if code is not None and not CODE.match(code):
            ap.error(f'"{code}" bir katılımcı kodu değil: G-01 gibi yaz (ad yazma). Bkz. VERI_YONETIMI_VE_KVKK.md §2.')
    if args.list:
        listing(args.out)
        return 0
    if args.delete:
        delete(args.out, args.delete)
        return 0
    if not args.speaker:
        ap.error('--speaker, --list ya da --delete gerekli')
    session = Session(args.out, args.speaker, args.mic, recorder=Arecord(args.device))
    try:
        session.run(*((REHBER, REHBER_START) if args.set == 'rehber' else (load_sentences(),)))
    except KeyboardInterrupt:
        session.recorder.stop()
        print('\nDurduruldu; kaydedilenler duruyor, aynı kodla devam edilir.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
