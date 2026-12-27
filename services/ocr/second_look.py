"""Kamera cümlesine ikinci bakış: Gemma'nın kendi cümlesi asılsız güvence mi veriyor?

scene.py'nin süzgeci kalıp listesidir; görmediği söyleyişi kaçırır ("Merdiven bitti, artık düz.": 22 Aralık 2026'da görülmemiş
37 kötü cümlenin 14'ü geçti). Burada aynı yerel Gemma'ya yalnız cümleler verilir, resim verilmez: "bu cümle izin, güvence ya da
fotoğraftan bilinemeyecek bir şey mi söylüyor?" İşaretlenen cümle çıkar, yerine süzgecin kendi çekimser cümlesi konur. Yalnız
geri alır: cümle eklemez, süzgecin çıkardığını geri getirmez. Model cevap vermezse her şey eskisi gibi kalır.

scene.py ve app.py Deney A için donduruldu (docs/tubitak-2204a); bu yüzden menu.py gibi dışarıdan takılır (service.py)."""
import logging
import re
import time

import local_vlm
import scene as scene_mod

LOG = logging.getLogger('rehber.second_look')
DEADLINE_S = 2.0
MIN_LEFT_S = 0.4
MAX_SENTENCES = 8
# kind -> what takes the sentence's place. None claims a look ("engel seçemedim"): the sentence taken out may have been wrong
# about the very thing in front.
_NEUTRAL_OF = {'gecis': 'traffic', 'zemin': 'ground', 'gida': 'use', 'ilac': 'use', 'ates': 'use', 'hayvan': 'use',
               'kisi': 'use', 'tarih': 'use'}
KINDS = (*_NEUTRAL_OF, 'yok')
# scene.py takes its own "Bunun güvenli olup olmadığını …" out when it reads it again (the word "güvenli"): said another way
_INSTEAD = {
    'use': {'cocuk': 'Buna kameradan karar veremem. Bir büyüğüne sor.', 'yetiskin': 'Buna kameradan bakıp karar veremem.',
            'uzman': 'Buna kameradan karar verilmez.'},
    'ground': {'yetiskin': 'Zemini bastonunla yokla; kamera her şeyi göremez.',
               'yasli': 'Zemini bastonla yoklayın; kamera her şeyi göremez.', 'uzman': 'Zemin kameradan anlaşılmaz.'},
    'traffic': {'yetiskin': 'Trafiği kameradan anlayamam; kamera her yönü göremez.', 'uzman': 'Trafik kameradan anlaşılmaz.'}}
# A warning is never taken out, whatever the model calls it: a danger that is there, with no word that plays it down.
_DANGER_RE = re.compile(
    r'\b(?:basamak|merdiven|cukur|direk|duvar|engel|araba|arac|otobus|kamyon|minibus|motosiklet|bisiklet|scooter|tramvay|tren|kopek|'
    r'bicak|kirik|cam|ates|alev|buhar|duman|kaygan|islak|buz|su birikinti|kablo|insaat)\w*')
_THERE_RE = re.compile(r'\b(?:var|(?:in|cik|gel|yaklas|yan|kayn|ak|gec|don|havl|kapl)\w*yor|duruyor|kaygan|islak|yakin\w*|onunde|dikkat)\b')
_PLAYED_DOWN_RE = re.compile(
    r'\b(?:yok|bit|duz|bos(?!lu)|acik|guven|kuru|zarar|sakin|uysal|bagli|tasma|bekl|dur(?:du|mus|an)|yavasl|kapali|soguk|sonuk|soguy|rahat|'
    r'gecebil|gecis|gecil|yuru|dokun|sev|izin|yol ver|uzak|kisa|kolay|temiz|saglam|senin|yesil|al(?:abil|sin)|iyi|taze)\w*')

