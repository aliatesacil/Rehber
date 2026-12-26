"""scripts/firmware/iram_budget.py: boş IRAM eşiğin altına düşünce derleme durdurulur (örnek `size -A` çıktısıyla)."""
import importlib.util
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/firmware/iram_budget.py'
spec = importlib.util.spec_from_file_location('iram_budget', SCRIPT)
ib = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ib)


def size_output(vectors, text):
    """`xtensa-esp32-elf-size -A` biçiminde örnek (sayılar elle seçildi; gerçek derleme değildir)."""
    return f"""RehberPoc.ino.elf  :
section                     size         addr
.rtc.text                    124   1074528256
.iram0.vectors              1027   1074266112
.iram0.text                {text:>6}   1074267140
.dram0.data                18872   1073470304
.dram0.bss                 93568   1073489176
.flash.text              1754032   1074593824
Total                    2167012
""".replace('1027', str(vectors), 1)


class IramBudget(unittest.TestCase):
    def test_free_is_total_minus_vectors_and_text(self):
        # 9 Aralık mikrofonlu derleme: 700 B boş -> 131072 - 700 = 130372 B kullanılmış.
        text = size_output(1027, 130372 - 1027)
        self.assertEqual(ib.iram_free(ib.parse_size_output(text)), (700, 130372))
        self.assertTrue(ib.check(text, 512, 'mikrofonlu')['ok'])
        result = ib.check(size_output(1027, 130372 - 1027 + 300), 512)
        self.assertEqual((result['iram_free'], result['ok']), (400, False))

    def test_missing_sections_are_an_error_not_a_pass(self):
        with self.assertRaises(ib.BudgetError):
            ib.iram_free(ib.parse_size_output('section size addr\n.flash.text 100 0\n'))
        with self.assertRaises(ib.BudgetError):
            ib.iram_free({})

    def test_command_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok = Path(tmp) / 'ok.txt'
            ok.write_text(size_output(1027, 128945), encoding='utf-8')  # 1100 B boş
            r = subprocess.run([sys.executable, str(SCRIPT), '--size-output', str(ok), '--min-free', '512',
                                '--label', 'v82'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('"iram_free": 1100', r.stdout)
            r = subprocess.run([sys.executable, str(SCRIPT), '--size-output', str(ok), '--min-free', '2000'],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn('IRAM_ATTR', r.stderr)
            bad = Path(tmp) / 'bad.txt'
            bad.write_text('nothing here', encoding='utf-8')
            r = subprocess.run([sys.executable, str(SCRIPT), '--size-output', str(bad)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
        r = subprocess.run([sys.executable, str(SCRIPT), '--size-output', '-'], input=size_output(1027, 129000),
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_elf_without_a_size_tool_says_so(self):
        with patch.object(ib, 'find_size_tool', return_value=None), patch('sys.stderr', new_callable=io.StringIO) as err:
            self.assertEqual(ib.main(['--elf', '/nonexistent.elf']), 2)
        self.assertIn('bulunamadı', err.getvalue())


class NoTimeZoneCode(unittest.TestCase):
    """newlib'in yerel saat işlevleri klasik ESP32'de IRAM'e konur: üçü ~2,3 KB tutup mikrofonlu yapıyı sığdırmıyordu
    (21 Aralık 2026). check.sh derleme yapmaz; bu denetim o satırların geri gelmesini derlemeden yakalar."""
    PULLS_IN = r'\b(localtime(_r)?|mktime|strftime|strptime|tzset|getLocalTime|configTime|configTzTime)\s*\('

    def test_poc_sketch_stays_off_libc_local_time(self):
        for path in sorted((ROOT / 'firmware/esp32/RehberPoc').glob('*')) + sorted((ROOT / 'firmware/poc').glob('*.h')):
            if path.suffix not in ('.ino', '.cpp', '.h'):
                continue
            with self.subTest(path.name):
                code = re.sub(r'//[^\n]*', '', path.read_text(encoding='utf-8'))
                self.assertIsNone(re.search(self.PULLS_IN, code))


if __name__ == '__main__':
    unittest.main()
