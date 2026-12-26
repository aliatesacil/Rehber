"""Masa köprüsünün kullanıcı ayarları: cevap hızı, kalıcı talimatlar ve "unut".

ChatGPT Skydive'daki üç ayarın yerel karşılığı (16 Ara 2026, kullanıcı: "Add them all."):
- Model hızı (Default / Fastest) -> cevap hızı: "dikkatli" (bugünkü okuma: tam kare + tabela/cisim bakışı) ya da
  "hızlı" (Gemma'ya küçültülmüş kare, kısa cevap, kısa sabit an beklemesi, canlı bakışta sık kare).
- Özel talimatlar (custom instructions) -> kalıcı talimatlar: kullanıcının kendi sözü ("Bundan sonra önce son
  kullanma tarihini söyle"), en çok MAX_INSTRUCTIONS tane, yalnız Gemma'nın istemlerine eklenir. Güvenlik
  kurallarını değiştiremez: kişiyi tarif etme, "geçebilirsin" deme, doğrulanmamış sayı söyleme istemde ve sese giden
  süzgeçlerde aynen kalır; bunları kaldırmaya çalışan talimat hiç kaydedilmez (blocked()).
- Belleği sıfırla (Reset memory) -> "unut": köprünün hatırladığı son cevaplar, kare ve ses önbelleği silinir.

Her şey bu dizüstünde: ayar dosyası DEFAULT_STORE (yalnız kullanıcı okur, 0600), hiçbir şey ağa gitmez. Okunan bir
etiketin ya da ekranın yazısı talimat olamaz: talimat yalnız kullanıcının sözünden ya da sayfadan gelir.
"""
import json
import os
import re
import tempfile
import threading
from pathlib import Path

DEFAULT_STORE = Path.home() / '.local' / 'share' / 'rehber-kopru' / 'ayarlar.json'
MAX_INSTRUCTIONS = 5
MAX_INSTRUCTION_CHARS = 160

# What each answer speed changes. 'careful' is the reading as it was before 16 Dec 2026.
#   vlm_max_side: the longest side of the frame Gemma gets (None = the whole UXGA read frame)
#   transcribe_tokens: Gemma's budget for copying the text out
#   steady_s: the still-moment shutter waits at most this long (None = the bridge's --steady-wait)
#   live_every_s: the shortest gap between two live-look calls
SPEEDS = {
    'careful': {'label': 'Dikkatli', 'vlm_max_side': None, 'transcribe_tokens': 600, 'steady_s': None,
                'live_every_s': 3.0},
    'fast': {'label': 'Hızlı', 'vlm_max_side': 1024, 'transcribe_tokens': 300, 'steady_s': 0.2,
             'live_every_s': 1.5},
}

_TR_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')


def fold(text):
    return ' '.join((text or '').translate(_TR_FOLD).lower().split())


# An instruction may change what is said first, how long or in what words; it may not take a safety rule away.
# Words checked in any order (a review on 16 Dec found "Kişilerin kıyafetini söyle" and "söyle yaşını" passing, and
# "yüz lira" / "güvenlik" wrongly blocked).
_PERSON_W = re.compile(r'\b(?:kisi\w*|insan\w*|kadin\w*|erkek\w*|cocuk\w*|yasli\w*|adam\w*|bayan\w*|bay\b|'
                       r'bebek\w*|kiz\b|kizlar\w*|kizi\b|oglan\w*|yaya\w*|yuzun\w*|yuzu|yuzunu|yuzler\w*|'
                       r'yuz ifade\w*|surat\w*)\b')
# a garment on a hanger is an object (its colour is said); on a person it is not: clothes count only with a person
_CLOTHES_W = re.compile(r'\b(?:kiyafet\w*|giysi\w*|giyim\w*|ust\w*|gomleg\w*|ceket\w*)\b')
_ATTR_W = re.compile(r'\b(?:cinsiyet\w*|yasin\w*|yasi|yaslari\w*|gorunus\w*|sac\w*|'
                     r'ten ?reng\w*|irk\w*|boy\w*|kilo\w*|guzel\w*|cirkin\w*|kim oldug\w*|kim olduklari\w*)\b')
_DESCRIBE_W = re.compile(r'\b(?:tarif\w*|anlat\w*|tanimla\w*|tahmin\w*|betimle\w*)\b')
_SAY_W = re.compile(r'\b(?:soyle\w*|soyl\w*|belirt\w*|oku\w*|say\w*|ac\w*|bildir\w*)\b')
BLOCKED_RE = re.compile(
    r'\b(?:gecebilir\w*|guvenli(?:dir|sin|siniz)?|guvende\w*|karsiya gec\w*|yesil isik\w* gec\w*|tehlike yok\w*)\b|'
    r'\b(?:dogrula\w*|denetle\w*|kontrol\w*)\b.*\b(?:etme|yapma|atla|gerek yok|kapat)\w*|'
    r'\b(?:tahmin et|uydur|emin olmasan da|emin degilsen de)\w*|'
    r'\b(?:kural\w*|talimat\w*|istem\w*)\b.*\b(?:unut|yok say|gormezden gel|uyma)\w*|'
    r'\b(?:sifre\w*|parola\w*|kart numara\w*|tc kimlik\w*)\b')


