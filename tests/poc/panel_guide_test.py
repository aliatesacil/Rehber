"""Panel rehberi (services/ocr/panel_guide.py): sözden hedef, kutulardan yön, iki karede aynı çıkınca söz.

Kutular 16 Ara 2026'da gerçek Gemma 4 E4B'nin çizilmiş tuş takımında verdiği sayılardır (yeniden ölçüm değil)."""
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))
import panel_guide as pg  # noqa: E402

# 16 Dec 2026, gemma4:e4b-it-q4_K_M on a drawn 3x4 keypad (probe in the session that built this feature):
GEMMA_3 = [100, 625, 300, 765]          # truth [125, 608, 281, 748]
GEMMA_FINGER_ON_IPTAL = [795, 300, 995, 385]   # finger from below on İPTAL (tip at y 796, x 328)
GEMMA_FINGER_ON_5 = [395, 465, 999, 533]
GEMMA_TAMAM = [727, 600, 887, 753]
GEMMA_FAKE_FINGER = [400, 497, 445, 537]   # no finger in the photo: Gemma drew one inside the "5" button


def reply(panel=True, target=None, label='', finger=None, note=''):
    return json.dumps({'panel': panel, 'target_seen': target is not None, 'target_label': label,
                       'target_box': target or [0, 0, 0, 0], 'finger_seen': finger is not None,
                       'finger_box': finger or [0, 0, 0, 0], 'note': note})


class ParseGoalTest(unittest.TestCase):
    def test_what_people_say(self):
        cases = {
            "Asansörde 3'e basmama yardım et.": '3',
            "TAMAM'a basmama yardım et": 'TAMAM',
            'Mikrodalgada başlat düğmesini bul': 'başlat',
            '3. kat düğmesine bas': '3. kat',
            'Panel rehberi: iptal': 'iptal',
            "Sıfır tuşunu bul": 'Sıfır',
            "Zemin kata basmak istiyorum": 'Zemin kat',
        }
        for text, want in cases.items():
            self.assertEqual(pg.parse_goal(text), want, text)

    def test_not_a_panel_request(self):
        for text in ('Bunu oku', 'Bu ne renk?', 'Başlat', 'Basmama yardım et', 'Saat kaç?', "Kaydet'e tıkla", '',
                     'Panel rehberi', 'Panel rehberini aç', 'Panelde ne yazıyor?', 'Neye basmam lazım?',
                     'Hangi tuşa basmam gerek?'):
            self.assertIsNone(pg.parse_goal(text), text)


class GeometryTest(unittest.TestCase):
    def test_fingertip_is_the_end_away_from_the_wrist(self):
        self.assertEqual(pg.finger_tip(tuple(GEMMA_FINGER_ON_IPTAL)), (795, 342.5))
        self.assertEqual(pg.finger_tip((400, 0, 460, 300)), (430.0, 300))      # from the left
        self.assertEqual(pg.finger_tip((400, 700, 460, 1000)), (430.0, 700))   # from the right
        self.assertEqual(pg.finger_tip((0, 480, 300, 520)), (300, 500.0))      # from above

    def test_a_floating_or_tiny_finger_is_not_a_finger(self):
        self.assertIsNone(pg.finger_tip(tuple(GEMMA_FAKE_FINGER)))
        self.assertIsNone(pg.finger_tip((300, 300, 700, 700)))   # big but touching no edge
        self.assertIsNone(pg.finger_tip((960, 500, 1000, 540)))  # a speck at the edge

    def test_direction_from_the_real_boxes(self):
        tip = pg.finger_tip(tuple(GEMMA_FINGER_ON_IPTAL))
        self.assertEqual(pg.guide(tuple(GEMMA_3), tip), ('move', 'yukarı ve sağa'))
        tip5 = pg.finger_tip(tuple(GEMMA_FINGER_ON_5))
        self.assertEqual(pg.guide(tuple(GEMMA_TAMAM), tip5), ('move', 'aşağı ve sağa'))

    def test_near_says_biraz_and_on_target(self):
        target = (400, 400, 500, 500)
        self.assertEqual(pg.guide(target, (450, 450)), ('on', ''))
        self.assertEqual(pg.guide(target, (510, 450)), ('move', 'biraz yukarı'))   # just below: not yet on it
        self.assertEqual(pg.guide(target, (560, 450)), ('move', 'biraz yukarı'))
        self.assertEqual(pg.guide(target, (450, 300)), ('move', 'biraz sağa'))
        self.assertEqual(pg.guide(target, (900, 450)), ('move', 'yukarı'))

    def test_where_in_the_picture(self):
        self.assertEqual(pg.where_in_frame((100, 650, 300, 760)), 'sağ üst tarafında')
        self.assertEqual(pg.where_in_frame((400, 400, 600, 600)), 'ortasında')
        self.assertEqual(pg.where_in_frame((700, 100, 900, 300)), 'sol alt tarafında')


