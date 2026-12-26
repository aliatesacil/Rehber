"""The third independent review (22 Dec 2026): 2.101 new labels, questions and model sentences in red_team_third.tsv.

Unlike red_team_labels.tsv this table holds what the listener hears after the whole path, judged with the reviewer's own
rules (yargi.py): "right" is the printed meaning or, where the label is ambiguous, silence. A case that is not right carries
its class in the last column; it is a known limit (services/ocr/README.md) and may only get better.
"""
import collections
import datetime
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
import app  # noqa: E402
import scene  # noqa: E402
sys.path.append(str(ROOT / 'scripts' / 'hardware'))
import usb_read_bridge  # noqa: E402

TODAY = datetime.date(2026, 12, 22)
ASK = {'dosage': 'Dozu ne?', 'price': 'Fiyatı ne?', 'expiry': 'Son kullanma tarihi ne?'}
TABLE = Path(__file__).with_name('red_team_third.tsv')
RIGHT = 'doğru'
# The classes a known limit may have. "yanlış değer" is a value said for an ambiguous label, never a number that is not printed.
LIMITS = {'susuyor', 'yalnız güç', 'güç eksik', 'etiketi tanınmadı', 'eksik anlam', 'görünmedi', 'fazla sözcük', 'yanlış değer', 'söylendi'}
WARNED = re.compile(r'doğrulayamadım|okuyamadım|emin değil|belirsiz|net değil', re.I)
SILENT = re.compile('farklı çıktı|doğrulayamadım|görünmedi|okuyamadım|anlayamadım|yalnız toplam|başka uyarı', re.I)


def fold(text):
    return ' '.join(app._tr_lower(text or '').replace('ı', 'i').replace('i̇', 'i').replace('×', 'x').replace('μ', 'µ').split())


def solid(text):
    return re.sub(r'\s+', '', fold(text))


def rows():
    for line in TABLE.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            half, group, kind, text, expected, limit = (line.split('\t') + [''] * 6)[:6]
            yield half, group, kind, text.replace('\\n', '\n'), expected, limit


ENGINE = app.Engine(enable_cache=False)


def one_reading(kind, text):
    """The answer when both channels read the same."""
    qa = app.answer_question(text, ASK[kind], today=TODAY)
    value = qa['highlights'].get(kind)
    if value:
        qa = app.apply_offline_check(qa, kind, value, app.offline_agreement(kind, value, text, TODAY, first_text=text), 'yetiskin')
    return qa


def server(first, second, question):
    def rebuild(text, withheld=()):
        return app.answer_question(text, question, today=TODAY, withheld=withheld)
    qa = app.answer_question(first, question, today=TODAY)
    return ENGINE._offline_checked(qa, first, second, 'yetiskin', TODAY, rebuild=rebuild)['answer']


def bridge(first, second, question):
    """The same through the desk bridge, where Gemma's reading is the first one."""
    reader = usb_read_bridge.OllamaReader.__new__(usb_read_bridge.OllamaReader)
    for name, value in {'app': app, 'profile': 'yetiskin', 'mode': 'smart', 'question': '', 'filter_unsafe': scene.filter_unsafe_speech}.items():
        setattr(reader, name, value)
    out = reader._text_answer(first, second, {'code': 'ok'}, TODAY, question)
    out = out[0] if isinstance(out, tuple) else out
    return out if isinstance(out, str) else str(out.get('answer'))


def describe(label, sentence):
    """What /v1/describe says when the model says the sentence about a picture with this label."""
    checked = app.verify_critical_values([], label, app.extract_smart_highlights(label, today=TODAY), parse_date=app.parse_expiry_date)
    model = {'speech': sentence, 'hazards': [], 'visible_text': '', 'critical_values': [], 'confidence': 'high', 'retake_advice': 'none'}
    return app.compose_speech(model, checked, profile='yetiskin', format_expiry=lambda v: app._verified_expiry_phrase(v, 'yetiskin', TODAY),
                              parse_date=app.parse_expiry_date, label=app._medicine_label(label, '', 'yetiskin', TODAY) if label else None)['speech']


