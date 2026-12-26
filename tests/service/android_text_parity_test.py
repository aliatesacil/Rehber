"""The phone (SmartTextAnalyzer.java, LabelValues.java, OcrNumberRepair.java, TrSpeechNormalizer.java, EmergencyWords.java) and the server
must read a label, say it, and hear a call for help the same way.

Both sides are checked against the tables in apps/android/app/src/test/resources: here the server's functions, in
TextParityTest.java, TrSpeechNormalizerTest.java and EmergencyWordsTest.java the phone's. A row marked `android` is something only the phone
does; when the server learns it too, mark it `both` (test_rows_the_server_has_learnt says which).

The spoken column of tr_speech_golden.tsv is never written by hand: after a change in tr_speech.py run
    .tools/placement-python/bin/python tests/service/android_text_parity_test.py --write
and then the Android tests; it keeps the table's texts and adds every text of tr_speech_test.py. The same command writes
emergency_golden.tsv (the sentences of agent_emergency_test.py) and EmergencyPatterns.java (the patterns of agent.py), so
a change in the server's emergency words fails here until it is run. LabelPatterns.java (label_values.py) and
label_golden.tsv (red_team_labels.tsv) are written the same way, and emergency_talks.tsv (the conversations). A change in the
body of a server function is ported by hand: test_the_bodies_are_ported fails until the Java class carries the new mark, which
--write never touches.
"""
import ast
import datetime
import hashlib
import inspect
import re
import textwrap
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services/ocr'), str(Path(__file__).resolve().parent)]
import agent  # noqa: E402
import agent_emergency_test as emergency_test  # noqa: E402
import app  # noqa: E402
import dialogue  # noqa: E402
import label_values  # noqa: E402
import red_team_labels_test  # noqa: E402
import tr_speech  # noqa: E402
import tr_speech_test  # noqa: E402
from app import extract_smart_highlights  # noqa: E402
from scene import normalize_ocr_numbers  # noqa: E402

TABLES = ROOT / 'apps/android/app/src/test/resources'
TODAY = datetime.date(2026, 12, 5)