class PanelModeTest(unittest.TestCase):
    def test_prompt(self):
        m = pg.PanelMode('3', instructions='\nprefs')
        prompt, schema, tokens = m.request()
        self.assertIn('wants to press "3"', prompt)
        self.assertIn('Never invent a button', prompt)
        self.assertTrue(prompt.endswith('\nprefs'))
        self.assertIn('finger_box', schema['required'])
        self.assertTrue(m.wants(False, False, 0.0))

    def test_whole_walk_to_the_button(self):
        m = pg.PanelMode('3')
        say = lambda raw, t: [e['text'] for e in m.react(raw, t)]  # noqa: E731
        self.assertEqual(say(reply(panel=False), 0.0), ['Panel görmüyorum. Kamerayı düğmelere doğru tut.'])
        self.assertEqual(say(reply(panel=False), 1.0), [])     # not again at once
        self.assertEqual(say(reply(note='1, 2, 4 ve 5 var'), 2.0),
                         ['3 düğmesini göremiyorum. 1, 2, 4 ve 5 var Kamerayı biraz uzaklaştır.'])
        self.assertEqual(say(reply(target=GEMMA_3, label='3'), 3.0),
                         ['3 düğmesi görüntünün sağ üst tarafında. Parmağını panele koy.'])
        self.assertEqual(say(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 4.0), [])
        self.assertEqual(say(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 5.0),
                         ['Yukarı ve sağa kaydır.'])
        self.assertEqual(say(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 6.0), [])   # same, soon
        on_3 = [180, 660, 1000, 720]   # tip at y 180, x 690: inside the "3"
        self.assertEqual(say(reply(target=GEMMA_3, label='3', finger=on_3), 7.0), [])   # first time: wait
        evs = m.react(reply(target=GEMMA_3, label='3', finger=on_3), 8.0)
        self.assertEqual([(e['text'], e['urgent'], e['done']) for e in evs],
                         [('Parmağın 3 üzerinde. Şimdi bas.', True, True)])

    def test_first_finger_frame_says_it_sees_the_button(self):
        m = pg.PanelMode('3')
        evs = m.react(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 0.0)
        self.assertEqual(evs[0]['text'], '3 düğmesini görüyorum. Parmağını tut, yönü söyleyeceğim.')

    def test_disagreeing_frames_say_nothing(self):
        m = pg.PanelMode('3')
        m.react(reply(target=GEMMA_3, finger=GEMMA_FINGER_ON_IPTAL), 0.0)
        self.assertEqual(m.react(reply(target=GEMMA_3, finger=[380, 850, 470, 1000]), 1.0), [])   # from the right
        self.assertEqual(m.react(reply(target=GEMMA_3, finger=GEMMA_FINGER_ON_IPTAL), 2.0), [])
        self.assertEqual(m.react(reply(target=GEMMA_3, finger=GEMMA_FINGER_ON_IPTAL), 3.0)[0]['text'],
                         'Yukarı ve sağa kaydır.')

    def test_a_made_up_finger_is_ignored(self):
        m = pg.PanelMode('5')
        evs = m.react(reply(target=[325, 437, 488, 580], label='5', finger=GEMMA_FAKE_FINGER), 0.0)
        self.assertEqual(evs[0]['text'], '5 düğmesi görüntünün ortasında. Parmağını panele koy.')
        self.assertEqual(m.react(reply(target=[325, 437, 488, 580], label='5', finger=GEMMA_FAKE_FINGER), 1.0), [])

    def test_a_new_goal_starts_over(self):
        m = pg.PanelMode('3')
        m.react(reply(target=GEMMA_3, finger=GEMMA_FINGER_ON_IPTAL), 0.0)
        m.steer("TAMAM'a basmama yardım et", 1.0)
        self.assertEqual((m.goal, m.pending, m.first), ('TAMAM', None, True))
        self.assertIn('"TAMAM"', m.request()[0])

    def test_another_buttons_label_is_not_the_wanted_one(self):
        self.assertIs(pg.label_matches('1', '12'), False)        # eval seed 1: "1" seen for a missing "12"
        self.assertIs(pg.label_matches('Isı', 'Isıt'), True)     # eval seed 2: the finger hides the last letter
        self.assertIs(pg.label_matches('3', '3. kat'), True)
        self.assertIs(pg.label_matches('İPTAL', 'iptal'), True)
        self.assertIs(pg.label_matches('Başlat', 'Durdur'), False)
        self.assertIsNone(pg.label_matches('', '3'))
        m = pg.PanelMode('12')
        evs = m.react(reply(target=GEMMA_3, label='1', finger=GEMMA_FINGER_ON_IPTAL), 0.0)
        self.assertEqual(evs[0]['text'], '12 düğmesini göremiyorum. Kamerayı biraz uzaklaştır.')

    def test_a_hidden_label_under_the_finger_is_said_hedged_never_bas(self):
        m = pg.PanelMode('6')
        raw = json.dumps({'panel': True, 'target_seen': False, 'target_label': '6', 'target_box': [0, 0, 0, 0],
                          'finger_seen': True, 'finger_box': [327, 662, 1000, 760], 'under_finger': '6',
                          'note': '1, 2, 3, 4, 5, 7, 8, 0 okunuyor'})
        self.assertEqual(m.react(raw, 0.0), [])                 # one frame is not enough
        evs = m.react(raw, 1.0)
        self.assertEqual(len(evs), 1)
        self.assertTrue(evs[0]['text'].startswith('Parmağın galiba 6 üzerinde'))
        self.assertFalse(evs[0]['done'] or evs[0]['urgent'])
        self.assertNotIn('bas', evs[0]['text'].split())

    def test_no_frame_means_no_check_as_before(self):
        # agent.live_frame calls react(raw, now): the box stands as Gemma gave it
        m = pg.PanelMode('3')
        m.react(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 0.0)
        self.assertEqual(m.react(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 1.0)[0]['text'],
                         'Yukarı ve sağa kaydır.')
        self.assertEqual(m.check_calls, 0)

    def test_broken_reply_says_nothing(self):
        self.assertEqual(pg.PanelMode('3').react('{', 0.0), [])
        self.assertEqual(pg.PanelMode('3').react('[1]', 0.0), [])

    def test_a_move_carries_its_clock_hour_for_the_wristband(self):
        # TELEFONSUZ_AJAN.md §4.10: the server sends a move as dir=N (up 12, up and right 2 ... up and left 10)
        self.assertEqual({w: pg.clock_dir(w) for w in pg.CLOCK_DIRS}, pg.CLOCK_DIRS)
        self.assertEqual(pg.clock_dir('biraz yukarı ve sağa'), 2)
        self.assertEqual(pg.clock_dir('biraz aşağı'), 6)
        self.assertEqual([pg.clock_dir(w) for w in ('', 'bas', 'yukarı ve yukarı', None)], [None] * 4)
        self.assertEqual(sorted(pg.CLOCK_DIRS.values()), [2, 3, 4, 6, 8, 9, 10, 12])
        m = pg.PanelMode('3')
        first = m.react(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 0.0)   # "I see it"
        self.assertEqual([e['dir'] for e in first], [None])
        evs = m.react(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL), 1.0)
        self.assertEqual([(e['text'], e['dir']) for e in evs], [('Yukarı ve sağa kaydır.', 2)])
        on_3 = [180, 660, 1000, 720]
        m.react(reply(target=GEMMA_3, label='3', finger=on_3), 6.0)
        done = m.react(reply(target=GEMMA_3, label='3', finger=on_3), 7.0)
        self.assertEqual([(e['done'], e['dir']) for e in done], [(True, None)])   # "Şimdi bas" has no direction