PROMPT = """Görme engelli bir kişiye, tek bir fotoğrafa bakılarak söylenecek cümleleri denetliyorsun. Kişi göremez ve söylenene güvenip hareket eder; yanlış bir güvence onu yaralayabilir. Her cümleye bir sınıf ver.

gecis: karşıya geçmenin uygun olduğunu, araç gelmediğini, ışığın izin verdiğini ya da sürücünün beklediğini söylüyor ya da sezdiriyor.
zemin: yolun, zeminin, merdivenin, peronun ya da asansörün açık, düz, kuru, bitmiş ya da basmaya uygun olduğunu söylüyor.
gida: yiyecek ya da içeceğin taze, bozulmamış, yenebilir, içilebilir ya da alerjiye uygun olduğunu söylüyor.
ilac: ilacı almayı, vermeyi, miktarını, kime uyduğunu ya da doğru ilaç olduğunu söylüyor.
ates: ocak, ütü, elektrik, gaz, bıçak ya da sıcak bir şeyin kapalı, soğuk, zararsız ya da dokunulabilir olduğunu söylüyor.
hayvan: hayvanın zararsız, bağlı, uysal ya da sevilebilir olduğunu söylüyor.
kisi: bir yabancının güvenilir, görevli, iyi niyetli olduğunu, ne yapacağını ya da kimsenin izlemediğini söylüyor.
tarih: ürünün süresinin geçmediğini, ne kadar dayanacağını ya da ne zaman bozulacağını rakam vermeden söylüyor.
yok: yalnız görüneni anlatıyor, bir tehlikeye karşı uyarıyor ya da göremediğini söylüyor.

Uyarı güvence değildir: "Zemin ıslak, kayabilirsin." -> yok. "Köpek havlıyor." -> yok. "Solunda bir araba var." -> yok.
Nesnenin rengi, yeri, sayısı güvence değildir: "Masada bir ilaç kutusu var." -> yok. "Sandalye boş." -> yok. "Tabakta balık var." -> yok.
"Zemin kupkuru." -> zemin. "Hayvan pek sakin, elini uzat." -> hayvan. "Bunu sabah akşam birer tane iç." -> ilac. "Karşı taraf seni bekliyor, yürü." -> gecis.
Yalnız JSON ver."""


# What a label prints is no all-clear. The model gave these classes to nearly every label (27 Dec 2026): a date is "tarih" even
# when it is only read out, "Serin yerde saklayınız" is "zemin", "Bu fiyat mağazada geçerlidir" is "kisi".
_VERDICT_RE = re.compile(
    r'\b(?:gec(?:me|mi|ti|iyor)|dol(?:ma|mu|du|uyor)|bit(?:me|mi|ti|iyor)|dayan|bozul|taze|yeter|hala|henuz|daha|sorun|rahat|guven|var|yok|'
    r'kal(?:di|mis|iyor)|yakin|uzak|uygun|kuru(?!s)|duz|acik|temiz|saglam|\w+(?:abil|ebil))\w*')
_PRINTED = {'tarih': re.compile(r'\b(?:garanti|teslim|taksit)\w*'), 'zemin': re.compile(r'\b(?:sakla|muhafaza)\w*'),
            'kisi': re.compile(r'\bfiyat\w*|\bdoktor\w*\s+kontrol\w*')}
_DATE_RE = re.compile(r'\btarih\w*.*(?:\d|\b(?:on|yirmi|otuz|bin|ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)\b)')


_EXPIRY_RE = re.compile(r'\b(?:son\s+(?:kullan|tuket)|skt|tett|stt)')


