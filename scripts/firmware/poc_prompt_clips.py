#!/usr/bin/env python3
"""PoC bilekliğinin kendi cümlelerini ses dosyasına çevirir (telefonsuz kullanım için).

Bileklikte konuşma sentezi yok. `PocAudio`, `Prompt` numarasıyla LittleFS'teki tek dosyalık paketten
(`/prompts.rpk`, biçim `firmware/poc/PromptPack.h`) sesi çalar; paket yoksa eski tek tek dosyaları
(`/p/NN.mp3`), o da yoksa yalnız tonu. Bu betik:

1. `scripts/firmware/poc_prompt_dump.cpp`'yi derleyip bütün cümleleri `PocRuntime.h`'den alır
   (numaralar yalnız sona eklenir, eski dosya adları değişmez).
2. Her cümleyi sunucunun ses zinciriyle aynı biçimde seslendirir: `espeak-ng -v tr` veya Piper,
   ardından 16 kHz mono 32 kbit/s MP3 (`ffmpeg` ya da `lame`).
3. Sesleri tek pakete koyar. LittleFS her dosyaya bütün 4 KiB'lik bloklar verir. 93 ayrı dosya, son
   bloklarının boş kalan kısmıyla ~190 KiB kaybediyor ve 896 KiB'lik bölüme sığmıyordu (9 Aralık 2026).
4. İstenirse `mklittlefs` ile LittleFS görüntüsü üretir ve RehberPoc'un bölüm tablosundaki
   (`firmware/esp32/RehberPoc/partitions.csv`)
   `spiffs` adresine yazma komutunu yazdırır.
5. İstenirse (`--check`) her sesi üretimdeki Whisper'a geri dinletir (`whisper-check.json`).

Örnekler:
    python3 scripts/firmware/poc_prompt_clips.py --list
    python3 scripts/firmware/poc_prompt_clips.py --out release/poc-prompts --image
    python3 scripts/firmware/poc_prompt_clips.py --out release/poc-prompts --piper tr_TR-dfki-medium.onnx --rate 150
    .tools/agent-e2e/bin/python scripts/firmware/poc_prompt_clips.py --out release/poc-prompts --check-only
    # doğal ses (GPU); geri dinlemede anlaşılmayan cümle başka tohumla yeniden üretilir
    .tools/tts-chatterbox/bin/python scripts/firmware/poc_prompt_clips.py --out release/poc-prompts \
        --wav-voice scripts/hardware/chatterbox_voice.py:factory --only 48:3,121
"""
import argparse
import collections
import difflib
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
DUMP_SRC = ROOT / 'scripts' / 'firmware' / 'poc_prompt_dump.cpp'
PARTITIONS = ROOT / 'firmware' / 'esp32' / 'RehberPoc' / 'partitions.csv'


def _spiffs_partition(path=PARTITIONS):
    """(offset, size) of the "spiffs" line in RehberPoc's partition table (9 Dec 2026: 0x2B0000, 1280 KiB)."""
    for line in path.read_text(encoding='utf-8').splitlines():
        cols = [c.strip() for c in line.split('#', 1)[0].split(',')]
        if len(cols) >= 5 and cols[0] == 'spiffs':
            return int(cols[3], 0), int(cols[4], 0)
    raise SystemExit(f'{path}: spiffs bölümü yok')