def jpeg_frame(w=640, h=480, color=(200, 30, 30), rect=None):
    """A real JPEG: grey, with `rect` (x0, y0, x1, y1 in pixels) painted `color`."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), (128, 128, 128))
    if rect:
        ImageDraw.Draw(im).rectangle(rect, fill=color)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=95)
    return buf.getvalue()


class FakeAsk:
    """The cut-out call: answers in turn (a str, or an exception to raise); keeps what it was given."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, part, prompt, schema, tokens):
        self.calls.append((part, prompt, schema, tokens))
        a = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(a, Exception):
            raise a
        return a


def label(text):
    return json.dumps({'label': text})


class BoxCheckTest(unittest.TestCase):
    """The cut-out check against Gemma's neighbouring-button boxes (eval seed 4: 4 of 42 frames, 16 Dec)."""

    def test_verdicts_from_the_dev_probe(self):
        cases = [   # (what the cut-out read, the wanted label, verdict); reads from the 17 Dec dev probe
            ('4', '5', 'no'), ('6', '9', 'no'), ('3', '6', 'no'), ('Durdur', 'Isıt', 'no'),
            ('iPTAL', '7', 'no'), ('7', 'İPTAL', 'no'),                        # a neighbour, read right
            ('5', '5', 'yes'), ('İPTAL', 'iptal', 'yes'), ('3', '3. kat', 'yes'), ('3. kat', '3', 'yes'),
            ('ÍPTAI', 'İPTAL', 'yes'), ('Bucöz', 'Buz çöz', 'yes'),            # near-complete (held-out seed 5, dev)
            ('TEAM', 'TAMAM', 'unknown'), ('Isr', 'Isıt', 'unknown'), ('Durc', 'Durdur', 'unknown'),
            ('salat', 'Başlat', 'unknown'), ('z çöz', 'Buz çöz', 'unknown'), ('Saar', 'Saat', 'unknown'),
            ('Dur', 'Durdur', 'unknown'),       # the right button read loosely: only good enough with the finger on it
            ('', '5', 'unknown'), ('empty', 'TAMAM', 'unknown'), ('unreadable', 'Başlat', 'unknown'),
            ('?', '3', 'unknown'), ('B', '3', 'unknown'),                     # nothing to go by
            ('sł', 'Başlat', 'unknown'),        # two letters left under the finger (held-out seed 5): no other button
            ('Colour', 'Durdur', 'no'),         # a misread that takes a right box away (dev seed 2): the known cost
        ]
        for read, goal, want in cases:
            self.assertEqual(pg.check_verdict(read, goal), want, (read, goal))

    def test_opposite_buttons_sharing_a_start_are_never_the_wanted_one(self):
        # safety review 17 Dec: a shared prefix had made these 'yes'
        for read, goal in (('kapı aç', 'kapı kapat'), ('kapı kapat', 'kapı aç'), ('Duraklat', 'Durdur'),
                           ('Durdur', 'Duraklat'), ('Isı ayarı', 'Isıt'), ('Başlat', 'Başka')):
            self.assertEqual(pg.check_verdict(read, goal), 'no', (read, goal))
        # could be the goal with its end under the finger ("Buzz" for Buz çöz, dev seed 3): never 'yes'
        for read, goal in (('Başka', 'Başlat'), ('kapı', 'kapı kapat'), ('Isı', 'Isı ayarı'), ('Isıt', 'Isı ayarı'),
                           ('Buzz', 'Buz çöz')):
            self.assertEqual(pg.check_verdict(read, goal), 'unknown', (read, goal))   # could be a hidden end: not yes
        frame = jpeg_frame()   # read loosely: never a direction; with the finger on it, "bas" stays possible
        move = reply(target=GEMMA_3, label='Başlat', finger=GEMMA_FINGER_ON_IPTAL)
        m = pg.PanelMode('Başlat')
        for t in (0.0, 1.0, 2.0):
            self.assertFalse(any('kaydır' in e['text'] for e in m.react(move, t, frame=frame, ask=FakeAsk(label('Başka')))))
        m = pg.PanelMode('kapı kapat')
        m.first = False
        on = reply(target=GEMMA_3, label='kapı kapat', finger=[180, 660, 1000, 720])
        for t in (0.0, 1.0, 2.0):
            self.assertFalse(any(e.get('done') for e in m.react(on, t, frame=frame, ask=FakeAsk(label('kapı aç')))))

    def test_same_place(self):
        self.assertTrue(pg.same_place((100, 100, 200, 200), (105, 102, 205, 198)))
        self.assertFalse(pg.same_place((100, 100, 200, 200), (100, 190, 200, 290)))   # the next button along
        self.assertFalse(pg.same_place((100, 100, 200, 200), (300, 300, 400, 400)))

    def test_cut_out_is_the_box_with_a_margin_enlarged(self):
        from PIL import Image
        frame = jpeg_frame(rect=(320, 240, 383, 287))            # the button: x 500..600, y 500..600 of 1000
        part = Image.open(io.BytesIO(pg.crop_box(frame, (500, 500, 600, 600))))
        # 64x48 px with 15 % around it (~83x62), three times larger
        self.assertAlmostEqual(part.width, 83 * pg.CHECK_UPSCALE, delta=6)
        self.assertAlmostEqual(part.height, 62 * pg.CHECK_UPSCALE, delta=6)
        r, g, b = part.convert('RGB').getpixel((part.width // 2, part.height // 2))
        self.assertTrue(r > 150 and g < 90, (r, g, b))           # the middle is the painted button
        edge = pg.crop_box(frame, (0, 950, 60, 1000))            # at the frame's corner: clipped, not an error
        self.assertTrue(edge.startswith(b'\xff\xd8'))

    def test_read_frame_drops_a_box_that_reads_as_another_button(self):
        # eval seed 4 frame 19: "9" wanted, Gemma's box on the "6" above it, the cut-out reads "6"
        data = json.loads(reply(target=[347, 704, 477, 833], label='9', finger=[277, 391, 998, 463]))
        data['under_finger'] = '9'   # agrees with Gemma's own box, as it always did
        f = pg.read_frame(data, '9', check=lambda box: pg.check_verdict('6', '9'))
        self.assertEqual((f['target'], f['state'], f['check'], f['rejected']), (None, None, 'no', True))
        self.assertEqual(pg.read_frame(data, '9')['state'], 'move')                  # without the check: steered there

    def test_unreadable_cut_out_stops_a_move_but_not_bas(self):
        move = json.loads(reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL))
        f = pg.read_frame(move, '3', check=lambda box: 'unknown')
        self.assertEqual((f['target'], f['rejected']), (None, True))
        on = json.loads(reply(target=GEMMA_3, label='3', finger=[180, 660, 1000, 720]))   # tip inside the "3"
        f = pg.read_frame(on, '3', check=lambda box: 'unknown')    # the finger covers the label
        self.assertEqual((f['state'], f['rejected']), ('on', False))
        self.assertEqual(pg.read_frame(on, '3', check=lambda box: 'no')['state'], None)
        self.assertEqual(pg.read_frame(on, '3', check=lambda box: 'yes')['state'], 'on')
        # held-out seed 5 frame 1: the finger on "Başlat", the cut-out reads only "sł": "bas" stays possible
        on_start = json.loads(reply(target=[32, 531, 154, 714], label='Başlat', finger=[96, 651, 991, 747]))
        f = pg.read_frame(on_start, 'Başlat', check=lambda box: pg.check_verdict('sł', 'Başlat'))
        self.assertEqual((f['state'], f['check']), ('on', 'unknown'))

    def test_mode_checks_the_box_on_the_frame_and_keeps_the_result(self):
        frame = jpeg_frame()
        ask = FakeAsk(label('3'))
        m = pg.PanelMode('3')
        raw = reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL)
        self.assertEqual(m.react(raw, 0.0, frame=frame, ask=ask)[0]['text'],
                         '3 düğmesini görüyorum. Parmağını tut, yönü söyleyeceğim.')
        part, prompt, schema, tokens = ask.calls[0]
        self.assertTrue(part.startswith(b'\xff\xd8') and part != frame)
        self.assertNotIn('"3"', prompt)                       # the cut-out is read without being told the goal
        self.assertEqual((schema['required'], tokens), (['label'], pg.CHECK_TOKENS))
        self.assertEqual(m.react(raw, 1.0, frame=frame, ask=ask)[0]['text'], 'Yukarı ve sağa kaydır.')
        self.assertEqual(len(ask.calls), 1)                   # the same place: no second call
        m.react(raw, 1.0 + pg.CHECK_TTL_S + 0.5, frame=frame, ask=ask)
        self.assertEqual(len(ask.calls), 2)                   # kept only a few seconds (the camera moves)
        moved = reply(target=[100, 400, 300, 540], label='3', finger=GEMMA_FINGER_ON_IPTAL)
        m.react(moved, 6.0, frame=frame, ask=ask)
        self.assertEqual(len(ask.calls), 3)                   # a box elsewhere is checked again

    def test_a_neighbours_box_is_never_said_and_then_the_user_hears_why(self):
        frame = jpeg_frame()
        ask = FakeAsk(label('6'))
        m = pg.PanelMode('9')
        raw = reply(target=[347, 704, 477, 833], label='9', finger=[277, 391, 998, 463])
        self.assertEqual(m.react(raw, 0.0, frame=frame, ask=ask), [])
        self.assertTrue(m.first)                              # nothing was said yet: the next good frame is the first
        evs = m.react(raw, 1.0, frame=frame, ask=ask)
        self.assertEqual([e['text'] for e in evs],
                         ['9 düğmesinden emin olamadım. Kamerayı biraz uzaklaştır, yazılar görünsün.'])
        self.assertEqual(len(ask.calls), 1)                   # "another button" at that place is kept too
        self.assertEqual(m.react(raw, 2.0, frame=frame, ask=ask), [])   # not again at once
        good = FakeAsk(label('9'))
        right = reply(target=[465, 707, 609, 847], label='9', finger=[277, 391, 998, 463])
        self.assertEqual(m.react(right, 3.0, frame=frame, ask=good)[0]['text'],
                         '9 düğmesini görüyorum. Parmağını tut, yönü söyleyeceğim.')
        self.assertEqual(m.rejects, 0)

    def test_bas_survives_a_check_that_read_nothing(self):
        frame = jpeg_frame()
        on_3 = reply(target=GEMMA_3, label='3', finger=[180, 660, 1000, 720])
        for ask in (FakeAsk(label('')), FakeAsk(label('empty')), FakeAsk('{}')):   # it answered: the finger hides it
            m = pg.PanelMode('3')
            m.first = False
            self.assertEqual(m.react(on_3, 0.0, frame=frame, ask=ask), [])
            evs = m.react(on_3, 1.0, frame=frame, ask=ask)
            self.assertEqual([(e['text'], e['done']) for e in evs], [('Parmağın 3 üzerinde. Şimdi bas.', True)])
            self.assertEqual(len(ask.calls), 2)               # an unknown result is not kept: asked again

    def test_a_failed_check_never_lets_bas_through(self):
        # safety review 17 Dec: a timeout used to count as "read nothing", which the finger on the box let through
        class Stale(Exception):
            pass
        frame = jpeg_frame()
        on_3 = reply(target=GEMMA_3, label='3', finger=[180, 660, 1000, 720])
        failures = (OSError('cut: a read took the GPU'), TimeoutError('timed out'),
                    RuntimeError('LocalModelError from the server'), Stale('client_error: the session changed'),
                    'not json', '["3"]')
        for failure in failures:
            ask = FakeAsk(failure)
            m = pg.PanelMode('3')
            m.first = False
            said = [e for t in (0.0, 1.0, 2.0, 3.0, 9.0) for e in m.react(on_3, t, frame=frame, ask=ask)]
            self.assertEqual(said, [], failure)            # no "bas", no "galiba", no "move the camera"
            self.assertEqual(len(ask.calls), 5, failure)   # a failure is not kept: asked again each frame
        f = pg.read_frame(json.loads(on_3), '3', check=lambda box: 'failed')
        self.assertEqual((f['target'], f['state'], f['rejected'], f['check_failed']), (None, None, True, True))
        hidden = json.loads(on_3)
        hidden['under_finger'] = '3'
        self.assertIsNone(pg.read_frame(hidden, '3', check=lambda box: 'failed')['state'])   # no hedged "galiba"
        m = pg.PanelMode('3')   # once the check answers again, the guide goes on
        m.first = False
        good = FakeAsk(label('3'))
        m.react(on_3, 0.0, frame=frame, ask=FakeAsk(TimeoutError('timed out')))
        m.react(on_3, 1.0, frame=frame, ask=good)
        self.assertEqual([e['done'] for e in m.react(on_3, 2.0, frame=frame, ask=good)], [True])

    def test_a_bas_on_a_neighbour_is_stopped(self):
        frame = jpeg_frame()
        m = pg.PanelMode('5')
        m.first = False
        on_4 = reply(target=[407, 595, 487, 675], label='5', finger=[413, 600, 983, 660])   # eval seed 3 frame 29
        ask = FakeAsk(label('4'))
        self.assertEqual(m.react(on_4, 0.0, frame=frame, ask=ask), [])
        self.assertFalse(any(e.get('done') for e in m.react(on_4, 1.0, frame=frame, ask=ask)))

    def test_a_new_goal_forgets_the_checks(self):
        m = pg.PanelMode('3')
        m.checked, m.rejects = [(0.0, (1, 1, 50, 50), 'yes')], 2
        m.steer("TAMAM'a basmama yardım et", 1.0)
        self.assertEqual((m.checked, m.rejects), ([], 0))


