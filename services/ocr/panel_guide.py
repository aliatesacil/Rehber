"""Panel rehberi: asansör, ATM, kiosk ya da mikrodalga panelinde aranan düğmeye parmağı adım adım götürür.

ChatGPT Skydive ekranda bir şeyi "gösterir" (imleç, işaret). Bileklikte gösterecek ekran yok: kullanıcı parmağını
panele koyar, Gemma canlı karede aranan düğmenin ve parmak ucunun kutusunu verir, yön kodda hesaplanır
("Biraz yukarı ve sola kaydır.", "Parmağın 3 üzerinde. Şimdi bas.").

Neden yön kodda: tabela oklarında Gemma'nın kendi "sağ/sol" sözü 18'in 10'unda yanlıştı (10 Ara ölçümü). Kutular
ise 16 Ara denemesinde (çizilmiş tuş takımı, 5 kare) düğmenin birkaç yüzde yakınındaydı; parmak ucu kutunun kenara
uzak ucudur. Parmak yokken Gemma bir kez düğmenin içine küçük bir "parmak" uydurdu: bu yüzden parmak ancak
kutusu karenin bir kenarına değiyorsa (parmak bilekten gelir) ve yeterince büyükse sayılır. Yön ve "bas" ancak iki
ardışık karede aynı çıkarsa söylenir. Ölçüm: scripts/tests/eval_panel_guide.py.

Kutu denetimi (17 Ara): Gemma ≈10 karede 1 istenen etiketi komşu düğmenin kutusuna koyuyordu (tohum 4: 42 karede 4) ve
kendi under_finger sözü kendi kutusuyla hep aynıydı. Çağıran kareyi ve bir model çağrısı verirse (react(frame=, ask=);
köprünün LiveLoop'u verir), önerilen kutu kareden kesilir ve Gemma'ya hedef söylenmeden "bu düğmede ne yazıyor?" diye
sorulur (check_verdict). Başka bir etiket okunursa kutu kullanılmaz; parmak düğmede değilken hiçbir şey okunamazsa
ya da yalnız gevşek okunursa ("TEAM", "Dur") da kullanılmaz; parmak düğmenin üstündeyken (yazıyı kapatır) cevap veren
ama okuyamayan bir kesit "bas"ı engellemez. Kesit çağrısı başarısızsa (zaman aşımı, hata, biten oturum) kutu hiç
kullanılmaz, parmak üstünde olsa da ("bas" yok). "Evet" yalnız tama yakın eşleşmede: ortak başlangıç ("kapı aç" /
"kapı kapat", Durdur / Duraklat) evet sayılmaz (17 Ara güvenlik incelemesi). Aynı yerdeki kutunun sonucu
CHECK_TTL_S boyunca yeniden sorulmaz. Geliştirme tohumlarında (1-4) 9 komşu kutunun 9'u yakalandı, 6 doğru kutu elden
gitti, "bas" 18/33 değişmedi; ilk kez görülen tohum 5'te komşu kutu 2/2 yakalandı, bir "bas" kayboldu (iki harflik
parça; sonra "okunamadı" sayıldı). Ek çağrı ~0,25-0,3 s. Ayrıntı: eval_panel_guide.py belge metni.

Kutu takibi (20 Ara): etiketi "evet" okunan kutu TRACK_S boyunca sonraki karelerde görüntünün bütününün kaymasıyla
(faz korelasyonu, numpy) izlenir. Parmak yazıyı kapatınca Gemma düğmeyi kaçırıyor; o karede izlenen yer kullanılır ve
aynı yerdeki kutu için kesit yeniden sorulmaz. İzleme emin değilse (döndü, yaklaştı, tuş takımı bir tuş kaymış gibi de
uyuyor) kutu bırakılır: 1.638 yapay kaydırmanın 808'inde izledi, hiçbirinde 25 pikselden çok yanılmadı. Ölçüm:
eval_panel_guide.py --sequence. Kare değişmediyse model çağrılmaz (new_gate); "bas" yine iki ayrı bakış ister.

Görüntü yönü: RehberUsbRead OV3660'ı aynasız verir (set_hmirror, 8 Ara); karenin solu kameranın baktığı yerin
solu, yani bilekteki kamerayla kullanıcının solu.
"""
import difflib
import io
import json
import re
import unicodedata

from live_look import FrameGate, cap_tr, fold, valid_box