LITTLEFS_OFFSET, LITTLEFS_SIZE = _spiffs_partition()
# The module watch has the same size at another address (two program slots): one image serves both.
MODULE_OFFSET, MODULE_SIZE = _spiffs_partition(PARTITIONS.with_name('partitions_8mb.csv'))
# The v14 main board has twice the room, and alone it can measure a pulse and see that the charge has ended: 24 sentences more.
Board = collections.namedtuple('Board', 'offset size flash')
BOARDS = {
    'poc': Board(LITTLEFS_OFFSET, LITTLEFS_SIZE, 'esptool.py --chip esp32 --port /dev/ttyUSB0'),
    'anakart14': Board(*_spiffs_partition(PARTITIONS.with_name('partitions_16mb.csv')),
                       'esptool.py --chip esp32s3 --port /dev/ttyACM0'),
}
ONLY_V14 = frozenset([*range(131, 154), 155])   # firmware/poc/PocRuntime.h: PulseNotWorn .. Num100, ChargeFull
LITTLEFS_BLOCK = 4096
LITTLEFS_PAGE = 256
# 24 kbit/s is plenty for one short spoken sentence at 16 kHz mono (16 kbit/s cuts the "s"/"ş" band).
DEFAULT_BITRATE_K = 24
# firmware/poc/PromptPack.h
PACK_NAME = 'prompts.rpk'
PACK_MAGIC = b'RPK1'
PACK_MAX_ENTRIES = 255
PACK_MAX_CLIP = 96 * 1024     # PocAudio kMaxClip: one clip is read whole into PSRAM
# "Understood" in the Whisper back-check: character similarity of the folded texts.
CHECK_SIMILARITY = 0.85


def load_prompts(cxx='g++'):
    """Compile the dump helper on the host and return [{'n', 'tone', 'text'}, ...]."""
    with tempfile.TemporaryDirectory(prefix='rehber-prompts-') as tmp:
        exe = pathlib.Path(tmp) / 'poc_prompt_dump'
        subprocess.run([cxx, '-std=c++17', '-O1', f'-I{ROOT}', str(DUMP_SRC), '-o', str(exe)],
                       check=True, cwd=ROOT)
        out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
    prompts = [json.loads(line) for line in out.splitlines() if line.strip()]
    for i, p in enumerate(prompts, start=1):
        if p['n'] != i or not p['text'].strip():
            raise SystemExit(f'beklenmeyen istem: {p}')
    return prompts


def for_board(prompts, board):
    """The sentences this board can say; the others would only fill its partition."""
    return [p for p in prompts if board == 'anakart14' or p['n'] not in ONLY_V14]


def clip_name(n):
    return f'{n:02d}.mp3'


def _audio_gain():
    try:
        gain = float(os.environ.get('REHBER_AUDIO_GAIN', '0.85'))
    except ValueError:
        return 0.85
    return gain if 0.1 <= gain <= 2.0 else 0.85


def _encode_mp3(wav, mp3, bitrate_k=DEFAULT_BITRATE_K):
    """16 kHz mono MP3 like the OCR service's (services/ocr/app.py `_synthesize_mp3`), at a lower bit rate,
    with leading/trailing silence trimmed (ffmpeg) so the wristband speaks at once."""
    if shutil.which('ffmpeg'):
        trim = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,'
                'areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse,')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(wav), '-ar', '16000', '-ac', '1',
                        '-codec:a', 'libmp3lame', '-b:a', f'{bitrate_k}k', '-af', f'{trim}volume={_audio_gain()}',
                        '-write_xing', '0', '-id3v2_version', '0', str(mp3)], check=True)
    elif shutil.which('lame'):
        subprocess.run(['lame', '--quiet', '--resample', '16', '-m', 'm', '-b', str(bitrate_k), '--scale',
                        f'{_audio_gain()}', '-t', str(wav), str(mp3)], check=True)
    else:
        raise SystemExit('MP3 için ffmpeg ya da lame gerekli.')


def _spoken(text):
    """Written -> spoken Turkish (services/ocr/tr_speech.py), as the server and the desk bridge do."""
    sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
    import tr_speech  # noqa: PLC0415
    return tr_speech.normalize(text) or text


def load_wav_voice(spec):
    """'path/to/module.py:factory' -> factory() -> voice(text) returning WAV bytes (e.g. a GPU voice adapter)."""
    import importlib.util  # noqa: PLC0415
    path, fn = spec.rsplit(':', 1)
    mod_spec = importlib.util.spec_from_file_location('prompt_voice', path)
    mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(mod)
    return getattr(mod, fn)()