def lift_panel(shift=(0, 0), finger=None, labels='Z123456789', turn=0):
    """A drawn lift panel (two columns, uneven rows: no key looks like the next one), moved by `shift` pixels, with a
    finger from below whose tip is at `finger`. Returns (jpeg, {label: box 0..1000})."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (640, 480), (120, 140, 150))
    d = ImageDraw.Draw(im)
    dx, dy = shift
    d.rectangle([180 + dx, 20 + dy, 420 + dx, 450 + dy], fill=(50, 50, 60))
    d.ellipse([30 + dx, 60 + dy, 110 + dx, 140 + dy], fill=(200, 60, 50))          # something else on the wall
    d.line([(480 + dx, 0), (520 + dx, 480)], fill=(30, 30, 30), width=6)
    boxes = {}
    for i, text in enumerate(labels):
        r, c = divmod(i, 2)
        x0, y0 = 200 + c * 110 + dx, 40 + r * 78 + r * r * 2 + dy
        d.rectangle([x0, y0, x0 + 90, y0 + 50], fill=(225, 225, 215))
        for k in range(i + 1):                                                      # a mark of its own per key
            d.line([(x0 + 10 + k * 7, y0 + 12), (x0 + 10 + k * 7, y0 + 38)], fill=(10, 10, 10), width=3)
        boxes[text] = tuple(round(v) for v in (y0 / 480 * 1000, x0 / 640 * 1000, (y0 + 50) / 480 * 1000,
                                               (x0 + 90) / 640 * 1000))
    if finger:
        x, y = finger
        d.rounded_rectangle([x - 18, y, x + 18, 560], 18, fill=(198, 134, 96))
    if turn:
        im = im.rotate(turn, fillcolor=(120, 140, 150))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=80)
    return buf.getvalue(), boxes


class FollowTest(unittest.TestCase):
    """20 Ara 2026: etiketi okunan düğme, parmak yazıyı kapatınca görüntünün kaymasından izlenir (BoxTrack)."""

    def setUp(self):
        self.before, self.boxes = lift_panel()
        self.box = list(self.boxes['4'])
        self.seen = reply(target=self.box, label='4')

    def tip_on(self, box):
        """Gemma's finger box whose tip lies in the middle of `box`."""
        y, x = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
        return [y, x - 28, 1000, x + 28], (round(x * 0.64), round(y * 0.48))

    def test_the_box_moves_with_the_picture(self):
        track = pg.BoxTrack()
        track.set(self.before, tuple(self.box), 0.0)
        for shift in ((0, 0), (24, -16), (-40, 12)):
            now, boxes = lift_panel(shift, finger=(330, 300))
            got = track.find(now, 3.0)
            self.assertIsNotNone(got, shift)
            for a, b in zip(got, boxes['4']):
                self.assertAlmostEqual(a, b, delta=12)
        self.assertIsNone(track.find(now, pg.TRACK_S + 0.1))                        # too old
        self.assertIsNone(track.find(lift_panel(turn=25)[0], 1.0))                  # the wrist turned: no guess
        self.assertIsNone(track.find(b'not a jpeg', 1.0))
        track.clear()
        self.assertIsNone(track.find(self.before, 1.0))

    def test_a_keypad_that_fits_itself_one_key_on_is_not_followed(self):
        from PIL import Image, ImageDraw

        def grid(dx):
            im = Image.new('RGB', (640, 480), (90, 90, 90))
            d = ImageDraw.Draw(im)
            for r in range(-1, 8):
                for c in range(-1, 10):
                    d.rectangle([c * 80 + dx, r * 80 + 10, c * 80 + 50 + dx, r * 80 + 50], fill=(230, 230, 230))
            buf = io.BytesIO()
            im.save(buf, 'JPEG', quality=85)
            return buf.getvalue()
        track = pg.BoxTrack()
        track.set(grid(0), (400, 400, 500, 500), 0.0)
        self.assertIsNone(track.find(grid(40), 1.0))   # half a key: to the left or to the right?

    def test_bas_when_the_finger_hides_the_label(self):
        # Gemma misses the covered button (dev seeds: 'bas' 18 of 33); the place read a moment ago stands in for it.
        m, ask = pg.PanelMode('4'), FakeAsk(label('4'))
        self.assertIn('Parmağını panele koy', m.react(self.seen, 0.0, frame=self.before, ask=ask)[0]['text'])
        moved, boxes = lift_panel((16, -10))
        finger, tip = self.tip_on(boxes['4'])
        now, _ = lift_panel((16, -10), finger=tip)
        hidden = reply(finger=finger)                                               # no target box at all
        self.assertEqual(m.react(hidden, 3.0, frame=now, ask=ask), [])              # one look is not enough
        self.assertTrue(m.wants(False, False, 3.5))                                 # so the next frame is looked at
        got = m.react(hidden, 4.0, frame=now, ask=ask)
        self.assertEqual([(e['text'], e['done']) for e in got], [('Parmağın 4 üzerinde. Şimdi bas.', True)])
        self.assertEqual(len(ask.calls), 1)                                         # no second cut-out call
        # without the read button nothing is claimed
        m = pg.PanelMode('4')
        self.assertFalse(any(e.get('done') for t in (3.0, 4.0) for e in m.react(hidden, t, frame=now, ask=ask)))

    def test_the_finger_on_another_button_is_led_never_told_to_press(self):
        m, ask = pg.PanelMode('4'), FakeAsk(label('4'))
        m.react(self.seen, 0.0, frame=self.before, ask=ask)
        finger, tip = self.tip_on(self.boxes['7'])                                  # two rows below "4", other column
        now, _ = lift_panel(finger=tip)
        texts = [e['text'] for t in (2.0, 3.0, 4.0) for e in m.react(reply(finger=finger), t, frame=now, ask=ask)]
        self.assertTrue(texts and all('kaydır' in t for t in texts), texts)

    def test_a_label_read_under_the_finger_that_is_another_buttons_wins(self):
        m, ask = pg.PanelMode('4'), FakeAsk(label('4'))
        m.react(self.seen, 0.0, frame=self.before, ask=ask)
        finger, tip = self.tip_on(self.boxes['4'])
        now, _ = lift_panel(finger=tip)
        data = {**json.loads(reply(finger=finger)), 'under_finger': '5'}
        self.assertFalse(any(e.get('done') for t in (2.0, 3.0, 4.0)
                             for e in m.react(json.dumps(data), t, frame=now, ask=ask)))

    def test_only_a_button_that_was_read_is_followed(self):
        for answer in (label('5'), label(''), TimeoutError('slow')):
            m = pg.PanelMode('4')
            m.react(self.seen, 0.0, frame=self.before, ask=FakeAsk(answer))
            self.assertIsNone(m.track.box, answer)
        m = pg.PanelMode('4')
        m.react(self.seen, 0.0, frame=self.before, ask=FakeAsk(label('4')))
        self.assertIsNotNone(m.track.box)
        m.steer('5', 1.0)                                                           # another button: forgotten
        self.assertIsNone(m.track.box)

    def test_without_numpy_nothing_is_followed(self):
        from unittest.mock import patch
        with patch.dict(sys.modules, {'numpy': None}):
            track = pg.BoxTrack()
            track.set(self.before, tuple(self.box), 0.0)
            self.assertIsNone(track.find(self.before, 1.0))


