#!/usr/bin/env python3
"""Masadaki bütün işler tek komutla: usb_read_bridge.py'nin köprüsü + alarm (TELEFONSUZ_AJAN.md §4.17).

Bütün seçenekler köprününkidir (usb_read_bridge.py --help); burada eklenenler:

    .tools/placement-python/bin/python scripts/hardware/rehber_masa.py --vlm gemma4:e4b-it-q4_K_M --connectors shop
    --alarm-file YOL   alarmların dosyası ('' = yalnız RAM)
    --no-alarm         alarm yok

usb_read_bridge.py Deney A için donuktur; buradaki ekler onu değiştirmeden sarar.
"""
import argparse
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import usb_read_bridge as base  # noqa: E402  (adds services/ocr to sys.path)

import desk_alarm  # noqa: E402

ORDER_CONFIRM_S = 60.0


class DeskBridge(base.Bridge):
    alarm = None       # desk_alarm.DeskAlarm

    def command(self, question, source='ask'):
        with self.cond:
            waiting = self.pending is not None
        if self.alarm is not None and (not waiting or self.alarm.ringing):   # a waiting "evet" is answered first
            said = self.alarm.command(question)
            if said is not None:
                return self._local(said, 'alarm', question, source)
        return super().command(question, source=source)

    def _ask_confirm(self, kind, data, answer, question, source, **extra):
        """Bir siparişin özeti uzundur (ürün, toplam, ödeme, adres): "evet" için daha uzun beklenir."""
        usual = self.confirm_s
        if kind == 'tool' and extra.get('tool') == 'shop_order' or isinstance(data, dict) and data.get('tool') == 'shop_order':
            self.confirm_s = max(usual, ORDER_CONFIRM_S)
        try:
            return super()._ask_confirm(kind, data, answer, question, source, **extra)
        finally:
            self.confirm_s = usual

    def cancel_read(self):
        """Durdur (düğme, Escape, sözlü "dur", kartın uzun basışı) çalan alarmı da kapatır."""
        closed = self.alarm is not None and self.alarm.stop()
        return {**super().cancel_read(), 'alarm_stopped': closed}


def split_args(argv):
    ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    ap.add_argument('--alarm-file', default=str(desk_alarm.DEFAULT_FILE))
    ap.add_argument('--no-alarm', action='store_true')
    return ap.parse_known_args(argv)


def start_alarm(bridge, path, play, log=print):
    """Alarmı köprüye bağla: ton ve söz bilgisayarın hoparlöründen (sayfa kapalı olsa da)."""
    def say(text):
        if bridge.speech is not None:
            play(bridge.speech(text))
    bridge.alarm = desk_alarm.DeskAlarm(path or None, ring=lambda level: play(desk_alarm.tone(level)), say=say, log=log)
    threading.Thread(target=bridge.alarm.run, args=(bridge.stop,), daemon=True).start()
    log(f'alarm açık: {len(bridge.alarm.table())} kurulu alarm')


def main(argv=None):
    own, rest = split_args(sys.argv[1:] if argv is None else argv)
    play = None if own.no_alarm else desk_alarm.player()
    if play is None and not own.no_alarm:
        base.say('alarm kapalı: ses çalıcı yok (pw-play, paplay ya da aplay)')

    class Started(DeskBridge):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            if play is not None:
                start_alarm(self, own.alarm_file, play, log=base.say)
    base.Bridge = Started
    return base.main(rest)


if __name__ == '__main__':
    sys.exit(main())