def rows(name):
    for line in (TABLES / name).read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.startswith('#'):
            yield [c.replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\') for c in line.split('\t')]


def server_reading(label):
    found = extract_smart_highlights(normalize_ocr_numbers(label), today=TODAY)
    groups = set(found.get('allergens') or []) - {'şeker'}   # sugar is not one of the 14 allergens; the phone skips it
    return [found.get('expiry_iso') or '-', (found.get('price') or '-').replace(' TL', ''), found.get('dosage') or '-',
            ','.join(sorted(groups)) or '-', re.sub(r'\D', '', found.get('phone') or '') or '-']


SPEECH = 'tr_speech_golden.tsv'
SPEECH_HEADER = (
    '# Generated from services/ocr/tr_speech.py normalize() (Python): tests/service/android_text_parity_test.py --write\n'
    '# Columns: written<TAB>spoken. \\n, \\t and \\\\ are escaped.\n')


def speech_texts():
    """The table's own texts, then every other text that tr_speech_test.py's Normalize cases give to normalize()."""
    texts = dict.fromkeys(written for written, _ in rows(SPEECH))
    real = tr_speech.normalize

    def record(text):
        if text:
            texts[text] = None
        return real(text)
    with mock.patch.object(tr_speech, 'normalize', record):
        unittest.defaultTestLoader.loadTestsFromTestCase(tr_speech_test.Normalize).run(unittest.TestResult())
    return list(texts)


def cell(text):
    return text.replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')


def speech_table():
    return SPEECH_HEADER + ''.join(f'{cell(text)}\t{cell(tr_speech.normalize(text))}\n' for text in speech_texts())


EMERGENCY = 'emergency_golden.tsv'
EMERGENCY_HEADER = (
    '# Generated from services/ocr/agent.py and tests/service/agent_emergency_test.py:\n'
    '# tests/service/android_text_parity_test.py --write\n'
    '# Columns: said<TAB>emergency()<TAB>sos_answer()<TAB>what the wristband does (its test table; tehlike: the countdown or the\n'
    '# question)<TAB>which of called_back(), only_filler(), vague_yes() and _in_distress() say yes. - is none.\n')
FLAGS = ('called_back', 'only_filler', 'vague_yes', '_in_distress')


def emergency_table():
    does = {text: want for name in ('CASES', 'REVERSE', 'SECOND', 'MEASURED', 'DECIDED', 'SECOND_REVERSE')
            for want, texts in getattr(emergency_test, name).items() for text in texts.split('|')}
    does.update(dict.fromkeys(emergency_test.OWN_DANGERS, 'tehlike'), **dict.fromkeys(emergency_test.OWN_HARMLESS, 'hiçbiri'))
    steps = [step.partition('@')[0] for talk, _ in emergency_test.TALKS for step in talk.split('>') if step[0] != '+']
    said = dict.fromkeys([*does, *emergency_test.YES, *emergency_test.NO, *emergency_test.RECALL, *steps,
                          *emergency_test.SelfHarmTest.SAID, 'hayır yardım edin', 'iptal etme', 'vazgeçmedim',
                          'evet istemiyorum', 'şey bir dakika', 'kapının önünde', 'Hı?', 'yangın varmı', 'yardım çağırırmısın'])
    return EMERGENCY_HEADER + ''.join(
        '\t'.join((cell(text), agent.emergency(text) or '-', agent.sos_answer(text) or '-', does.get(text, '-'),
                   ','.join(name.strip('_') for name in FLAGS if getattr(agent, name)(text)) or '-')) + '\n'
        for text in said)


TALKS = 'emergency_talks.tsv'
TALKS_HEADER = (
    '# Generated from TALKS of tests/service/agent_emergency_test.py: tests/service/android_text_parity_test.py --write\n'
    '# Columns: what is said, step by step (+50: that many seconds pass; @-0.9: how sure Whisper was)<TAB>what the wristband\n'
    '# may do at the last step.\n')


def talks_table():
    return TALKS_HEADER + ''.join(f'{cell(steps)}\t{cell(want)}\n' for steps, want in emergency_test.TALKS)


MAIN = ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik'
EMERGENCY_NAMES = (   # patterns of agent.py
    '_MENTION_RE', '_LONG_VOWEL_RE', '_REFUSED_HELP_RE', '_REFUSED_HERE_RE', '_IM_FINE_RE', '_SELF_HARM_RE', '_NOT_SELF_HARM_RE',
    '_OTHER_HARM_RE', '_STORY_RE', '_ABOUT_CALL_RE', '_NOT_SOS_RE', '_FELL_RE', '_FELL_IDIOM_RE', '_LOVED_RE', '_FELL_ASK_RE',
    '_FELL_WHY_RE', '_LONG_AGO_RE', '_EARLIER_RE', '_CALL_FOR_HELP_RE', '_TELL_MINE_RE', '_TELL_ONE_RE', '_CANNOT_RISE_RE',
    '_CANNOT_RISE_ASK_RE', '_FAINTING_RE', '_ADORE_RE', '_ADORE_ASK_RE', '_HELP_WITH_RE', '_SOS_WORD_RE', '_SOS_BARE_RE',
    '_DANGER_REPORT_RES', '_HURT_REPORT_RES', '_PLANNED_RE', '_NOT_DYING_RE', '_UNSAID_RE', '_CRY_RE', '_DANGER_CALL_RE',
    '_SHOULD_I_RE', '_YES_WORD_RE', '_HURRY_RE', '_MI_RE', '_HELP_MENU_RE', '_SOS_AGAIN_RE', '_DISTRESS_RE', '_YARDIM_RE',
    '_CALL_RE', '_CALL_ORDER_RE', '_STOP_RE', '_STOP_INTERJECTION_RE', '_CALLED_BACK_RE', '_STILL_CALLING_RE', '_SELF_HARM_SIGN_RE',
    '_CALL_NAMED_RE', '_POLITE_CALL_RE', '_FELL_INTO_RE', '_ON_MY_FEET_RE', '_WEEKS_AGO_RE', '_STILL_RE', '_IT_PASSED_RE', '_THING_TROUBLE_RE',
    '_VITAL_RE', '_DANGER_SIGN_RES', '_HURT_SIGN_RES', '_TORN_TAIL_RE', '_TORN_WORD_RE', '_GLUED_RE', '_NOT_CORE_RE', '_TASK_HELP_RE',
    '_BODY_TASK_RE', '_DANGER_WORD_RE', '_HARMLESS_ROOT_RE', '_HELPED_RE', '_TASK_RE', '_WHAT_NOW_RE', '_IF_IT_HAPPENS_RE',
    '_GENERAL_QUESTION_RE', '_POSSIBLE_RE', '_WH_RE')
EMERGENCY_RAW_NAMES = ('_DYING_RE', '_SOS_LOUD_RE')      # they read the text as it is, not folded
WORD_NAMES = ('_REFUSED_ALONE', '_REFUSAL_FILLER', '_SOFT_YES', '_ANSWER_NOISE', '_VAGUE_YES', '_CORE_CALLS')
# What the Java classes port by hand.
PORTED = {
    'EmergencyWords.java': (agent, (
        '_urgent_fold', '_urgent_kind', '_danger_reported', 'emergency', 'sos_answer', 'only_filler', 'vague_yes', 'called_back',
        '_core_call', '_mended', '_one_slip', '_in_distress', '_distress_help', 'strip_mentions', 'command_fold', 'repair_spacing')),
    'LabelValues.java': (label_values, tuple(name for name, value in vars(label_values).items()
                                             if inspect.isfunction(inspect.unwrap(value)) and value.__module__ == 'label_values')),
}
PORTED_ELSEWHERE = {'_SPOKEN_ENDINGS', '_HURRY',      # fields of their own; the rest EmergencyWords.java writes itself
                    '_TORN_PARTICLE_RE', '_JOINED_PARTICLE_RE', '_SPLIT_REMIND_RE', '_JOINED_VAR_RE', '_JOINED_COMMANDS', '_DECORATION_RE',
                    '_MISWRITTEN',      # battery, QR code, volume and reminder words: no emergency pattern reads them
                    '_REMIND_VERB_RE'}  # only undoes a reminder match in sos_answer; the phone has no reminder rule there
LABEL_TEXTS = ('NUMBER', '_UNIT', '_FORM', '_COUNT', '_SUBSTANCE', '_LIRA', '_SUPER')      # parts of patterns built in functions
EXPIRY_NAMES = (      # patterns of app.py; they read the text as it is, not folded
    '_EXPIRY_RE', '_PRODUCTION_BEFORE_RE', '_PRODUCTION_AFTER_RE', '_EXPIRY_THEN_PRODUCTION_RE', '_DATE_BEFORE_RE', '_NEXT_DATE_RE',
    '_ANY_DATE_RE', '_DATE_GOES_ON_RE', '_EXPIRY_NO_DATE_RE', '_EXPIRY_LABEL_RE', '_PRODUCTION_WORD_RE', '_STREET_RE',
    '_OWN_DATE_LABEL_RE', '_ENGLISH_LABEL_RE', '_ANY_DATE_FORM_RE', '_KNOWN_DATE_RE')
EDGE = '\0'      # stands for \\b, which the JVM and ICU read differently next to a letter that is not ASCII


def java_string(text):
    """A Java string literal, broken into lines of at most 100 columns."""
    out, line = [], ''
    for char in text:
        if char == EDGE:
            out += [f'"{line}"', 'EDGE'] if line else ['EDGE']
            line = ''
            continue
        piece = {'\\': '\\\\', '"': '\\"'}.get(char, char)
        if len(line) + len(piece) > 85:
            out.append(f'"{line}"')
            line = ''
        line += piece
    return '\n          + '.join([*out, f'"{line}"'] if line or not out else out)


def java_regex(pattern, edge=r'\b'):
    """The pattern in the dialect that the JVM of the tests and the ICU of a phone read the same way as Python."""
    for python, java in ((r'[^\W\d_]', r'[\p{L}\p{No}]'), (r'[^\W_]', r'[\p{L}\p{N}]'), (r'\Z', r'\z')):
        pattern = pattern.replace(python, java)
    pattern = re.sub(r'\(\?P<(\w+)>', lambda m: '(?<' + m.group(1).replace('_', '') + '>', pattern)
    out, in_class, i = '', False, 0
    while i < len(pattern):
        pair = pattern[i:i + 2]
        if pair[0] == '\\':
            word, other = (r'\p{L}\p{N}_', None) if in_class else (r'[\p{L}\p{N}_]', r'[^\p{L}\p{N}_]')
            assert not (in_class and pair == r'\W'), pattern
            out += {r'\w': word, r'\W': other, r'\b': edge}.get(pair, pair)
            i += 2
            continue
        in_class = pair[0] == '[' or in_class and pair[0] != ']'
        out += pair[0]
        i += 1
    return out


def java_field(name, value, edge=r'\b'):
    if isinstance(value, str):
        return f'  static final String {name.strip("_")}_TEXT =\n      {java_string(java_regex(value, edge))};\n'
    name = re.sub(r'_RES?$', '', name.strip('_'))
    compiled = [('OcrNumberRepair.turkish' if p.flags & re.IGNORECASE else 'Pattern.compile')
                + f'(\n          {java_string(java_regex(p.pattern, edge))})' for p in ([value] if isinstance(value, re.Pattern) else value)]
    if isinstance(value, re.Pattern):
        return f'  static final Pattern {name} =\n      {compiled[0]};\n'
    each = ',\n      '.join(compiled)
    return f'  static final Pattern[] {name} = {{\n      {each}\n  }};\n'


def java_class(name, imports, about, fields, end=''):
    return ('package org.rehber.bileklik;\n\n' + ''.join(f'import {i};\n' for i in imports) + f'\n/**\n * {about}\n *\n'
            ' * <p>GENERATED, do not edit: {@code tests/service/android_text_parity_test.py --write}. The\n'
            ' * comments and the reasons are in the Python file.\n */\n'
            f'final class {name} {{\n' + '\n'.join(fields) + f'\n{end}  private {name}() {{}}\n}}\n')


EDGE_FIELD = ('  /** Python\'s "\\\\b": the engines differ on letters that are not ASCII. */\n  private static final String EDGE =\n'
              '      "(?:(?<=[\\\\p{L}\\\\p{N}_])(?![\\\\p{L}\\\\p{N}_])"\n'
              '          + "|(?<![\\\\p{L}\\\\p{N}_])(?=[\\\\p{L}\\\\p{N}_]))";\n')


def emergency_patterns():
    fields = [EDGE_FIELD]
    for name in EMERGENCY_NAMES:
        value = getattr(agent, name)
        # "any of these patterns is found" is one pattern with | between them
        fields.append(java_field(name, value if isinstance(value, re.Pattern) else re.compile('|'.join(p.pattern for p in value))))
    fields += [java_field(name, getattr(agent, name), EDGE) for name in EMERGENCY_RAW_NAMES]
    fields.append(java_field('_SPOKEN_ENDINGS', [pattern for pattern, _ in agent._SPOKEN_ENDINGS]))
    fields.append('  /** What stands for each of the SPOKEN_ENDINGS. */\n  static final String[] WRITTEN_ENDINGS = {\n      '
                  + ', '.join(f'"{written}"' for _, written in agent._SPOKEN_ENDINGS) + '\n  };\n')
    fields.append(java_field('HURRY_WORDS', re.compile(r'\b' + agent._HURRY + r'\b')))
    fields.append(java_field('HELP_TOPIC', re.compile('|'.join(p.pattern for _, p in dialogue._TOPIC_RES))))
    for name in WORD_NAMES:
        fields.append(f'  static final Set<String> {name.strip("_")} =\n      words(\n'
                      f'          {java_string(" ".join(sorted(getattr(agent, name))))});\n')
    return java_class('EmergencyPatterns', ('java.util.Arrays', 'java.util.HashSet', 'java.util.Set', 'java.util.regex.Pattern'),
                      'The emergency words of services/ocr/agent.py, for {@link EmergencyWords}.', fields,
                      '  private static Set<String> words(String list) {\n    return new HashSet<>(Arrays.asList(list.split(" ")));\n  }\n\n')


def label_patterns():
    fields = [EDGE_FIELD]
    fields += [java_field(name, getattr(label_values, name), EDGE) for name in LABEL_TEXTS]
    fields += [f'  static final int {name} = {value};\n' for name, value in vars(label_values).items() if name.startswith('MAX_')]
    fields += [java_field(name, value, EDGE) for name, value in vars(label_values).items()
               if isinstance(value, re.Pattern) or isinstance(value, tuple) and value and all(isinstance(p, re.Pattern) for p in value)]
    fields.append(java_field('_FINAL_LABELS', [p for _, p in label_values._FINAL_LABELS], EDGE))
    fields.append('  /** The rank of each FINAL_LABELS pattern. */\n  static final int[] FINAL_RANKS = {'
                  + ', '.join(str(rank) for rank, _ in label_values._FINAL_LABELS) + '};\n')
    fields += [java_field(name, getattr(app, name), EDGE) for name in EXPIRY_NAMES]
    fields.append(java_field('DOSE_QUESTION', next(p for intent, p in app._INTENT_RULES if intent == 'dosage' and 'eyim' in p.pattern), EDGE))
    return java_class('LabelPatterns', ('java.util.regex.Pattern',),
                      'The patterns of services/ocr/label_values.py and of the expiry date in app.py, for\n * {@link LabelValues}.', fields)


LABELS = 'label_golden.tsv'
LABELS_HEADER = (
    '# Generated from red_team_labels.tsv with the server of services/ocr: tests/service/android_text_parity_test.py --write\n'
    '# Columns: label<TAB>expiry<TAB>price<TAB>dosage<TAB>seen but not said. - is none.\n')


def label_table():
    out = [LABELS_HEADER]
    for label in dict.fromkeys(text for _, _, text, _, _ in red_team_labels_test.rows()):
        found = extract_smart_highlights(normalize_ocr_numbers(label), today=TODAY)
        out.append('\t'.join((cell(label), found.get('expiry_iso') or '-', found.get('price') or '-', found.get('dosage') or '-',
                              ','.join(sorted(found.get('unsure', ()))) or '-')) + '\n')
    return ''.join(out)


GENERATED = {      # file: what --write puts into it
    TABLES / SPEECH: speech_table,
    TABLES / EMERGENCY: emergency_table,
    TABLES / TALKS: talks_table,
    TABLES / LABELS: label_table,
    MAIN / 'EmergencyPatterns.java': emergency_patterns,
    MAIN / 'LabelPatterns.java': label_patterns,
}


def body_mark(module, names):
    """Changes with the code of these functions, not with their comments."""
    out = []
    for name in names:
        tree = ast.parse(textwrap.dedent(inspect.getsource(getattr(module, name))))
        body = tree.body[0].body
        if len(body) > 1 and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            del body[0]
        out.append(ast.unparse(tree))
    return hashlib.sha256('\n'.join(out).encode()).hexdigest()[:12]


def names_in(code):
    yield from code.co_names
    for const in code.co_consts:
        if inspect.iscode(const):
            yield from names_in(const)


class AndroidTextParityTest(unittest.TestCase):
    def test_the_bodies_are_ported(self):
        for java, (module, names) in PORTED.items():
            mark = 'bodies ' + body_mark(module, names)
            with self.subTest(file=java):
                self.assertTrue(mark in (MAIN / java).read_text(encoding='utf-8'),
                                f'{java}: a function of {module.__name__}.py changed; port it by hand, run the Android tests, then write "{mark}"')

    def test_every_emergency_pattern_is_written(self):
        used = {name for function in PORTED['EmergencyWords.java'][1] for name in names_in(getattr(agent, function).__code__)
                if isinstance(getattr(agent, name, None), (re.Pattern, tuple, set, list, dict, str))}
        self.assertEqual(used - {*EMERGENCY_NAMES, *EMERGENCY_RAW_NAMES, *WORD_NAMES} - PORTED_ELSEWHERE, set())

    def test_generated_files(self):
        self.assertGreater(len(list(rows(SPEECH))), 400)
        self.assertGreater(len(list(rows(EMERGENCY))), 350)
        self.assertGreater(len(list(rows(LABELS))), 340)
        for path, make in GENERATED.items():
            with self.subTest(file=path.name):
                self.assertTrue(path.read_text(encoding='utf-8') == make(),
                                f'{path.name}: the server or its test changed; run this file with --write, then the Android tests')

    def test_number_repair(self):
        table = list(rows('ocr_number_repair_golden.tsv'))
        self.assertGreater(len(table), 200)
        for read, repaired in table:
            with self.subTest(read=read):
                self.assertEqual(normalize_ocr_numbers(read), repaired)

    def test_labels(self):
        table = list(rows('smart_text_golden.tsv'))
        self.assertGreater(len(table), 70)
        for who, label, *expected in table:
            self.assertIn(who, ('both', 'android'))
            if who == 'both':
                with self.subTest(label=label):
                    self.assertEqual(server_reading(label), expected)

    def test_rows_the_server_has_learnt(self):
        learnt = [label for who, label, *expected in rows('smart_text_golden.tsv')
                  if who == 'android' and server_reading(label) == expected]
        if learnt:
            print(f'\nsmart_text_golden.tsv: {len(learnt)} "android" rows now hold on the server too; mark them '
                  f'"both": {learnt}')


class NamedAfterACallTest(unittest.TestCase):
    def test_the_phone_and_the_agent_know_the_same_names(self):
        """"Acil yardım menüsünü aç" is no call on either side: the patterns of VoiceCommandParser.java are those of agent.py."""
        source = (MAIN / 'VoiceCommandParser.java').read_text(encoding='utf-8')
        call = re.search(r'String CALL_NAME = "([^"]+)"', source)[1]
        theirs = []
        for name, kind in (('DRILL', 'drill'), ('CONTACTS', 'contacts'), ('ADD_CONTACT', 'contacts'), ('PAGE', 'page'), ('WRITING', 'writing')):
            args = re.search(rf'Pattern {name} =\s*named\((.*?),\s*(true|false)\);', source, re.DOTALL)
            words = ['']
            for text, token in re.findall(r'"((?:[^"\\]|\\.)*)"|(CALL_NAME|,)', args[1]):
                if token == ',':
                    words.append('')
                else:
                    words[-1] += call if token else text.replace('\\\\', '\\')
            theirs.append((kind, agent._named(*words, alone=args[2] == 'true').pattern))
        self.assertEqual(theirs, [(kind, pattern.pattern) for kind, pattern in agent._AFTER_A_CALL])


if __name__ == '__main__':
    if sys.argv[1:] == ['--write']:
        for path, make in GENERATED.items():
            path.write_text(make(), encoding='utf-8')
    else:
        unittest.main()