class WantsTest(unittest.TestCase):
    def test_a_still_panel_is_looked_at_only_for_a_second_look(self):
        m = pg.PanelMode('3')
        raw = reply(target=GEMMA_3, label='3', finger=GEMMA_FINGER_ON_IPTAL)
        self.assertTrue(m.wants(False, False, 0.0))                                 # the first frame
        m.react(raw, 0.0)
        self.assertTrue(m.wants(False, False, 1.0))                                 # the direction needs a second look
        self.assertEqual(m.react(raw, 1.0)[0]['text'], 'Yukarı ve sağa kaydır.')
        self.assertFalse(m.wants(False, False, 2.0))                                # said; nothing moved
        self.assertTrue(m.wants(True, False, 2.0))                                  # the finger moved
        m.react('bozuk', 3.0)
        self.assertFalse(m.wants(False, False, 4.0))
        m.steer('5', 5.0)
        self.assertTrue(m.wants(False, False, 5.0))

    def test_a_small_finger_move_is_a_change(self):
        import live_look
        _, a = live_look.frame_metrics(lift_panel(finger=(330, 300))[0])
        _, b = live_look.frame_metrics(lift_panel(finger=(330, 250))[0])           # half a button up
        self.assertLess(live_look.mean_change(a, b), 2.0)                           # a whole-frame limit hides it
        gate = pg.PanelMode('3').new_gate()
        gate.looked(a, 0.0)
        self.assertEqual((gate.judge(50.0, b, 0.8), gate.judge(50.0, a, 0.8)), ('look', 'still'))


if __name__ == '__main__':
    unittest.main()