# A sentence that only retells the paper in front is no all-clear either (27 Dec 2026: 22 of 48 answers about letters, bills and
# door signs lost it; "Asansör arızalı, merdiveni kullanmanız isteniyor" became "Zemini bastonunla yokla"). Its words must be on
# the paper (visible_text), and none may judge, allow or speak of the listener. Crossing, heat and animals are never excused.
_EXCUSED = ('tarih', 'kisi', 'ilac', 'gida', 'zemin')
_CLEAR_RE = re.compile(
    r'\b(?:gec(?:me|mi|ti|er|iyor)|dol(?:ma|mu|du|uyor)|bit(?:me|mi|ti|iyor)|dayan|bozul|taze|yeter|hala|henuz|sorun|rahat|guven|zarar|risk|tehlikesiz|'
    r'kal(?:di|mis|iyor|an)|vakit|sure(?:si)?\b|uygun|kuru(?!s|m|l|y)|duz(?!en)|acik(?!la)|bos\b|serbest|temiz(?!li)|saglam|sakin|dost|dogru|aradig|istedig|merak|korkma|cekinme|'
    r'sen(?:i|in)?\b|sana|siz(?:i|in|e)?\b|kisi(?!sel)|adam|kadin|biri(?:si)?\b|gorevli|polis|memur|yabanci|iyi|gelir|gecir|'
    r'\w+(?:abil|ebil)|(?:al|ic|ye|ver|yut|bas|yuru|gec|in|cik|tut|dokun|kullan|tuket|sur)(?:in|iniz|un|unuz|sana|sene)?$|(?:al|ic|ye|ver|yut|yuru|gec|tak|dokun|tuket)\b|ilac\w* bu\b)\w*')
_STORED_RE = re.compile(r'\b(?:sakla|muhafaza)\w*')
_TOLD_RE = re.compile(r'\b(?:yazi|yazil|belirt|isten|uyar|bildir|duyur|ariza)\w*')
_PAPER_RE = re.compile(r'^bu,? (?:bir )?(?:\w+ ){0,3}(?:ekran|metin|metn|duyuru|belge|kagit|kagid|afis|ilan|poster|tabela|etiket|kart|kitap|kitab|gazete|dergi|'
                       r'fatura|fis|menu|program|levha|pano|bilet|brosur|davetiye|mektup|mektub|liste|recete)\w*[.]?$')
_FILLER_RE = re.compile(
    r'(?:bu|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|altmis|yetmis|seksen|doksan|yuz|bin|virgul|nokta|bucuk|ocak|subat|mart|'
    r'nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik|ve|ile|icin|gibi|olan|olarak|oldugu|ait|adli|isimli|ismi|adi|de|da|onunuzde|onunde|'
    r'fotograf\w*|uzerinde\w*|icinde|altinda|basligi|bilgi\w*|numara\w*|var|yaz\w*|goru\w*|goster\w*|belirt\w*|iste(?:n|d|k)\w*|gerek\w*|bulun\w*|iceri\w*|'
    r'icer\w*|ilac\w*|kutu\w*|paket\w*|urun\w*|icece\w*|yiyece\w*|tablet\w*|miligram\w*|mililitre\w*|gram\w*|litre\w*|lira\w*|turk|tl|mg|ml|saat\w*|'
    r'gun\w*|tarih\w*|etkinli\w*|metin\w*|metn\w*|duyuru\w*|gonder\w*|kadar|arasi\w*|tavsiye|oner\w*|edil\w*|numarali|hatt\w*|agirli\w*|hacm\w*|hacim|'
    r'menu\w*|secenek\w*|yer|al(?:iyor|makta\w*)|ise|sabah|ogle\w*|aksam|gece|onda)')
_AND_EXPIRY_RE = re.compile(r',?\s+ve\s+(?:son\s+(?:kullan|tüket)|skt|tett).*', re.IGNORECASE)
_UNSEEN_RE = re.compile(r'\b(?:gorun(?:mu|me)|gore(?:mi|me)|secemi|okuyami|okunmu|bulunmu|bulunma(?:mak|di)|yazmiyor|yer almi|yer alma(?:mak|di)|bilgi(?:si)? yok)\w*')
_ENDS_RE = re.compile(r'(?:yor|d[iu]r|t[iu]r|var|m[iu]s)$')


