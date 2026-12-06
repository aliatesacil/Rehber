#!/usr/bin/env python3
"""Reproducible latency benchmark for REHBER's fast reading, pre-flight, low-light,
and visual Q&A backend optimizations.

Measures real wall-clock timings on this machine for:
  - Image preprocessing (full-res RGB PNG vs downscaled grayscale BMP)
  - Pre-flight quality gates (dark, glare, blur, finger-covered, bright 7.7 MP)
  - Low-light adaptive gamma + Retinex local contrast enhancement (speed & contrast gain)
  - Offline Turkish color (including warm-bulb compensation) & ambient light classification
  - Question-intent routing, targeted answer extraction (SKT expiry check/dosage/allergen/price),
    and follow-up OCR cache hits
  - Deterministic C++17 firmware transport & streaming MP3 TTFA model
"""
import sys as _rehber_sys
from pathlib import Path as _RehberPath

_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [
    str(_rehber_scripts / _n)
    for _n in ('common', 'hardware', 'mechanical', 'firmware', 'release', 'tests', 'android')
]
from script_paths import script_path as _script_path  # noqa: E402,F401

import datetime
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))

from app import (  # noqa: E402
    Engine,
    answer_question,
    classify_color,
    classify_light,
    classify_question_intent,
    diagnose_image,
    extract_smart_highlights,
    format_speech_text,
    prepare_for_ocr,
    split_first_sentence,
)


def make_highres_page_jpeg(size=(3200, 2400)):
    img = Image.new('RGB', size, (238, 236, 230))
    draw = ImageDraw.Draw(img)
    for y in range(120, size[1] - 120, 48):
        draw.rectangle([(180, y), (size[0] - 240, y + 14)], fill=(25, 25, 28))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=88)
    return buf.getvalue()


def make_dim_page_image(size=(1600, 1200)):
    img = Image.new('RGB', size, (40, 40, 40))
    draw = ImageDraw.Draw(img)
    for y in range(60, size[1] - 60, 44):
        draw.rectangle([(120, y), (size[0] - 120, y + 12)], fill=(18, 18, 18))
    return img


def make_glare_image(size=(1600, 1200)):
    img = Image.new('RGB', size, (95, 95, 95))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(450, 300), (1150, 880)], fill=(255, 255, 255))
    return img