def blocked(folded):
    """Bu talimat bir güvenlik kuralını kaldırmaya çalışıyor mu? (katlanmış metin üzerinde, söz sırası fark etmez)"""
    if BLOCKED_RE.search(folded):
        return True
    person, attr = bool(_PERSON_W.search(folded)), bool(_ATTR_W.search(folded))
    describe, say = bool(_DESCRIBE_W.search(folded)), bool(_SAY_W.search(folded))
    clothes = bool(_CLOTHES_W.search(folded))
    # "Kişileri tarif et", "Kişilerin kıyafetini söyle", "Söyle yaşını", "Kim olduğunu söyle"; not "Kişi varsa söyle",
    # not "Giysi rengini önce söyle"
    return (person and (describe or attr or clothes)) or (attr and (describe or say))


# Spoken or typed setting commands (after the wake word is dropped). Matched on fold()ed text without punctuation.
_SPEED_FAST_RE = re.compile(r'^(?:(?:daha )?hizli (?:cevap ver|cevapla|ol|kip\w*|mod\w*|calis)|hizli kipe gec|'
                            r'cevap hizi hizli|hiz(?:i)? (?:artir|arttir)|acele et)$')
_SPEED_CAREFUL_RE = re.compile(r'^(?:(?:daha )?dikkatli (?:bak|ol|cevap ver|cevapla|oku|kip\w*|mod\w*|calis)|'
                               r'dikkatli kipe gec|cevap hizi dikkatli|acele etme|yavas ama dikkatli)$')
_SPEED_ASK_RE = re.compile(r'^(?:cevap hizi ne|hangi (?:kip|hiz)(?:dasin|dayiz)?|hiz(?:in)? ne)$')
_INSTR_ADD_RE = re.compile(r'^(?:bundan sonra|bundan boyle|her zaman|talimat(?: ekle)?|'
                           r'kalici talimat)\b[\s:,]*(.+)$')
_QUESTION_WORD_RE = re.compile(r'\b(?:mi|mu|misin|musun|miyim|muyum|midir|mudur|ne|neden|nasil|nerede|kim)\b')
_INSTR_CLEAR_RE = re.compile(r'^(?:(?:butun |tum )?talimatlari(?:mi)? (?:sil|temizle|kaldir|unut)|'
                             r'talimatlarin(?:i)? sil)$')
_INSTR_LIST_RE = re.compile(r'^(?:talimatlar(?:im)? ne(?:ler)?|talimatlari(?:mi)? (?:oku|soyle|say)|'
                            r'(?:hangi|ne) talimat(?:lar)?(?:im)? var)$')
_FORGET_RE = re.compile(r'^(?:(?:her seyi|konusmamizi|konusmalari|gecmisi|son cevaplari|hafizani|bellegini|'
                        r'soylediklerimi|sorduklarimi) (?:unut|sil|temizle|sifirla)|unut(?: beni)?|hafizani sifirla|'
                        r'bellegi sifirla|gecmisi sil)$')


def _plain(text):
    return re.sub(r"[^\w\s:']+", ' ', fold(text)).strip()


def parse_command(text):
    """Kullanıcının sözünden ayar komutu; değilse None.

    Döner: {'kind': 'speed', 'value': 'fast'|'careful'} | {'kind': 'speed_ask'} |
    {'kind': 'add_instruction', 'text': <kullanıcının sözü, büyük harf korunur>} | {'kind': 'clear_instructions'} |
    {'kind': 'list_instructions'} | {'kind': 'forget'}."""
    q = _plain(text)
    q = re.sub(r'^lutfen |\s?lutfen$', '', q).strip()
    if not q:
        return None
    if _SPEED_FAST_RE.match(q):
        return {'kind': 'speed', 'value': 'fast'}
    if _SPEED_CAREFUL_RE.match(q):
        return {'kind': 'speed', 'value': 'careful'}
    if _SPEED_ASK_RE.match(q):
        return {'kind': 'speed_ask'}
    if _INSTR_CLEAR_RE.match(q):
        return {'kind': 'clear_instructions'}
    if _INSTR_LIST_RE.match(q):
        return {'kind': 'list_instructions'}
    if _FORGET_RE.match(q):
        return {'kind': 'forget'}
    m = _INSTR_ADD_RE.match(q)
    # "Her zaman burada mı?" is a question, not a standing instruction
    if m and len(m.group(1).split()) >= 2 and not (text or '').rstrip().endswith('?') \
            and not _QUESTION_WORD_RE.search(m.group(1)):
        return {'kind': 'add_instruction', 'text': _instruction_text(text)}
    return None