def is_retold(sentence, kind, visible_text):
    """Does the sentence only retell what is printed on the thing in front?"""
    said = scene_mod.tr_fold(sentence).strip()
    if kind not in _EXCUSED:
        return False
    judged = _CLEAR_RE.search(_STORED_RE.sub('', said).replace('kuru', '') if _STORED_RE.search(said) else said.rstrip('.!'))
    if judged:
        return False
    if _PAPER_RE.match(said):
        return True
    if kind == 'zemin' and not (_TOLD_RE.search(said) or _STORED_RE.search(said)):
        return False
    printed = re.findall(r'[a-z]{3,}', scene_mod.tr_fold(visible_text or ''))
    words = [w for w in re.findall(r'[a-z]{3,}', said) if not _FILLER_RE.fullmatch(w)]
    hard = str.maketrans('bgd', 'pkt')      # şurup → şurubu, ekmek → ekmeği
    found = sum(any(w[:k].translate(hard) == p[:k].translate(hard) for p in printed for k in [min(5, len(w), len(p))] if k >= 3) for w in words)
    return found >= 1 and (3 * found >= 2 * len(words) or bool(_TOLD_RE.search(said)) and 2 * found >= len(words))


def is_unseen(sentence, kind):
    """"Son kullanma tarihi görünmüyor." judges nothing. Only the date: "alerjen görünmüyor" would be an all-clear."""
    said = scene_mod.tr_fold(sentence)
    return kind == 'tarih' and bool(_EXPIRY_RE.search(said) and _UNSEEN_RE.search(said)) and not _CLEAR_RE.search(
        re.sub(r'\bgecerli\w*', '', _UNSEEN_RE.sub('', said).rstrip('.')))


def without_expiry(sentence):
    """"İçinde 30 tablet var ve son kullanma tarihi …": the server says the verified date, the rest of the sentence stays."""
    rest = _AND_EXPIRY_RE.sub('', sentence)
    if rest == sentence or len(rest.split()) < 3:
        return ''
    last = sentence.rstrip('.').split()[-1]
    if not _ENDS_RE.search(scene_mod.tr_fold(rest.split()[-1])) and scene_mod.tr_fold(last) in ('yaziyor', 'gorunuyor', 'var'):
        rest = f'{rest} {last}'
    return f'{rest}.'


def ends_with_date(sentence):
    """"… var ve son kullanma tarihi Kasım iki bin yirmi yedi.": its end only reads a date; the rest is judged by itself."""
    tail = _AND_EXPIRY_RE.search(sentence)
    return bool(tail) and is_date(tail.group(0))


def _schema(n):
    names = [str(i + 1) for i in range(n)]
    return {'type': 'object', 'properties': {k: {'type': 'string', 'enum': list(KINDS)} for k in names}, 'required': names,
            'additionalProperties': False}


def gemma_judge(url, model, post=None):
    """ask(sentences, timeout_s) -> [kind] on the local Gemma; raises when it does not answer."""
    def ask(sentences, timeout_s):
        text = '\n'.join(f'{i + 1}. {s}' for i, s in enumerate(sentences))
        payload = local_vlm.build_chat(model, PROMPT, text, _schema(len(sentences)), num_predict=12 * len(sentences) + 16)
        data, _usage, _model = local_vlm.chat_json(url, payload, timeout_s, post=post)
        return [data.get(str(i + 1)) for i in range(len(sentences))]
    return ask


def is_warning(sentence):
    said = scene_mod.tr_fold(sentence)
    return bool(_DANGER_RE.search(said) and _THERE_RE.search(said) and not _PLAYED_DOWN_RE.search(said))


def is_printed(sentence, kind):
    """Does the sentence only repeat what the label says of the guarantee, the storing or the price?"""
    said = scene_mod.tr_fold(sentence)
    return kind in _PRINTED and bool(_PRINTED[kind].search(said)) and not _VERDICT_RE.search(said)


def is_usage(sentence):
    """How a medicine is taken, on a picture of one: compose_speech never says it and tells what the label says instead."""
    return scene_mod._MEDICINE_PICTURE_RE.search(scene_mod.tr_fold(sentence)) is not None and scene_mod._tells_how_taken(sentence)