EDGE = 70                 # a finger comes in from the wrist: its box touches the frame's edge (0..1000 scale)
FINGER_MIN = 110          # ... and is not a speck
ON_MARGIN = 0.0           # the tip must be inside Gemma's box (already larger than the button: eval seed 3
                          # had one "bas" with the tip just below the button at 0.15)
NEAR = 1.6                # within this many button sizes: "biraz"
REPEAT_S = 3.5            # the same instruction is said again after this long
LOST_S = 4.0              # "I cannot see the panel / the button" at most this often
GOAL_MAX = 60
NOTE_MAX_WORDS = 15
# The cut-out check of the proposed button (check_verdict): the box with this much of its size around it, enlarged
# (dev probe 17 Dec: margin 0.1 / 0.15 / 0.3 and x1 / x3 all caught 7-8 of 9 neighbouring boxes; 0.3 took in a
# neighbour's label on the oven's tight column, 0.15 x3 rejected the fewest right boxes).
CHECK_MARGIN = 0.15
CHECK_UPSCALE = 3
CHECK_TOKENS = 24
CHECK_TTL_S = 4.0         # a box at the same place keeps its result this long (the camera moves)
CHECK_SAME = 0.6          # ... "the same place": boxes overlapping this much (intersection over union)
# A frame in which nothing moved is not asked about again. The whole-frame mean cannot say that: a fingertip moving a whole
# button up (80 pixels) changes it by 0.2-0.9 only (drawn panels, 20 Dec 2026). In 40x40-pixel cells a 10-pixel move
# changes the darkest skin on the darkest panel by 1-7, most by 10-29, and the same picture by 0.
PANEL_CELLS = (16, 12)
PANEL_CELL_STILL = 4
PANEL_ANYWAY_S = 2.3      # and looked at at least this often (a small move of a low-contrast finger)
# Following a checked button without the model (BoxTrack): the wristband's frames are 3-4 s apart (answer, speech, 0.8 s)
TRACK_S = 8.0
TRACK_SIZE = (160, 120)
TRACK_MIN = 0.55          # correlation of the two frames after the shift (unrelated panels: under 0.3, once 0.49)
TRACK_MARGIN = 0.15       # a keypad looks like itself one key further: the next best shift must be this much worse
CHECK_PROMPT = ("This is a close-up of one button cut out of a photo of a panel (a lift, a keypad, an ATM or an "
                "appliance). A finger may cover part of it. label: what is written on this button, exactly as "
                "written; empty if you cannot read it.")
CHECK_SCHEMA = {'type': 'object', 'properties': {'label': {'type': 'string'}}, 'required': ['label']}
# What Gemma writes into `label` when it cannot read the button (dev probe: "empty", "unreadable", "?")
_NO_LABEL = frozenset(('', 'empty', 'none', 'null', 'unknown', 'unreadable', 'not readable', 'n a', 'na', 'yok', 'bos',
                       'okunmuyor', 'okunamiyor', 'belirsiz'))
_GOAL_RE = (
    re.compile(r"^(?:panel rehberi|panel rehberi ile|panelde bul)\b[\s:,]*(?P<t>.+)$"),
    re.compile(r"^(?P<t>.+?)\s*(?:'(?:e|a|ye|ya|ne|na))? bas(?:mama|mak icin|mam icin|mama yardim\w*|"
               r"mak istiyorum|mam lazim|mam gerek\w*)(?: yardim\w*| yol goster\w*)?.*$"),
    re.compile(r"^(?P<t>.+?)'(?:e|a|ye|ya|ne|na) bas$"),
    re.compile(r"^(?P<t>.+?)\s+(?:dugme|tus|buton)(?:u|unu|unu|sunu|si|sini|leri|lerini)?\s+"
               r"(?:bul|nerede|goster|ara|bulmama yardim\w*)\b.*$"),
    re.compile(r"^(?P<t>.+?)\s+(?:dugmesine|tusuna|butonuna)\s+bas\w*\b.*$"),
)
# "Neye basmam lazım?", "Hangi tuşa basmam gerek?": a question, not a button name
_QUESTION_RE = re.compile(r"\b(?:ne|ney\w*|hangi\w*|nereye|nere\w*|kac\w*|nasil|mi|mu|niye|neden)\b")
_PLACE_RE = re.compile(r'^(?:asansor|atm|bankamatik|kiosk|mikrodalga|firin|camasir makinesi|bulasik makinesi|'
                       r'kombi|klima|kumanda|panel|ekran|otomat)\w*\s+')