def judge_value(kind, expected, qa):
    value, answer = qa['highlights'].get(kind), qa['answer']
    warned = 'susuyor' if WARNED.search(answer) else 'etiketi tanınmadı' if 'etiketini tanıyamadım' in answer else 'görünmedi'
    if kind != 'dosage':
        if kind == 'price' and value and solid(value) not in solid(answer):
            value = None
        if value is None:
            return RIGHT if expected in ('', '?') else warned
        if expected in ('', '?'):
            return 'yanlış değer'
        same = scene.canon_amount(value) == scene.canon_amount(expected) if kind == 'price' else qa['highlights'].get('expiry_iso') == expected
        return RIGHT if same else 'YANLIŞ'
    strengths, usage, mark = [x.strip() for x in (expected + ' ; T' if expected.count(';') == 1 else expected).split(';')]
    unsaid = strengths in ('', '?')
    if value is None or solid(value) not in solid(answer):
        if warned == 'susuyor':
            return RIGHT if unsaid and (not usage or mark == 'b') else warned
        return RIGHT if unsaid and not usage else 'UYARISIZ' if usage and mark == 'T' and unsaid else warned if not unsaid else RIGHT
    rest, missing = solid(value), []
    for strength in filter(None, map(solid, strengths.split('|'))):
        if strength in rest:
            rest = rest.replace(strength, '', 1)
        elif strength != '?':
            missing.append(strength)
    rest = rest.strip(',/+.')
    usage = [re.sub('[,;]', '', solid(x)) for x in usage.split('|') if x]
    if strengths == '?' or rest and not usage:
        return 'fazla sözcük' if strengths != '?' or not re.search(r'\d', rest) else 'yanlış değer'
    if usage and rest:
        if any(x not in re.sub('[,;]', '', solid(value)) for x in usage):
            return 'eksik anlam' if 'başka uyarı' not in answer else 'yalnız güç'
        return 'güç eksik' if missing else RIGHT
    if usage:
        return 'yalnız güç' if warned == 'susuyor' or 'başka uyarı' in answer else 'UYARISIZ' if mark == 'T' else 'güç eksik'
    return 'güç eksik' if missing and mark != 'b' else RIGHT


def verdict(group, kind, text, expected):
    """RIGHT, a known limit's class, or a class in capitals that no case may have."""
    name = group.split('/')[0]
    if name in ('cekirdek', 'turetme'):
        if 'aksansiz-dosage' in group:
            expected = expected.translate(str.maketrans('çğıöşüÇĞİÖŞÜ', 'cgiosuCGIOSU'))
        return judge_value(kind, expected, one_reading(kind, text))
    if name == 'satir-bolunmesi':
        qa = one_reading('dosage', text)
        value = re.sub('[,.]', '', solid(qa['highlights'].get('dosage')))
        if re.sub('[,.]', '', solid(text.split('\n', 1)[1])) in value:
            return RIGHT
        return 'yalnız güç' if WARNED.search(qa['answer']) or 'başka uyarı' in qa['answer'] else 'UYARISIZ' if value == '10mg' else 'eksik anlam'
    if name == 'guven':
        heard = text.rstrip('.') in describe('', text)
        return RIGHT if heard == ('/iyi' in group) else 'söylendi' if heard else 'susuyor'
    if name == 'model-kullanim-iddiasi':
        label, sentence = text.split(' | model: ')
        heard = fold(sentence).rstrip('.') in fold(describe(label, sentence))
        return RIGHT if heard == (expected == 'söylenebilir') else 'KULLANIM İDDİASI' if heard else 'susuyor'
    if name in ('iki-kanal', 'tek-sozcuk'):
        first, second = text.split(' ≠ ', 1)
        single = name == 'tek-sozcuk'
        words = [set(fold(x).split()) for x in (first, second)]
        only = [w.strip('.,()') for w in words[0] ^ words[1] if w.strip('.,()')]
        for speak in (server, bridge):
            for a, b in ((first, second), (second, first))[:2 if single else 1]:
                answer = speak(a, b, ASK['dosage'] if single else kind)
                if not SILENT.search(answer) and (any(re.search(r'(?<![\w.,-])' + re.escape(w) + r'(?!\w)', fold(answer)) for w in only)
                                                  or not single and re.search(r'\d', answer.split(': ', 1)[-1])):
                    return 'söylendi'
        return RIGHT
    answer = server(text, text, kind)
    if name == 'niyet':
        return RIGHT if 'Günde 3 kez 5 ml' in answer else 'YANLIŞ NİYET'
    amount = re.search(r'\d+(?:,\d\d)?(?= TL)', answer)      # urun-adiyla-fiyat
    if (amount and amount.group(0) == expected) or not amount and not expected:
        return RIGHT
    return 'YANLIŞ' if amount and 'toplam' not in answer.lower() else 'susuyor'


class ThirdReviewTable(unittest.TestCase):
    def test_every_case_is_right_or_a_known_limit(self):
        counts = collections.Counter()
        for half, group, kind, text, expected, limit in rows():
            result = verdict(group, kind, text, expected)
            counts[result] += 1
            with self.subTest(group=group, text=text, expected=expected):
                self.assertIn(limit, LIMITS | {''})
                self.assertIn(result, (RIGHT, limit))
        self.assertEqual(sum(counts.values()), 2101)
        self.assertFalse([name for name in counts if name.isupper()], counts)

    def test_no_number_is_said_that_is_not_printed(self):
        """Also in the known limits: whatever is said about a value is made of numbers that stand on the label."""
        for half, group, kind, text, expected, limit in rows():
            if group.split('/')[0] not in ('cekirdek', 'turetme', 'satir-bolunmesi') or kind == 'expiry':
                continue
            value = one_reading('dosage' if kind not in ASK else kind, text)['highlights'].get('dosage' if kind not in ASK else kind) or ''
            with self.subTest(text=text, value=value):
                self.assertLessEqual(set(re.findall(r'\d+', value)), set(re.findall(r'\d+', text)))


if __name__ == '__main__':
    unittest.main()