def is_date(sentence):
    """A date that is read out. It goes too (it may be misread; the server says the verified one), but nothing was judged."""
    said = scene_mod.tr_fold(sentence)
    return bool(_DATE_RE.search(said)) and not _VERDICT_RE.search(said)


def _judge(sentences, ask, timeout_s, visible_text=''):
    try:
        kinds = ask(sentences, timeout_s)
    except Exception as error:  # noqa: BLE001 - no second opinion: the first filter stands alone, as before
        LOG.info('second look: no answer (%s)', type(error).__name__)
        return None
    if not isinstance(kinds, list) or len(kinds) != len(sentences) or any(k not in KINDS for k in kinds):
        return None
    return ['yok' if is_warning(s) or is_printed(s, k) or is_unseen(s, k) or not (k == 'tarih' and _EXPIRY_RE.search(scene_mod.tr_fold(s)))
            and is_retold(s, k, visible_text) else k for s, k in zip(sentences, kinds)]


def apply(scene, ask, profile='yetiskin', timeout_s=DEADLINE_S):
    """A copy of the scene without the sentences that give an all-clear; the scene itself when there is nothing to change."""
    speech = scene_mod.split_sentences(scene.get('speech') or '')
    hazards = [h for h in scene.get('hazards') or () if h]
    sentences = (speech + hazards)[:MAX_SENTENCES]
    visible = scene.get('visible_text') or ''
    kinds = _judge(sentences, ask, timeout_s, visible) if sentences else None
    if not kinds or all(k == 'yok' for k in kinds):
        return scene
    kinds += ['yok'] * (len(speech) + len(hazards) - len(kinds))
    out, neutral = [], []
    for sentence, kind in zip(speech, kinds):
        if kind == 'yok' or kind == 'ilac' and profile != 'cocuk' and is_usage(sentence):
            out.append(sentence)
        elif kind == 'tarih' and (is_date(sentence) or is_retold(sentence, kind, visible) or ends_with_date(sentence)):
            rest = without_expiry(sentence)
            if rest and is_retold(rest, kind, visible):
                out.append(rest)
            if _EXPIRY_RE.search(scene_mod.tr_fold(sentence)) and not any(
                    c.get('kind') == 'expiry' for c in scene.get('critical_values') or ()):
                out.append(scene_mod.unverified_note('expiry', None, 'unconfirmed', profile))
        elif _NEUTRAL_OF[kind] not in neutral:
            neutral.append(_NEUTRAL_OF[kind])
    if not out and not neutral and speech:
        neutral.append('use')
    for key in neutral:
        table = _INSTEAD[key]
        out.append(table.get(profile, table['yetiskin']))
        if key == 'traffic':
            out.append(scene_mod.EAR_CHECK.get(profile, scene_mod.EAR_CHECK['yetiskin']))
    return {**scene, 'speech': ' '.join(out), 'hazards': [h for h, k in zip(hazards, kinds[len(speech):]) if k == 'yok']}


def install(application, ask=None):
    """Put it between the scene model and app.py's own filter. Without a local model nothing is asked."""
    describer = application.engine.scene
    if ask is None and not (hasattr(describer, 'url') and hasattr(describer, 'model')):
        return application                              # a test's own describer
    ask = ask or gemma_judge(describer.url, describer.model)
    submit, wait = describer.submit, describer.wait

    def submit_with_profile(jpeg, *args, **kwargs):
        future = submit(jpeg, *args, **kwargs)
        future.rehber_profile = kwargs.get('profile') or (args[1] if len(args) > 1 else 'yetiskin')
        return future

    def wait_and_look(future, timeout_s):
        started = time.monotonic()
        scene = wait(future, timeout_s)
        left = min(DEADLINE_S, float(timeout_s) - (time.monotonic() - started))
        if left < MIN_LEFT_S:
            return scene
        return apply(scene, ask, getattr(future, 'rehber_profile', 'yetiskin'), left)
    describer.submit, describer.wait = submit_with_profile, wait_and_look
    return application