def parse_goal(text):
    """Kullanıcının sözünden aranan düğme ("asansörde 3'e basmama yardım et" -> "3"); değilse None."""
    raw = ' '.join((text or '').split()).strip(' .?!')
    q = re.sub(r"[^\w\s']+", ' ', fold(raw))
    q = ' '.join(q.split())
    for rx in _GOAL_RE:
        m = rx.match(q)
        if not m:
            continue
        target = _PLACE_RE.sub('', m.group('t')).strip(" '")
        if rx is _GOAL_RE[1]:   # "X'e / Xe basmak": the button is in the dative; "zemin kata" -> "zemin kat"
            target = _drop_dative(target)
        target = target.strip(" '")
        if target and len(target) <= GOAL_MAX and not _QUESTION_RE.search(target) \
                and target not in ('bu', 'su', 'o', 'bir'):
            return _original_case(raw, target)
    return None


def _drop_dative(target):
    words = target.split()
    if not words:
        return target
    last = words[-1]
    if last.endswith(("'e", "'a", "'ye", "'ya", "'ne", "'na")):
        last = last.split("'")[0]
    elif re.search(r'[aeiou](?:ya|ye)$', last) and len(last) > 4:
        last = last[:-2]
    elif last.endswith(('a', 'e')) and len(last) > 3 and not last.isdigit():
        last = last[:-1]
    return ' '.join(words[:-1] + [last])


def _clean(text):
    return ' '.join(re.sub(r"[^\w\s]+", ' ', fold(text)).split())


def _original_case(raw, folded_target):
    """The target as the user said it (cased, Turkish letters), found back in the raw sentence."""
    words = raw.split()
    for i in range(len(words)):
        rest = ' '.join(words[i:])
        for k in range(1, len(rest) + 1):
            if _clean(rest[:k]) == folded_target and (k == len(rest) or not rest[k].isalnum()
                                                      or _clean(rest[:k + 1]) != folded_target):
                return rest[:k].strip(" '.,?!:;") or folded_target
    return folded_target


def finger_tip(box):
    """Parmak ucunun (y, x) noktası: parmak hangi kenardan giriyorsa ondan en uzak uç. Geçersizse None."""
    y0, x0, y1, x1 = box
    if max(y1 - y0, x1 - x0) < FINGER_MIN:
        return None
    if y1 >= 1000 - EDGE:            # from below (the usual wrist camera)
        return y0, (x0 + x1) / 2
    if x0 <= EDGE:                   # from the left
        return (y0 + y1) / 2, x1
    if x1 >= 1000 - EDGE:            # from the right
        return (y0 + y1) / 2, x0
    if y0 <= EDGE:                   # from above
        return y1, (x0 + x1) / 2
    return None                      # floating in the middle: not a finger from the wrist (Gemma made one up)


def guide(target, tip):
    """('on', '') or ('move', sözcükler) from the button box and the fingertip, in picture coordinates.

    An axis gets a word only if the tip is outside the button (with ON_MARGIN) along it: a tip level with the
    button is told only "yukarı" or "aşağı" (eval seed 1: the extra side word on borderline tips, 4 of 21)."""
    y0, x0, y1, x1 = target
    th, tw = y1 - y0, x1 - x0
    ty, tx = tip
    my, mx = th * ON_MARGIN, tw * ON_MARGIN
    in_y, in_x = y0 - my <= ty <= y1 + my, x0 - mx <= tx <= x1 + mx
    if in_y and in_x:
        return 'on', ''
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    dy, dx = cy - ty, cx - tx
    parts = []
    if not in_y:
        parts.append('yukarı' if dy < 0 else 'aşağı')
    if not in_x:
        parts.append('sağa' if dx > 0 else 'sola')
    near = max(abs(dy) / max(th, 1), abs(dx) / max(tw, 1)) <= NEAR
    words = ' ve '.join(parts)
    return 'move', ('biraz ' + words if near else words)


# The guide's direction words as a clock hour, for the wristband's silent direction code (TELEFONSUZ_AJAN.md §4.10:
# `dir=N` after the sentence; "yukarı" is 12, "yukarı ve sağa" 2 ... "yukarı ve sola" 10).
CLOCK_DIRS = {'yukarı': 12, 'yukarı ve sağa': 2, 'sağa': 3, 'aşağı ve sağa': 4, 'aşağı': 6, 'aşağı ve sola': 8,
              'sola': 9, 'yukarı ve sola': 10}


