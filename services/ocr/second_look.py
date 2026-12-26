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


def _judge(sentences, ask, timeout_s):
    try:
        kinds = ask(sentences, timeout_s)
    except Exception as error:  # noqa: BLE001 - no second opinion: the first filter stands alone, as before
        LOG.info('second look: no answer (%s)', type(error).__name__)
        return None
    if not isinstance(kinds, list) or len(kinds) != len(sentences) or any(k not in KINDS for k in kinds):
        return None
    return ['yok' if is_warning(s) else k for s, k in zip(sentences, kinds)]


def apply(scene, ask, profile='yetiskin', timeout_s=DEADLINE_S):
    """A copy of the scene without the sentences that give an all-clear; the scene itself when there is nothing to change."""
    speech = scene_mod.split_sentences(scene.get('speech') or '')
    hazards = [h for h in scene.get('hazards') or () if h]
    sentences = (speech + hazards)[:MAX_SENTENCES]
    kinds = _judge(sentences, ask, timeout_s) if sentences else None
    if not kinds or all(k == 'yok' for k in kinds):
        return scene
    kinds += ['yok'] * (len(speech) + len(hazards) - len(kinds))
    out, neutral = [], []
    for sentence, kind in zip(speech, kinds):
        if kind == 'yok':
            out.append(sentence)
        elif _NEUTRAL_OF[kind] not in neutral:
            neutral.append(_NEUTRAL_OF[kind])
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