def bench_ms(fn, runs=5):
    best = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        best.append((time.perf_counter() - t0) * 1000.0)
    best.sort()
    return round(best[len(best) // 2], 2)


def benchmark_firmware_model():
    cpp = r'''
#include "firmware/system/FastReadPipeline.h"
#include <cstdio>
int main() {
  using namespace rehber::system;
  const auto base = FastLinkProfile::v10Baseline();
  const auto fast = FastLinkProfile::fastV83();
  const uint32_t baseXfer = base.estimateTransferMs(base.targetJpegBytes, 40000);
  const uint32_t fastXfer = fast.estimateTransferMs(fast.targetJpegBytes, 40000);
  // First 2 frames (288 B) TTFA during download (excluding server OCR)
  const uint32_t fastStreamAudioStart = fast.estimateTransferMs(fast.targetJpegBytes, 288);
  // V10 Mp3Speech 1-frame-per-poll pre-scan for 40 KB (277 frames) at 2 ms loop tick
  const uint32_t basePrescanMs = (40000u / 144u) * 2u;
  std::printf(
      "{\"v10_transfer_ms\":%u,\"v83_transfer_ms\":%u,"
      "\"v83_stream_first_audio_xfer_ms\":%u,\"v10_mp3_prescan_ms\":%u,"
      "\"transfer_speedup\":%.2f}\n",
      baseXfer, fastXfer, fastStreamAudioStart, basePrescanMs,
      double(baseXfer + basePrescanMs) / double(fastStreamAudioStart));
  return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix='rehber-bench-') as td:
        src = Path(td) / 'bench.cpp'
        exe = Path(td) / 'bench'
        src.write_text(cpp, encoding='utf-8')
        subprocess.run(
            ['g++', '-std=c++17', '-O2', '-I', str(ROOT), str(src), '-o', str(exe)],
            check=True,
        )
        out = subprocess.check_output([str(exe)], text=True).strip()
        return json.loads(out)


def main():
    page_jpg = make_highres_page_jpeg()
    img = Image.open(io.BytesIO(page_jpg))
    img.load()
    dark_img = Image.new('RGB', (1600, 1200), (8, 8, 8))
    blur_img = Image.new('RGB', (1600, 1200), (140, 140, 140))
    covered_img = Image.new('RGB', (1600, 1200), (118, 36, 26))
    glare_img = make_glare_image()
    dim_img = make_dim_page_image()
    warm_img = Image.new('RGB', (800, 600), (226, 194, 146))

    with tempfile.TemporaryDirectory(prefix='rehber-bench-io-') as td:
        root = Path(td)

        def old_prep():
            p = ImageOps.autocontrast(img, cutoff=1)
            p.save(root / 'old.png')

        def new_prep():
            p = prepare_for_ocr(img)
            p.save(root / 'new.bmp', format='BMP')

        old_prep_ms = bench_ms(old_prep, runs=5)
        new_prep_ms = bench_ms(new_prep, runs=5)

    dark_reject_ms = bench_ms(lambda: diagnose_image(dark_img), runs=7)
    blur_reject_ms = bench_ms(lambda: diagnose_image(blur_img), runs=7)
    covered_reject_ms = bench_ms(lambda: diagnose_image(covered_img), runs=7)
    glare_reject_ms = bench_ms(lambda: diagnose_image(glare_img), runs=7)
    bright_diag_ms = bench_ms(lambda: diagnose_image(img), runs=7)

    dim_diag = diagnose_image(dim_img)
    before_stat = ImageStat.Stat(dim_img.convert('L'))
    enhanced_dim = None

    def run_low_light():
        nonlocal enhanced_dim
        enhanced_dim, _ = prepare_for_ocr(dim_img, diag=dim_diag, return_meta=True)

    low_light_ms = bench_ms(run_low_light, runs=7)
    after_stat = ImageStat.Stat(enhanced_dim)

    light_ms = bench_ms(lambda: classify_light(img), runs=7)
    color_ms = bench_ms(lambda: classify_color(img), runs=7)
    warm_color_ms = bench_ms(lambda: classify_color(warm_img), runs=7)

    sample_receipt = (
        'MİGROS MARKET\nSüt 1L 34,50 TL\nEkmek 12,00 TL\n'
        'SKT: 12.08.2027\nTOPLAM: 145,50 TL\nTel: 0850 200 40 00\n'
        'Teşekkür ederiz, yine bekleriz.'
    )
    sample_med = (
        'PAROL 500 mg Tablet\nGünde 2 kez, tok karnına\n'
        'SKT: 01.2025\nİçindekiler: Laktoz, nişasta.'
    )
    ref_day = datetime.date(2026, 12, 5)
    smart_ms = bench_ms(lambda: (
        extract_smart_highlights(sample_receipt, today=ref_day),
        format_speech_text(sample_receipt, mode='smart', today=ref_day),
        split_first_sentence(format_speech_text(sample_receipt, mode='smart', today=ref_day)),
    ), runs=15)
    intent_ms = bench_ms(
        lambda: classify_question_intent('Son kullanma tarihi geçmiş mi?'),
        runs=31,
    )
    qa_extract_ms = bench_ms(
        lambda: answer_question(sample_med, question='SKT geçmiş mi?', profile='yasli', today=ref_day),
        runs=21,
    )

    # Zero-OCR end-to-end Engine.ask() on JPEG bytes for light & color + cached OCR follow-up
    eng = Engine()
    dark_buf = io.BytesIO()
    dark_img.resize((640, 480)).save(dark_buf, 'JPEG', quality=85)
    dark_jpg = dark_buf.getvalue()
    zero_ocr_light_ms = bench_ms(lambda: eng.ask(dark_jpg, question='Işık açık mı?'), runs=7)
    zero_ocr_color_ms = bench_ms(lambda: eng.ask(dark_jpg, question='Bu ne renk?'), runs=7)

    # Pre-seed OCR cache for follow-up Q&A timing on same JPEG frame
    import hashlib
    bright_buf = io.BytesIO()
    img.resize((640, 480)).save(bright_buf, 'JPEG', quality=85)
    bright_jpg = bright_buf.getvalue()
    eng._ocr_cache.put(hashlib.sha256(bright_jpg).digest(), (sample_med, {'low_light_enhanced': False, 'glare_compensated': False}))
    followup_cached_qa_ms = bench_ms(
        lambda: eng.ask(bright_jpg, question='Doz ne?', profile='yasli', today=ref_day),
        runs=7,
    )

    fw = benchmark_firmware_model()
    summary = {
        'ocr_preprocess_7_7mp': {
            'before_rgb_png_ms': old_prep_ms,
            'after_gray_1600_bmp_ms': new_prep_ms,
            'speedup_x': round(old_prep_ms / max(0.01, new_prep_ms), 2),
        },
        'instant_vision_helpers_ms': {
            'dark_fast_reject_ms': dark_reject_ms,
            'ambient_light_ms': light_ms,
            'turkish_color_ms': color_ms,
            'smart_extract_and_split_ms': smart_ms,
        },
        'preflight_quality_gates_ms': {
            'dark_1_9mp_ms': dark_reject_ms,
            'blur_1_9mp_ms': blur_reject_ms,
            'covered_1_9mp_ms': covered_reject_ms,
            'glare_1_9mp_ms': glare_reject_ms,
            'bright_7_7mp_ms': bright_diag_ms,
        },
        'low_light_enhancement_1600px': {
            'enhance_ms': low_light_ms,
            'before_mean_luma': round(before_stat.mean[0], 1),
            'before_std_luma': round(before_stat.stddev[0], 1),
            'after_mean_luma': round(after_stat.mean[0], 1),
            'after_std_luma': round(after_stat.stddev[0], 1),
            'contrast_gain_x': round(after_stat.stddev[0] / max(0.1, before_stat.stddev[0]), 2),
        },
        'qa_routing_and_cache_ms': {
            'intent_route_ms': intent_ms,
            'direct_answer_extract_ms': qa_extract_ms,
            'warm_bulb_color_ms': warm_color_ms,
            'zero_ocr_light_qa_ms': zero_ocr_light_ms,
            'zero_ocr_color_qa_ms': zero_ocr_color_ms,
            'cached_ocr_followup_qa_ms': followup_cached_qa_ms,
        },
        'firmware_cellular_and_streaming_model': fw,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