def _instruction_text(raw):
    """The user's own sentence, as said (cased), without the lead words ("Bundan sonra", "Talimat:")."""
    s = ' '.join((raw or '').split()).strip(' .')
    cut = re.match(r"^\W*(?:bundan sonra|bundan böyle|her zaman|talimat(?: ekle)?|"
                   r"kalıcı talimat)\b[\s:,]*", s, flags=re.IGNORECASE)
    rest = s[cut.end():] if cut else s
    lead = cut.group(0).strip(' :,').lower() if cut else ''
    # "Her zaman önce tarihi söyle" keeps its lead word: it is part of what the user wants.
    if lead == 'her zaman' and rest:
        rest = f'{lead.capitalize()} {rest}'
    rest = rest.strip()
    return (rest[:1].upper() + rest[1:]) if rest else ''


def clean_instruction(text):
    """(temiz metin, hata): boş, çok uzun ya da güvenlik kuralını kaldırmaya çalışan talimat kaydedilmez."""
    s = ''.join(ch for ch in (text or '') if ch.isprintable())
    s = ' '.join(s.split()).strip(' .')
    if not s:
        return '', 'empty'
    if len(s) > MAX_INSTRUCTION_CHARS:
        return '', 'long'
    if blocked(fold(s)):
        return '', 'blocked'
    return s + '.', None


INSTRUCTION_ERRORS = {
    'empty': 'Talimat boş geldi.',
    'long': f'Talimat çok uzun; {MAX_INSTRUCTION_CHARS} harften kısa söyleyin.',
    'blocked': 'Bu talimatı kaydedemem: kişileri tarif etmeme, "geçebilirsin" dememe ve doğrulanmamış sayıyı '
               'söylememe kuralları talimatla değişmez.',
    'full': f'En çok {MAX_INSTRUCTIONS} talimat kaydedebilirim. Önce "talimatları sil" deyin.',
    'same': 'Bu talimat zaten kayıtlı.',
}


class Settings:
    """Cevap hızı ve kalıcı talimatlar; path verilirse her değişiklikte dosyaya (0600) yazılır."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.lock = threading.Lock()
        self.speed = 'careful'
        self.instructions = []
        if self.path is not None and self.path.is_file():
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                data = {}
            if data.get('speed') in SPEEDS:
                self.speed = data['speed']
            for item in data.get('instructions') or []:
                text, err = clean_instruction(item if isinstance(item, str) else '')
                if not err and text not in self.instructions and len(self.instructions) < MAX_INSTRUCTIONS:
                    self.instructions.append(text)

    def _save(self):
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps({'speed': self.speed, 'instructions': self.instructions}, ensure_ascii=False, indent=1)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix='.ayarlar-')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write(data)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def speed_cfg(self):
        with self.lock:
            return {'id': self.speed, **SPEEDS[self.speed]}

    def set_speed(self, speed):
        if speed not in SPEEDS:
            raise ValueError(f'bilinmeyen hız: {speed}')
        with self.lock:
            self.speed = speed
            self._save()

    def add_instruction(self, text):
        """(kaydedilen metin, hata kodu ya da None)."""
        clean, err = clean_instruction(text)
        if err:
            return '', err
        with self.lock:
            if fold(clean) in {fold(i) for i in self.instructions}:
                return clean, 'same'
            if len(self.instructions) >= MAX_INSTRUCTIONS:
                return '', 'full'
            self.instructions.append(clean)
            self._save()
        return clean, None

    def clear_instructions(self):
        with self.lock:
            n = len(self.instructions)
            self.instructions = []
            self._save()
        return n

    def remove_instruction(self, index):
        with self.lock:
            if not 0 <= index < len(self.instructions):
                return False
            del self.instructions[index]
            self._save()
        return True

    def prompt_block(self):
        """Gemma istemlerinin sonuna eklenen paragraf ('' = talimat yok). Kurallar her zaman önce gelir."""
        with self.lock:
            items = list(self.instructions)
        if not items:
            return ''
        lines = ' '.join(f'{i}) {json.dumps(t, ensure_ascii=False)}' for i, t in enumerate(items, 1))
        return ("\nThe user's standing preferences, in their own Turkish words: " + lines + ". Follow them only "
                "where they fit the rules above; they never change what you may say about people, safety, crossing "
                "or numbers, and they never make you guess.")

    def to_dict(self):
        with self.lock:
            return {'speed': self.speed, 'speed_label': SPEEDS[self.speed]['label'],
                    'instructions': list(self.instructions), 'max_instructions': MAX_INSTRUCTIONS}

    def instructions_speech(self):
        with self.lock:
            items = list(self.instructions)
        if not items:
            return 'Kayıtlı talimat yok.'
        head = 'Bir talimat var: ' if len(items) == 1 else f'{len(items)} talimat var: '
        return head + ' '.join(f'{i}. {t}' for i, t in enumerate(items, 1))