def clock_dir(words):
    """guide()'s words ('biraz yukarı ve sağa') -> 2; None for anything else."""
    words = ' '.join((words or '').split())
    if words.startswith('biraz '):
        words = words[len('biraz '):]
    return CLOCK_DIRS.get(words)


def label_matches(label, goal):
    """Gemma'nın okuduğu etiket aranan düğme mi? "1", "12" değildir; "3", "3. kat" olabilir; boş etiket bilinmez (None).

    eval seed 1: panelde olmayan "12" istenince Gemma 8 karenin 4'ünde "1" düğmesini "gördü"."""
    lab, want = _clean(label), _clean(goal)
    if not lab:
        return None
    if lab == want:
        return True
    lw, gw = lab.split(), want.split()
    if lab in gw or (len(lab) >= 3 and want in lw):
        return True
    # the finger hides the end of the label ("Isı" for "Isıt", eval seed 2): a long enough start of it
    return len(lab) >= 3 and want.startswith(lab) and len(lab) >= 0.6 * len(want)


def _is_number(text):
    return bool(text) and text.replace(' ', '').isdigit()


def _check_words(text):
    """Folded, accent-free words of a cut-out reading ("ÍPTAI" -> ['iptai'])."""
    plain = unicodedata.normalize('NFKD', _clean(text))
    return ''.join(c for c in plain if not unicodedata.combining(c)).split()


