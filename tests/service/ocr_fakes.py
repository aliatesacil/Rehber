"""Fakes for the OCR subprocesses, shared by the service tests.

The second OCR channel runs as a process that can be ended (app._StoppableChild, subprocess.Popen). Importing this
module sends it through `subprocess.run` instead, so a test that fakes `app.subprocess.run` sees both channels, as
before 21 Dec 2026. The real class is `REAL_CHILD_RUN` (offline_check_test.py tests it with real processes).
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import app  # noqa: E402

REAL_CHILD_RUN = app._StoppableChild.run


def _run_through_fake(self, cmd, timeout, **kwargs):
    if self._stopped:
        raise subprocess.SubprocessError('stopped')
    subprocess.run(cmd, check=True, timeout=timeout, **kwargs)


app._StoppableChild.run = _run_through_fake


def tsv(text, conf=95, left=20, top=20, char=9, height=14, pitch=24):
    """Tesseract TSV for a text: one box per word, a line every `pitch` px. `conf` for every word."""
    rows = ['level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext']
    for number, line in enumerate(text.split('\n')):
        x = left
        for index, token in enumerate(line.split()):
            width = char * len(token)
            rows.append(f'5\t1\t1\t1\t{number + 1}\t{index + 1}\t{x}\t{top + number * pitch}\t{width}\t{height}'
                        f'\t{conf}\t{token}')
            x += width + char
    return '\n'.join(rows)


def write_reading(cmd, text, conf=95, **boxes):
    """What `tesseract image out ... txt tsv` leaves behind."""
    Path(cmd[2] + '.txt').write_text(text, encoding='utf-8')
    if 'tsv' in cmd:
        Path(cmd[2] + '.tsv').write_text(tsv(text, conf, **boxes), encoding='utf-8')
