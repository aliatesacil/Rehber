"""The Rev A firmware limits must follow the voltage budget: whoever changes one is told about the other."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
sys.dont_write_bytecode = True
import v84_electronics_budget as budget  # noqa: E402

HEADER = (ROOT / 'firmware' / 'system' / 'RevAPower.h').read_text(encoding='utf-8')


def constant(name):
    return int(re.search(rf'\b{name} = (\d+)', HEADER).group(1)) / 1000


class PowerRulesTest(unittest.TestCase):
    def needed(self, rail_ma, direct_ma, cell_ohm):
        """Resting-cell voltage that leaves the processor its minimum, from the budget's own drop()."""
        real = budget.peak_events
        budget.peak_events = lambda: {'x': (rail_ma, direct_ma)}
        try:
            return budget.PEAK['islemci_en_az_v'][0] + budget.drop('x', cell_ohm)
        finally:
            budget.peak_events = real

    def test_the_reading_limit_is_the_budgets(self):
        self.assertAlmostEqual(constant('kReadMv'), budget.RULES['pil_v'], places=3)

    def test_the_sos_warning_covers_the_radio_alone(self):
        rail = budget.peak_events()['A: Wi-Fi + titreşim'][0]
        self.assertGreaterEqual(constant('kSosMv'), self.needed(rail, 0, budget.RULES['hucre_ohm']))
        self.assertLessEqual(constant('kSosMv'), constant('kReadMv'))

    def test_a_weak_cell_can_still_speak_with_the_radio_off(self):
        speaker = budget.peak_events()['A: Wi-Fi + hoparlör azami'][1]
        cold = max(budget.PEAK['hucre_ohm'][0])
        self.assertGreaterEqual(constant('kLocalMv'), self.needed(255, speaker, cold))   # 250 mA processor + 5 mA rail


    def test_the_camera_waits_are_the_hardware_notes(self):
        """The RESET resistor and capacitor set these; a part change that moves them must reach the firmware."""
        note = (ROOT / 'hardware' / 'v12-hissedilmez' / 'README.md').read_text(encoding='utf-8')
        rules = note[note.index('**Kamerayı açma:**'):note.index('**Bacak haritası:**')]
        down, up, sccb, off = (int(re.search(p, rules).group(1)) for p in (
            r'en az (\d+) ms sonra `CAM_PWDN` = 1', r'en az (\d+) ms sonra `CAM_PWDN` = 0', r'en az (\d+) ms sonra ilk SCCB',
            r'Yeniden açmadan önce en az (\d+) ms'))
        for name, ms in (('kCamDownMs', down), ('kCamUpMs', up), ('kCamSccbMs', sccb), ('kCamOffMs', off)):
            self.assertEqual(round(constant(name) * 1000), ms, name)


if __name__ == '__main__':
    unittest.main()