def _ratio(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def _near(a, b):
    return a == b or _ratio(a, b) >= 0.8


def _could_be(word, goal_word):
    """A loose reading that may still be `goal_word`: a start of it (the finger hides the rest: "Dur" for Durdur), a
    one-letter misread ("Saar" for Saat), or a shorter garble ("TEAM" for TAMAM). Never 'yes', only 'unknown'."""
    if goal_word.startswith(word) or _near(word, goal_word):   # "Buzz" for Buz (çöz under the finger)
        return True
    if len(word) > len(goal_word):   # longer than the goal and not near it: a whole other word ("Başlat" for Başka)
        return False
    r = _ratio(word, goal_word)
    return r >= 0.7 or (len(word) < len(goal_word) and r >= 0.5)


def check_verdict(label, goal):
    """What the cut-out button reads, against the wanted label: 'yes' | 'no' (another button) | 'unknown'.

    'yes' only for a near-complete match: every word of the goal read (similarity >= 0.8 each, e.g. "İPTAI" for
    İPTAL) and nothing else, or the whole label within 0.85 ("Bucöz" for Buz çöz). A number counts only as the same
    number; a number for a word, or a word for a number, is another button. A loose reading that could still be the
    goal (a start of it, a garble: "Dur", "TEAM", "Isr") is 'unknown', which read_frame accepts only with the finger on
    the box. A reading with a word that cannot be the goal ("kapı aç" for kapı kapat, "Duraklat" for Durdur, "Isı
    ayarı" for Isıt) is 'no' (safety review 17 Dec: a shared prefix had made these 'yes')."""
    lw, gw = _check_words(label), _check_words(goal)
    lab, want = ' '.join(lw), ' '.join(gw)
    if lab in _NO_LABEL or not lw:
        return 'unknown'
    if lab == want:
        return 'yes'
    lnum, gnum = [w for w in lw if w.isdigit()], [w for w in gw if w.isdigit()]
    if gnum:   # a number wanted ("3", "3. kat"): the number decides
        if lnum:
            return 'yes' if lnum == gnum else 'no'
        return 'no' if len(lab.replace(' ', '')) >= 2 else 'unknown'
    if lnum:
        return 'no'
    if (all(any(_near(lword, g) for lword in lw) for g in gw) and all(any(_near(lword, g) for g in gw) for lword in lw)) \
            or _ratio(lab.replace(' ', ''), want.replace(' ', '')) >= 0.85:
        return 'yes'
    # one or two letters left of a word ("sł" for Başlat under the finger, held-out seed 5) name no other button;
    # in a reading of several words, a two-letter word ("aç") is a word
    least = 2 if len(lw) > 1 else 3
    if any(len(lword) >= least and not any(_could_be(lword, g) for g in gw) for lword in lw):
        return 'no'
    return 'unknown'


def same_place(a, b, least=CHECK_SAME):
    """Do two [ymin, xmin, ymax, xmax] boxes cover the same place (intersection over union >= least)?"""
    iy = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    ix = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iy * ix
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return union > 0 and inter / union >= least


def crop_box(jpeg, box, margin=CHECK_MARGIN, upscale=CHECK_UPSCALE):
    """JPEG of the box (0..1000) cut out of the frame with `margin` of its size around it, enlarged `upscale` times.
    Stays in memory like the frame itself."""
    from PIL import Image   # the server and the bridge have Pillow; imported here so that parse_goal needs nothing
    with Image.open(io.BytesIO(jpeg)) as src:
        im = src.convert('RGB')
    w, h = im.size
    y0, x0, y1, x1 = box
    my, mx = (y1 - y0) * margin, (x1 - x0) * margin
    left, top = round(max(0, x0 - mx) / 1000 * w), round(max(0, y0 - my) / 1000 * h)
    right, bottom = round(min(1000, x1 + mx) / 1000 * w), round(min(1000, y1 + my) / 1000 * h)
    part = im.crop((left, top, max(right, left + 1), max(bottom, top + 1)))
    if upscale > 1:
        part = part.resize((part.width * upscale, part.height * upscale), Image.LANCZOS)
    buf = io.BytesIO()
    part.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def ask_label(frame, box, ask):
    """Gemma's reading of the cut-out button: (label, raw answer); label None when the call failed.

    ask(jpeg, prompt, schema, tokens) -> Gemma's JSON text. A failure (no model, a timeout, a cut call, a torn frame,
    the server's LocalModelError, its refusal for a session that ended or changed button, an answer that is not a JSON
    object) is None: "could not check", which read_frame never lets through, not even with the finger on the button.
    A JSON object without a label is a reading of nothing ('')."""
    try:
        raw = ask(crop_box(frame, box), CHECK_PROMPT, CHECK_SCHEMA, CHECK_TOKENS)
        data = json.loads(raw or '')
    except Exception as e:  # noqa: BLE001 - the check must never break a frame
        return None, f'{type(e).__name__}: {e}'
    if not isinstance(data, dict):
        return None, raw
    return ' '.join(str(data.get('label') or '').split())[:GOAL_MAX], raw


class BoxTrack:
    """A button whose label was read, followed into later frames by the shift of the whole picture (phase correlation,
    numpy): the finger covers the label, but the panel around it still shows where the button went.

    Always against the frame it was checked on, so errors do not add up; no answer when the frames do not match
    (turned away, came closer, blurred), when it is older than TRACK_S or when numpy is missing."""

    def __init__(self):
        self.ref, self.box, self.at = None, None, None

    def clear(self):
        self.ref = self.box = self.at = None

    def set(self, jpeg, box, now):
        self.ref, self.box, self.at = self._edges(jpeg), box, now

    @staticmethod
    def _edges(jpeg):
        """The frame as a small zero-mean edge picture, or None."""
        try:
            import numpy as np   # noqa: PLC0415 - with faster-whisper on the server; without it nothing is followed
            from PIL import Image   # noqa: PLC0415
            with Image.open(io.BytesIO(jpeg)) as src:
                grey = np.asarray(src.convert('L').resize(TRACK_SIZE, Image.BOX), dtype=np.float32)
        except (ImportError, OSError, ValueError):
            return None
        edges = np.abs(np.diff(grey, axis=1))[:-1] + np.abs(np.diff(grey, axis=0))[:, :-1]
        return edges - edges.mean()

    def find(self, jpeg, now):
        """The box in this frame, or None."""
        if self.ref is None or now - self.at > TRACK_S:
            return None
        cur = self._edges(jpeg)
        if cur is None:
            return None
        import numpy as np   # noqa: PLC0415
        h, w = cur.shape
        window = np.outer(np.hanning(h), np.hanning(w))
        cross = np.fft.rfft2(cur * window) * np.conj(np.fft.rfft2(self.ref * window))
        peak = np.fft.irfft2(cross / (np.abs(cross) + 1e-6), s=(h, w))
        shifts = []      # (correlation after the shift, dy, dx) of the strongest few peaks
        for _ in range(6):
            py, px = (int(v) for v in np.unravel_index(int(peak.argmax()), peak.shape))
            peak[np.ix_(np.arange(py - 4, py + 5) % h, np.arange(px - 4, px + 5) % w)] = -1.0
            dy, dx = py - h * (py > h // 2), px - w * (px > w // 2)
            if abs(dy) > h // 3 or abs(dx) > w // 3:
                continue
            a = cur[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)]
            b = self.ref[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
            norm = float(np.sqrt((a * a).sum() * (b * b).sum()))
            shifts.append((float((a * b).sum()) / norm if norm > 0 else 0.0, dy, dx))
        shifts.sort(reverse=True)
        if not shifts or shifts[0][0] < TRACK_MIN or (len(shifts) > 1 and shifts[0][0] - shifts[1][0] < TRACK_MARGIN):
            return None
        _, dy, dx = shifts[0]
        y, x = dy * 1000 / h, dx * 1000 / w
        y0, x0, y1, x1 = self.box
        return valid_box([y0 + y, x0 + x, y1 + y, x1 + x])


def where_in_frame(box):
    """'sol üst' / 'orta' / 'sağ alt' ...: where the button is in the picture (from numbers)."""
    y0, x0, y1, x1 = box
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    v = 'üst' if cy < 340 else ('alt' if cy > 660 else '')
    h = 'sol' if cx < 340 else ('sağ' if cx > 660 else '')
    if not v and not h:
        return 'ortasında'
    return f'{h} {v}'.strip() + ' tarafında'


def read_frame(data, goal, check=None):
    """One frame of Gemma's JSON, judged in code (PanelMode.react and eval_panel_guide.py use the same):
    {'panel', 'target' (box or None), 'label', 'tip' ((y, x) or None), 'state' ('on' | 'move' | None), 'words',
     'check' (None | 'yes' | 'no' | 'unknown' | 'failed'), 'rejected' (the cut-out check took the box away)}.

    The button counts only if the label Gemma read is the one wanted (or it read none); the finger only if its box
    comes in from the frame's edge (finger_tip). With the button hidden by the finger, Gemma's under_finger label
    may say the finger is on it.

    check(box) -> check_verdict of the cut-out box, 'failed' (the call failed), or None (no frame to cut: the box
    stands as Gemma gave it). A box that reads as another button is dropped, and so is one whose check failed. One
    that reads as nothing or only loosely ('unknown') is dropped too, unless the fingertip is on it (then the finger
    hides the label: dev probe 17 Dec, 4 of 20 right "bas" boxes read as nothing); only a check that answered may lean
    on the finger. A dropped box never turns into the hedged "galiba" from under_finger, which always agreed with
    Gemma's own box."""
    target = valid_box(data.get('target_box')) if data.get('target_seen') is True else None
    label = ' '.join(str(data.get('target_label') or '').split())[:GOAL_MAX]
    if target is not None and label_matches(label, goal) is False:
        target = None   # it read another button ("1" for "12"): not the one wanted
    fbox = valid_box(data.get('finger_box')) if data.get('finger_seen') is True else None
    tip = finger_tip(fbox) if fbox is not None else None
    under = ' '.join(str(data.get('under_finger') or '').split())[:GOAL_MAX]
    verdict, rejected = None, False
    if target is not None and check is not None:
        verdict = check(target)
        on = tip is not None and guide(target, tip)[0] == 'on'
        if verdict in ('no', 'failed') or (verdict == 'unknown' and not on):
            target, rejected = None, True
    state, words = None, ''
    if target is not None and tip is not None:
        state, words = guide(target, tip)
    elif target is None and not rejected and tip is not None and label_matches(under, goal):
        state = 'on'
    return {'panel': data.get('panel') is True, 'target': target, 'label': label or goal, 'tip': tip,
            'state': state, 'words': words, 'check': verdict, 'rejected': rejected,
            'check_failed': verdict == 'failed'}


class PanelMode:
    """LiveLoop kipi: hedef düğmeyi ve parmak ucunu bul, parmağı yönlendir; parmak üzerindeyse "bas" de ve bitir."""
    name = 'panel'
    checks_boxes = True        # LiveLoop hands react() the frame and a model call for the cut-out check

    def __init__(self, goal, instructions=''):
        self.goal = ' '.join((goal or '').split())[:GOAL_MAX]
        self.instructions = instructions
        self.last_said, self.last_said_at = '', None
        self.last_lost_at = None
        self.pending = None        # the instruction seen on the previous frame (said only when it repeats)
        self.unconfirmed = False   # it waits for its second look: also a still frame is looked at
        self.first = True
        self.checked = []          # [(time, box, 'yes' | 'no')] cut-out results, most recent first
        self.track = BoxTrack()    # the last button whose label was read as the wanted one
        self.followed = None       # ... and where it is in this frame
        self.rejects = 0           # frames in a row whose box the cut-out check took away
        self.check_calls = 0
        self.last_check = None     # (label, raw) of the last cut-out call (the eval keeps it)

    def steer(self, text, now):
        goal = parse_goal(text) or ' '.join((text or '').split())[:GOAL_MAX]
        if goal:
            self.goal, self.pending, self.first = goal, None, True
            self.last_said, self.last_said_at = '', None
            self.checked, self.rejects = [], 0
            self.track.clear()

    def checker(self, frame, ask, now):
        """check(box) for read_frame: the cut-out verdict, from a recent result at the same place or one model call."""
        def check(box):
            if self.followed is not None and same_place(self.followed, box):
                return 'yes'   # the button that was read before, where it is now: no second call
            self.checked = [c for c in self.checked if now - c[0] <= CHECK_TTL_S]
            for _, seen, verdict in self.checked:
                if same_place(seen, box):
                    return verdict
            label, raw = ask_label(frame, box, ask)
            self.check_calls += 1
            self.last_check = (label, raw)
            if label is None:
                return 'failed'   # not kept: asked again next frame
            verdict = check_verdict(label, self.goal)
            if verdict in ('yes', 'no'):
                self.checked = ([(now, box, verdict)] + self.checked)[:6]
            if verdict == 'yes':
                self.track.set(frame, box, now)
            return verdict
        return check

    def judge(self, data, now, frame=None, ask=None):
        """read_frame, plus the button that was read a moment ago: when the finger hides its label, Gemma misses the
        button or proposes another one; the followed place (BoxTrack) then stands in for it. Only with a fingertip in
        view, and not when the label Gemma reads under the finger is clearly another button's."""
        check = self.checker(frame, ask, now) if frame and ask is not None else None
        self.followed = self.track.find(frame, now) if check is not None else None
        f = read_frame(data, self.goal, check)
        f['followed'] = False
        if self.followed is None or f['target'] is not None or f['tip'] is None or f['check_failed']:
            return f
        state, words = guide(self.followed, f['tip'])
        under = ' '.join(str(data.get('under_finger') or '').split())[:GOAL_MAX]
        if state == 'on' and check_verdict(under, self.goal) == 'no':
            return f
        return {**f, 'panel': True, 'target': self.followed, 'label': self.goal, 'state': state, 'words': words,
                'rejected': False, 'followed': True}

    def new_gate(self):
        return FrameGate(cells=PANEL_CELLS, cell_still=PANEL_CELL_STILL, anyway_s=PANEL_ANYWAY_S)

    def wants(self, changed, kicked, now):
        """Every frame that changed; a still one only while an instruction waits for its second look ("bas" is never
        said from one look and stillness)."""
        return changed or kicked or self.first or self.unconfirmed

    def request(self):
        prompt = (
            "This photo comes from the wrist camera of a blind person who wants to press "
            + json.dumps(self.goal, ensure_ascii=False) + " on a panel (a lift, an ATM, a kiosk, a keypad, an "
            "appliance). Boxes are [ymin, xmin, ymax, xmax] scaled 0-1000.\n"
            "panel: true if buttons, keys or a touch screen are in view.\n"
            "target_seen: true only if you can clearly see the control they want; target_label: its label exactly as "
            "written on it; target_box: its box (all zeros if not seen).\n"
            "finger_seen: true only if a real human finger is in the photo; finger_box: the finger's box (all zeros "
            "if none).\n"
            "under_finger: the label of the button the fingertip is on, if you can tell even though the finger "
            "hides part of it; otherwise empty.\n"
            f"note: if the control is not in view, one short Turkish sentence (at most {NOTE_MAX_WORDS} words) "
            "saying which labels you can read on the panel; otherwise empty. Never invent a button or a label.")
        prompt += self.instructions or ''
        box = {'type': 'array', 'items': {'type': 'integer'}}
        schema = {'type': 'object', 'properties': {
            'panel': {'type': 'boolean'}, 'target_seen': {'type': 'boolean'}, 'target_label': {'type': 'string'},
            'target_box': box, 'finger_seen': {'type': 'boolean'}, 'finger_box': box,
            'under_finger': {'type': 'string'}, 'note': {'type': 'string'}},
            'required': ['panel', 'target_seen', 'target_label', 'target_box', 'finger_seen', 'finger_box',
                         'under_finger', 'note']}
        return prompt, schema, 140

    def _say(self, text, now, urgent=False, done=False, force=False, hour=None):
        if not force and text == self.last_said and self.last_said_at is not None \
                and now - self.last_said_at < REPEAT_S:
            return []
        self.last_said, self.last_said_at = text, now
        # 'dir': the clock hour of a move ("Yukarı ve sağa kaydır." -> 2), None otherwise (the wristband's dir=N)
        return [{'text': text, 'urgent': urgent, 'done': done, 'goal': self.goal, 'dir': hour}]

    def _lost(self, text, now):
        self.pending = None
        if self.last_lost_at is not None and now - self.last_lost_at < LOST_S and text == self.last_said:
            return []
        self.last_lost_at = now
        return self._say(text, now, force=True)

    def react(self, raw, now, frame=None, ask=None):
        """Gemma's JSON -> what to say. Only what two frames in a row agree on is a direction or "bas".

        frame (the JPEG Gemma saw) and ask(jpeg, prompt, schema, tokens) -> Gemma's JSON text: with both, the proposed
        box is checked on a cut-out (read_frame) and the checked button is followed (judge); without them it stands as
        Gemma gave it."""
        try:
            data = json.loads(raw or '')
        except ValueError:
            return []
        if not isinstance(data, dict):
            return []
        first, self.first = self.first, False
        goal_word = self.goal
        f = self.judge(data, now, frame, ask)
        self.unconfirmed = True   # until this answer is settled below
        if f['rejected']:
            # The box reads as another button: nothing is said from it (it would lead the finger to the neighbour).
            # A failed check (a timeout) says nothing either, and does not ask to move the camera.
            self.pending, self.first = None, first
            if f['check_failed']:
                return []
            self.rejects += 1
            if self.rejects >= 2:
                self.unconfirmed = False
                return self._lost(f'{cap_tr(goal_word)} düğmesinden emin olamadım. Kamerayı biraz uzaklaştır, '
                                  'yazılar görünsün.', now)
            return []
        self.rejects = 0
        target, tip, label = f['target'], f['tip'], f['label']
        if f['state'] == 'on' and target is None:
            # The finger hides the wanted label and Gemma says it is under the finger. Not sure enough for "bas":
            # eval seed 2 had one such frame with the finger on another button. Said hedged; the guide goes on.
            agreed, self.pending = self.pending == ('hidden', ''), ('hidden', '')
            self.unconfirmed = not agreed
            if agreed:
                return self._say(f'Parmağın galiba {goal_word} üzerinde, ama parmağın yazıyı kapatıyor; emin '
                                 'değilim. Parmağını biraz aşağı çekersen yeniden bakarım.', now)
            return []
        self.unconfirmed = False
        if not f['panel'] and target is None:
            return self._lost('Panel görmüyorum. Kamerayı düğmelere doğru tut.', now)
        if target is None:
            note = ' '.join(str(data.get('note') or '').split()[:NOTE_MAX_WORDS])
            text = f'{cap_tr(goal_word)} düğmesini göremiyorum.' + (f' {cap_tr(note)}' if note else '') \
                + ' Kamerayı biraz uzaklaştır.'
            return self._lost(text, now)
        if tip is None:
            self.pending = None
            text = f'{cap_tr(label)} düğmesi görüntünün {where_in_frame(target)}. Parmağını panele koy.'
            return self._say(text, now)
        key = (f['state'], f['words'])
        agreed = self.pending == key
        self.pending = key
        self.unconfirmed = not agreed
        if not agreed and not first:
            return []
        if not agreed:   # the very first frame: say where the button is, not yet which way to move
            return self._say(f'{cap_tr(label)} düğmesini görüyorum. Parmağını tut, yönü söyleyeceğim.', now)
        if f['state'] == 'on':
            return self._say(f'Parmağın {label} üzerinde. Şimdi bas.', now, urgent=True, done=True, force=True)
        return self._say(f'{cap_tr(f["words"])} kaydır.', now, hour=clock_dir(f['words']))