def synthesize(text, mp3, rate=155, piper_model=None, bitrate_k=DEFAULT_BITRATE_K, wav_voice=None, seed=None):
    """One sentence -> 16 kHz mono MP3, with the same engines the OCR service uses (or `wav_voice`)."""
    with tempfile.TemporaryDirectory(prefix='rehber-tts-') as tmp:
        txt = pathlib.Path(tmp) / 'p.txt'
        wav = pathlib.Path(tmp) / 'p.wav'
        txt.write_text(_spoken(text), encoding='utf-8')
        if wav_voice is not None:
            wav.write_bytes(wav_voice(_spoken(text)) if seed is None else wav_voice(_spoken(text), seed=seed))
        elif piper_model:
            length_scale = max(0.5, min(1.8, 165.0 / float(rate)))
            with txt.open('rb') as stdin_file:
                subprocess.run(['piper', '--model', piper_model, '--length_scale', f'{length_scale:.2f}',
                                '--noise_scale', '0.45', '--noise_w', '0.6',
                                '--output_file', str(wav)], stdin=stdin_file, check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            engine = shutil.which('espeak-ng') or shutil.which('espeak')
            if not engine:
                raise SystemExit('espeak-ng (ya da --piper MODEL) gerekli.')
            subprocess.run([engine, '-v', 'tr', '-s', str(int(rate)), '-f', str(txt), '-w', str(wav)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _encode_mp3(wav, mp3, bitrate_k)


def find_mklittlefs(explicit=None):
    if explicit:
        return explicit
    found = shutil.which('mklittlefs')
    if found:
        return found
    data_dirs = [pathlib.Path('/tmp/rehber-v03-tools/data'), ROOT / '.tools' / 'arduino-data',
                 pathlib.Path.home() / '.arduino15']
    for base in data_dirs:
        for cand in sorted((base / 'packages' / 'esp32' / 'tools' / 'mklittlefs').glob('*/mklittlefs')):
            if cand.is_file() and os.access(cand, os.X_OK):
                return str(cand)
    return None


def littlefs_blocks(sizes):
    """Blocks the files take in LittleFS: each file whole 4 KiB blocks (+1 for its metadata pair share),
    plus the root and /p directory pairs and a reserve the filesystem needs to work."""
    return sum(-(-n // LITTLEFS_BLOCK) for n in sizes) + len(sizes) // 8 + 2 * 2 + 4


def build_pack(clips_by_n):
    """{prompt number: MP3 bytes} -> the "RPK1" pack (firmware/poc/PromptPack.h). Entry n is prompt n;
    a number with no clip gets length 0 (the wristband plays that prompt's tone)."""
    if not clips_by_n:
        raise ValueError('boş paket')
    count = max(clips_by_n)
    if min(clips_by_n) < 1 or count > PACK_MAX_ENTRIES:
        raise ValueError(f'istem numarası 1-{PACK_MAX_ENTRIES} olmalı')
    table, data = [], bytearray()
    start = 8 + 8 * count
    for n in range(1, count + 1):
        clip = clips_by_n.get(n, b'')
        if len(clip) > PACK_MAX_CLIP:
            raise ValueError(f'{clip_name(n)}: {len(clip)} B, bileklik en çok {PACK_MAX_CLIP} B okur')
        table.append((start + len(data), len(clip)) if clip else (0, 0))
        data += clip
    header = PACK_MAGIC + struct.pack('<HH', count, 0)
    return header + b''.join(struct.pack('<II', off, n) for off, n in table) + bytes(data)


def read_pack(blob):
    """The inverse of build_pack, with the firmware's checks: {n: bytes} of the clips it would play."""
    if len(blob) < 8 or blob[:4] != PACK_MAGIC:
        raise ValueError('paket değil')
    count, _ = struct.unpack_from('<HH', blob, 4)
    start = 8 + 8 * count
    if not 1 <= count <= PACK_MAX_ENTRIES or start > len(blob):
        raise ValueError('bozuk paket başlığı')
    out = {}
    for n in range(1, count + 1):
        off, size = struct.unpack_from('<II', blob, 8 + 8 * (n - 1))
        if size and start <= off and off + size <= len(blob) and size <= PACK_MAX_CLIP:
            out[n] = bytes(blob[off:off + size])
    return out


def _fold(text):
    table = str.maketrans('çğıöşüâîû', 'cgiosuaiu')
    kept = ''.join(c if c.isalnum() else ' ' for c in text.replace('İ', 'i').replace('I', 'ı').lower())
    return ' '.join(kept.translate(table).split())


def whisper_check(prompts, clips_dir):
    """Every clip through the production transcriber (services/ocr/stt.py): what a listener-like model hears.
    Needs faster-whisper (the .tools/agent-e2e environment)."""
    sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
    os.environ.setdefault('HF_HOME', str(ROOT / '.tools' / 'whisper-models'))
    import stt  # noqa: PLC0415
    tr = stt.WhisperTranscriber(engine='whisper', cpu_threads=os.cpu_count() or 4)
    if tr.status() != 'ok':
        raise SystemExit(f'Whisper yok ({tr.status()}); .tools/agent-e2e/bin/python ile çalıştırın.')
    ffmpeg = shutil.which('ffmpeg') or str(ROOT / '.tools' / 'agent-e2e' / 'tools-bin' / 'ffmpeg')
    rows = []
    for p in prompts:
        mp3 = clips_dir / clip_name(p['n'])
        pcm = subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-i', str(mp3), '-ar', '16000', '-ac', '1',
                              '-f', 's16le', '-'], check=True, capture_output=True).stdout
        heard = tr.transcribe(pcm)
        similarity = difflib.SequenceMatcher(None, _fold(p['text']), _fold(heard)).ratio()
        rows.append({'n': p['n'], 'text': p['text'], 'heard': heard, 'similarity': round(similarity, 2)})
    return rows


def build_image(data_dir, image, mklittlefs, size=LITTLEFS_SIZE):
    out = subprocess.run([mklittlefs, '-c', str(data_dir), '-b', str(LITTLEFS_BLOCK), '-p', str(LITTLEFS_PAGE),
                          '-s', str(size), str(image)], capture_output=True, text=True)
    # mklittlefs prints "Error adding file!" and still exits 0 when the partition is full
    if out.returncode != 0 or 'error' in (out.stdout + out.stderr).lower():
        raise SystemExit('mklittlefs: ' + (out.stdout + out.stderr).strip())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--list', action='store_true', help='cümleleri yazdır, ses üretme')
    ap.add_argument('--json', action='store_true', help='--list çıktısı JSON olsun')
    ap.add_argument('--out', default=str(ROOT / 'release' / 'poc-prompts'), help='çıktı klasörü (içine p/ açılır)')
    ap.add_argument('--board', choices=sorted(BOARDS), default='poc',
                    help='poc: PoC kartları ve modüllü saat; anakart14: v14 anakartı (nabız cümleleri de)')
    ap.add_argument('--rate', type=int, default=155, help='konuşma hızı, kelime/dk (100-300)')
    ap.add_argument('--piper', default=os.environ.get('REHBER_PIPER_MODEL', ''), help='Piper modeli (.onnx)')
    ap.add_argument('--wav-voice', default='', help='modül.py:fabrika -> ses(metin) WAV baytı (ör. Chatterbox)')
    ap.add_argument('--only', default='', help='yalnız bu cümleleri yeniden üret (tohum isteğe bağlı), ör. 48:3,121; ötekiler --out içinde kalır')
    ap.add_argument('--reseed', default='', help='--wav-voice ile: kötü çıkan cümleye başka tohum, ör. 88:3,19:5')
    ap.add_argument('--image', action='store_true', help='LittleFS görüntüsü de üret')
    ap.add_argument('--bitrate', type=int, default=DEFAULT_BITRATE_K, help='MP3 bit hızı, kbit/s (16-48)')
    ap.add_argument('--mklittlefs', default=None)
    ap.add_argument('--check', action='store_true', help='üretince sesleri Whisper\'a geri dinlet')
    ap.add_argument('--check-only', action='store_true', help='var olan sesleri yalnız Whisper\'a dinlet')
    args = ap.parse_args(argv)
    if not 100 <= args.rate <= 300:
        ap.error('--rate 100-300 olmalı')
    if not 16 <= args.bitrate <= 48:
        ap.error('--bitrate 16-48 olmalı')

    board = BOARDS[args.board]
    prompts = for_board(load_prompts(), args.board)
    if args.list:
        if args.json:
            json.dump(prompts, sys.stdout, ensure_ascii=False, indent=1)
            print()
        else:
            for p in prompts:
                print(f"{clip_name(p['n'])}  [{p['tone']}]  {p['text']}")
        return 0

    data = pathlib.Path(args.out)
    clips = data / 'p'
    if args.check_only:
        return _write_check(prompts, data, clips)
    clips.mkdir(parents=True, exist_ok=True)
    wav_voice = load_wav_voice(args.wav_voice) if args.wav_voice else None
    reseed = {int(a): int(b) for a, b in (x.split(':') for x in args.reseed.split(',') if x)}
    only = [x.split(':') for x in args.only.split(',') if x]
    reseed.update({int(x[0]): int(x[1]) for x in only if len(x) > 1})
    wanted = {int(x[0]) for x in only} or {p['n'] for p in prompts}
    if not wanted <= {p['n'] for p in prompts}:
        ap.error('--only: böyle bir cümle numarası yok')
    for p in prompts:
        if p['n'] not in wanted:
            continue
        synthesize(p['text'], clips / clip_name(p['n']), rate=args.rate, piper_model=args.piper or None,
                   bitrate_k=args.bitrate, wav_voice=wav_voice, seed=reseed.get(p['n']))
    (data / 'prompts.json').write_text(json.dumps(prompts, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    sizes = [(clips / clip_name(p['n'])).stat().st_size for p in prompts]
    pack = build_pack({p['n']: (clips / clip_name(p['n'])).read_bytes() for p in prompts})
    (data / PACK_NAME).write_bytes(pack)
    blocks = littlefs_blocks([len(pack)])
    print(f'{len(prompts)} ses: {clips} ({sum(sizes) / 1024:.0f} KiB); tek paket {PACK_NAME} {len(pack) / 1024:.0f} KiB, '
          f'LittleFS\'te ≈{blocks * 4} KiB (ayrı dosyalar ≈{littlefs_blocks(sizes) * 4} KiB olurdu); '
          f'bölüm {board.size // 1024} KiB')
    if blocks * LITTLEFS_BLOCK > board.size * 0.9:
        raise SystemExit('Ses paketi LittleFS bölümüne sığmıyor; --rate artırın ya da cümleleri kısaltın.')
    if args.image:
        tool = find_mklittlefs(args.mklittlefs)
        if not tool:
            raise SystemExit('mklittlefs bulunamadı (--mklittlefs YOL).')
        staging = data / 'littlefs'
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir()
        shutil.copyfile(data / PACK_NAME, staging / PACK_NAME)
        image = data / 'rehber-poc-prompts.littlefs.bin'
        build_image(staging, image, tool, board.size)
        print(f'LittleFS görüntüsü: {image}')
        print(f'Yazmak için: {board.flash} write_flash 0x{board.offset:X} {image}')
        if args.board == 'poc':
            print(f'Modüllü saatte: esptool.py --chip esp32s3 --port /dev/ttyACM0 write_flash 0x{MODULE_OFFSET:X} {image}')
    if args.check:
        return _write_check(prompts, data, clips)
    return 0


def _write_check(prompts, data, clips):
    rows = whisper_check(prompts, clips)
    (data / 'whisper-check.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    missed = [r for r in rows if r['similarity'] < CHECK_SIMILARITY]
    print(f'Whisper geri dinleme: {len(rows) - len(missed)}/{len(rows)} anlaşıldı (benzerlik ≥ {CHECK_SIMILARITY}).')
    for r in missed:
        print(f"  {clip_name(r['n'])}  {r['text']!r} -> {r['heard']!r} ({r['similarity']})")
    return 0


if __name__ == '__main__':
    sys.exit(main())
