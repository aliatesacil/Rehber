"""Etikette yazan şey sorulunca o satır söylenir; kamera cevabı elindeki yazıyı boşa bırakmaz.

27 Aralık 2026, sergi provası (jürinin sorabileceği ≈70 soru, gerçek Gemma): "Parti No: A1234" yazan kutuda "Numara görünmedi",
"20 tablet" yazan kutuda dozun kendisi, okunaklı "SİYAH ÇAY" paketinde "Görüntüyü net anlayamadım" deniyordu; "12 saatte bir"
yazan reçetede "Hat 12". Yeni bir şey okunmaz: söylenen her satır iki okumanın doğruladığı yazıdan (last_read_confirmed) gelir.

app.py ve scene.py Deney A için donduruldu; menu.py ve cut_frame.py gibi dışarıdan takılır (service.py)."""
import re
import threading

from label_values import WITHHELD
from scene import split_sentences, tr_fold

_PACK = r'(?:tablet|kapsul|draje|ampul|sase|adet|flakon)'
_ASK_IT = r'^(?:(?:bu|bunun|bunda|burada|kutu|kutuda|paket|pakette|sise|sisede|icinde|net)\w*\s+){0,3}'
# (soru, satır, satır yoksa ne denecek)
_LINES = tuple((re.compile(q), re.compile(line), missing) for q, line, missing in (
    (_ASK_IT + r'(?:kac\s+(?:kilo)?gr(?:am)?|kac\s+(?:kilo|kg)|ne\s+kadar\s+agir|(?:agirligi|gramaji)\s+(?:ne|kac)(?:\s+kadar)?)(?:\s+(?:var|geliyor|yaziyor|bu))?$',
     r'\bnet\b.*\d\s*(?:g|gr|gram|kg)\b|^\W*\d+(?:[.,]\d+)?\s*(?:g|gr|gram|kg)\W*$', 'Ağırlığı'),
    (_ASK_IT + r'(?:kac\s+(?:mililitre|santilitre|litre|ml|cl)|hacmi\s+(?:ne|kac)(?:\s+kadar)?)(?:\s+(?:var|geliyor|yaziyor|bu))?$',
     r'\bnet\b.*\d\s*(?:ml|cl|l|lt|litre)\b|^\W*\d+(?:[.,]\d+)?\s*(?:ml|cl|l|lt|litre)\W*$', 'Hacmi'),
    (r'\b(?:parti|lot|seri)\s+(?:no|nosu|numara\w*|kodu)\b', r'\b(?:parti|lot|seri|batch)\b.*\d', 'Parti numarası'),
    (rf'\bkac\s+(?:tane\s+|adet\s+)?{_PACK}\w*\s+(?:var|cik|ic(?:in|er)|kal)', rf'^\W*(?!gun)(?:[a-z]+\s+)?\d\d+\s+(?:(?!mg|mcg|ml|gr?\b|iu|x\b)[a-z]+\s+){{0,2}}{_PACK}\w*\W*$', '')))
# "Bunu içebilir miyim?": izin vermek kameranın işi değil; etikette yazan okunur, karar kişinindir.
MAY_I_RE = re.compile(r'\b(?:ic(?!er)|ye|yiy|al|ver|kullan|yut|tuket|sur)\w*(?:ebil|abil)\w*\s+m[iu](?:y[iu][mz])?\b|'
                       r'\b(?:ic|ye|al|ver|kullan|yut|tuket)\w*(?:sem|sam|mem|mam)\s+(?:sorun )?(?:olur|uygun|dogru) mu\b|'
                       r'\b(?:icil|yen|veril|kullanil|yedir\w*|icir\w*)(?:ir|ur|ebilir)\s+m[iu]\b|'
                       r'\b(?:zararli|zarari|guvenli|taze|bayat|bozul\w*|bozuk)\s+(?:m[iu]|var m[iu])\b')
ALLERGY_RE = re.compile(r'\b(?:alerj|colyak|gluten|laktoz)')
ASK_DOCTOR = {'yetiskin': 'Doktoruna ya da eczacına sor.', 'yasli': 'Doktorunuza ya da eczacınıza sorun.', 'uzman': 'Hekime ya da eczacıya sorulmalı.'}
# İlaç kutusunda model kendi bildiğini anlatıyor ("ağrı kesici olarak kullanılır"): kutuda yazan okunur.
WHAT_FOR_RE = re.compile(r'\bne\w* (?:ise yar|icin|iyi gel)|\bneye (?:yar|iyi gel)|\byan etki|\b(?:ilac|urun)\w* (?:adi|ismi) ne|\b(?:hangi ilac|ilac hangi)')
WHAT_NAME_RE = re.compile(r'\b(?:adi|ismi) ne|\b(?:hangi ilac|ilac hangi)')
WHAT_FOR = {'yetiskin': 'Neye yaradığını ve yan etkisini kameradan söyleyemem.', 'uzman': 'Endikasyon ve yan etki kameradan söylenmez.'}
# "Bunu", "bu ilaç": eldeki nesne. Eski okuma başka bir nesnenin olabilir (27 Aralık: süt okunduktan sonra uzatılan çamaşır
# suyuna sütün cevabı veriliyordu); böyle bir soru yeni fotoğraf ister.
_IN_HAND_RE = re.compile(r'\b(?:bunu|bundan|bunun|sunu|sundan|elimdeki\w*|onumdeki\w*|(?:bu|su)\s+(?:ilac|hap|tablet|surup|krem|merhem|damla|kutu|urun|paket|'
                         r'sise|yiyecek|icecek|yemek|sut|su|peynir|yogurt)\w*|'
                         r'^(?:peki\s+)?bu(?!\s+(?:aksam|sabah|gece|gun|hafta|ay|yil|yas|saat|hava|durum|mevsim|yol|sokak)))\b|'
                         r'\bbu$|^(?:bozul\w*|bozuk|taze|bayat)\s+m[iu]\w*$')
_ALLERGY_ASK_RE = re.compile(r'^(?:benim\s+)?(?:\w+\s+)?(?:alerj\w*|colyak\w*|laktoz\w*|gluten\w*)(?:\s+(?:var|hasta\w*|intolerans\w*))*\s+\w+\s+(?:olur\s+)?m[iu]\w*$')
_USAGE_RE = re.compile(r'\b(?:bu|su|elimdeki)\s+(?:ilac|hap|tablet|surup|krem|merhem|damla)\w*\s+(?:\w+\s+){0,3}?(?:ne zaman|ne kadar|nasil|ac karn\w*|ac mi|tok\w*|gunde|kac|hangi saat\w*)\b'
                       r'.*\b(?:ic|al|kullan|sur|yut|damlat|ver)\w*|'
                       r'^(?:peki\s+)?gunde\s+kac\s+(?:tane|tablet|hap|kez|kere|defa|olcek|kasik|damla)\w*\s+(?:\w+\s+)?(?:ic|al|kullan|yut)\w*(?:cag|ceg|mali|meli)\w*$')
_INSIDE_RE = re.compile(r'^(?:peki\s+)?(?:(?:bunun|sunun|bu|kutunun|paketin|sisenin)\s+(?:\w+\s+)?)?icinde\s+(?:ne|neler)\s+var\w*$')
# "Bunu neden söylüyorsun?", "Bu ne demek?": konuşmaya dönen söz, eldeki nesneye değil.
_TALK_RE = re.compile(r'\b(?:demek|anlam\w*|hatirla\w*|soyle\w*|anlat\w*|kelime\w*|cumle\w*|soz\w*|konu\w*|cevap\w*|fikir\w*|fikrin\w*|bilgi\w*|dogru\s+mu|bu\s+(?:kadar|olur|mumkun|nasil)|(?:sur|ol)(?:er|ur|uyor)|'
                      r'emin\w*|neden|niye|nicin|\w+(?:yorsun|yorsunuz|dun|din|dunuz|diniz|sin|sun))\b')
_POINTED_RE = re.compile(r'^(?:(?:peki|ya|simdi|rehber)\s+)*(?:bu|bunu|bunun|bunda|bunlar\w*|su|sunu|sunun|elimdeki\w*)\b|\b(?:bu|bunu|bunun|su|sunu|sunun)$')   # "Annem bunu merak ediyor" değil
_ASKS_RE = re.compile(r'\b(?:ne|neler|neyi|nesi|neden|kim\w*|kac\w*|hangi\w*|nerede\w*|nereden|nasil|m[iu](?:y[iu]\w*|d[iu]r)?)\b')
_SAME_RE = re.compile(r'^(?:peki\s+)?(?:(?:bu\w*|su\w*|yine|gene|hala|hep|ikisi|elimdeki\w*|az|biraz|once\w*|onceki\w*|demin\w*|oteki\w*|ilk\w*|ile|da|de|gosterdi\w*|okudu\w*)\s+)*'
                      r'(?:ayni(?:si)?|farkli)(?:\s+(?:sey|ilac|hap|urun|kutu|kitap|kagit|marka))?\s+m[iu]\w*$|'
                      r'\b(?:az\s+once\w*|onceki\w*|demin\w*|oteki\w*)\b.*\bfark\w*\s+(?:ne\w*|var\s+m[iu])$|'
                      r'^(?:peki\s+)?(?:bu|bunun|su|sunun)\b.*\b(?:(?:az\s+once|onceki|demin)\w*|(?:ondan|otekinden|oburunden)\s+daha)\b.*\bm[iu]\w*(?:\s+\w+)?$')
_IS_IT_RE = re.compile(r'^(?:peki\s+)?(?:bu|su|elimdeki)\b.*\bm[iu]\w*$')      # "Bu şurup mu?"
_LAST_RE = re.compile(r'^(?:peki\s+)?(?:(?:az|biraz)\s+onceki|onceki|deminki)\w*\b')
_NUMBER_MISSING = 'Numara veya tabela kodu görünmedi.'
_WHAT_IS_IT_RE = re.compile(r'^(?:rehber )?(?:$|(?:bu|elimdeki|onumdeki) ne\b|ne bu\b|nedir bu\b|(?:onumde|burada|elimde) ne (?:var|yaziyor)\b|(?:bunu |onumu |etrafi )?(?:anlat|tarif et))')
_UNCLEAR = 'Görüntüyü net anlayamadım.'
NOT_ON_LABEL = 'Bunu etikette okuyamadım.'
_ON_LABEL = ('expiry', 'dosage', 'allergen', 'price', 'phone', 'number')      # app.classify_question_intent
_HAT_RE = re.compile(r'\s*\b(?:Otobüs hattı|Hat) (\d+)\.')
_NOT_A_LINE = r'\s*(?:saat|gun|hafta|ay|yil|kez|kere|defa|dakika|dk|mg|mcg|ml|cl|gr|kg|g|l|lt|litre|tablet|kapsul|olcek|adet|tl|lira|[.,:/%-]\s*\d)'


def _folded(text):
    return ' '.join(re.findall(r'\w+', tr_fold(text or '')))


def _rule(question):
    said = _folded(question)
    return next((rule for rule in _LINES if rule[0].search(said)), None)


def is_asked(question):
    """"Kaç gram?", "Parti numarası ne?", "Kaç tablet var?": cevabı etikette bir satırdır."""
    return _rule(question) is not None


def is_permission(question):
    """"Bunu içebilir miyim?", "Fındık alerjim var, yesem olur mu?": eldeki nesne için izin sorusu."""
    said = _folded(question)
    return bool(MAY_I_RE.search(said) and (_IN_HAND_RE.search(said) or _ALLERGY_ASK_RE.search(said)))


def is_what_for(question):
    """"Bu ilaç ne işe yarar?", "İlacın adı ne?": kutuda yazanla cevaplanır."""
    said = _folded(question)
    return bool(re.search(r'\b(?:bu|bunun|su|sunun|elimdeki)\s+(?:ilac|hap|surup|krem|merhem|tablet)\w*', said) and WHAT_FOR_RE.search(said)
                or re.fullmatch(r'(?:peki )?(?:bu |bunun )?ilac\w* (?:adi|ismi) ne\w*', said))


def is_usage(question):
    """"Bu ilacı ne zaman içeceğim?": kutuda basılı kullanım satırı okunur."""
    return bool(_USAGE_RE.search(_folded(question)))


def is_inside(question):
    """"İçinde ne var?": az önce okunan kutunun değil, eldekinin içi."""
    return bool(_INSIDE_RE.search(_folded(question)))


def is_about_it(question):
    """"Bunun yazarı kim?", "Bu da mı süt?": eldeki nesneyi soran söz; konuşmayı ya da cihazı değil."""
    said = _folded(question)
    return bool(_POINTED_RE.search(said) and _IN_HAND_RE.search(said) and _ASKS_RE.search(said) and not _TALK_RE.search(said))


def is_about_last(question):
    """"Az öncekinin fiyatı ne?", "Deminkinin üstünde ne yazıyordu?": eldeki değil, bir önceki. Yeni fotoğraf çekilmez."""
    return bool(_LAST_RE.search(_folded(question)))


def seen_before(turns):
    """Konuşmada kameradan gelen bir cevap var mı? Yoksa modelin elinde karıştıracağı eski bir okuma da yoktur."""
    return any(t['kind'] in _SEEN or t['kind'].startswith('look_') for t in turns)


def is_comparison(question):
    """"Bu, az öncekiyle aynı mı?": yeni nesneye bakmadan cevaplanamaz."""
    said = _folded(question)
    return bool(_SAME_RE.search(said) and not _TALK_RE.search(said))


_SEEN = ('read', 'text', 'summary', 'full', 'line', 'describe', 'describe_read', 'relook', 'compare', 'permission', 'medicine',
         'ask_permission', 'ask_medicine', 'ask_this')


def before(turns, reading='', age=None):
    """"Az önceki: PARASEN. … Şimdiki:": karşılaştırmayı dinleyen yapar; iki şeyin aynı olduğuna cihaz karar vermez. Yalnız
    kullanıcının duyduğu söz yinelenir (gözlemde doğrulanmamış değer durmaz). reading, age: tuşla yapılan son okumanın özeti ve
    kaç saniye önce olduğu; o okuma konuşmaya yazılmaz."""
    seen = next((t for t in reversed(turns) if t['kind'] in _SEEN or t['kind'].startswith('look_')), None)
    if reading and (seen is None or age < seen.get('age_s', 0)):
        seen = {'observation': reading}
    kept = ''
    for sentence in split_sentences((seen.get('observation') or seen.get('answer') or '').split('Şimdiki:')[-1]) if seen else ():
        if kept and len(kept) + len(sentence) > 160:
            break
        kept = kept if WITHHELD in sentence or 'hepsini oku' in sentence else f'{kept} {sentence}'.strip()
    return f'Az önceki: {kept[:220]} Şimdiki:' if kept else 'Az öncekini hatırlamıyorum. Şimdiki:'


def line_for(question, confirmed):
    """Doğrulanmış yazıda sorulan şeyin satırı; yoksa ''. "Net" yazan satır önce gelir; onsuz birkaç aday varsa (besin
    tablosunda tek başına kalan "12 g", "3 g") hangisi olduğu bilinmez, hiçbiri söylenmez."""
    rule = _rule(question)
    found = [' '.join(line.split()).rstrip('.') for line in (confirmed or '').splitlines() if rule and rule[1].search(tr_fold(line))]
    net = [line for line in found if re.search(r'\bnet\b', tr_fold(line))]
    found = net or found
    return f'{found[0]}.' if found and (net or len({tr_fold(line) for line in found}) == 1) else ''


def answer_for(question, confirmed, answer):
    """Sorulan satır; yoksa cevap, yanlış "Numara görünmedi" sözü sorulan şeyin adıyla."""
    rule, line = _rule(question), line_for(question, confirmed)
    if line or rule is None or not rule[2]:
        return line or answer
    return answer.replace(_NUMBER_MISSING, f'{rule[2]} görünmedi.')


def question_parts(app, question):
    """"Parti numarası ve son kullanma tarihi ne?" -> iki soru; yoksa [question]. Motor bir cümlede tek şeyi cevaplıyor,
    öbürünün atlandığı da söylenmiyordu (1 Ocak 2027). Yalnız her parçası etiketten cevaplanan cümle bölünür."""
    parts = [p.strip() for p in re.split(r'[,;?]|\b(?:ve|ile|hem)\b', question or '', flags=re.IGNORECASE) if p.strip()]
    kinds = ['line' if is_asked(p) else app.classify_question_intent(p) for p in parts]
    if len(parts) > 1 and all(k == 'line' or k in _ON_LABEL for k in kinds) and ('line' in kinds or len(set(kinds)) > 1 and set(kinds) <= set(_ON_LABEL[:4])):
        return parts
    return [question]


def label_answer(app, question, confirmed, answer):
    """Sorulan satır. "Kaç tablet var?" bir doz sorusu sanılıyor: satır okunamadıysa "500 mg" cevap değildir."""
    if is_asked(question) and app.classify_question_intent(question) == 'dosage':
        return line_for(question, confirmed) or NOT_ON_LABEL
    return answer_for(question, confirmed, answer)


def unwrapped(text):
    """Satır sonunda bölünmüş cümleler tek satırda: "tören / yapılacaktır" özetin ortasında kesiliyordu."""
    return re.sub(r'(?<=[^\W\d_])[ \t]*\n[ \t]*(?=[a-zçğıöşü])', ' ', text or '')


def without_false_line(speech, raw_text):
    """"12 saatte bir" bir otobüs hattı değildir."""
    printed = tr_fold(raw_text or '')

    def keep(found):
        spots = re.findall(rf'(?<!\d){found.group(1)}(?!\d)(.{{0,12}})', printed)
        return '' if spots and all(re.match(_NOT_A_LINE, rest) for rest in spots) else found.group(0)
    return _HAT_RE.sub(keep, speech).strip()


def _shared(product, *texts):
    """Ürün satırının bütün harfli sözleri iki okuyucuda da var mı? (Sahnedeki gürültü yazısı ad diye söylenmesin.)"""
    words = re.findall(r'[a-z]{3,}', tr_fold(product))
    seen = [set(re.findall(r'[a-z]{3,}', tr_fold(t or ''))) for t in texts]
    return bool(words) and all(w in s for w in words for s in seen)


def named(speech, question, out, confirmed, summary):
    """"Bu ne?" cevabı etiketin adını söylemiyorsa (süzgeçler o cümleyi almışsa) doğrulanmış ad başa konur."""
    if not (_WHAT_IS_IT_RE.search(_folded(question)) or _IS_IT_RE.search(_folded(question))):
        return speech
    product = ' '.join(str((out.get('highlights') or {}).get('product') or '').split()).rstrip('.')
    if product and _shared(product, out.get('raw_text'), out.get('visible_text')):
        said = tr_fold(speech)
        if not any(w[:5] in said for w in re.findall(r'[a-z]{3,}', tr_fold(product))):
            speech = f'{product}. {speech.replace(_UNCLEAR, "").strip()}'.strip()
    if speech == _UNCLEAR and _shared(confirmed, out.get('visible_text')):
        speech = summary(unwrapped(confirmed)) or speech
    return speech


def install_engine(engine):
    """Put it around the reading of one app.Engine, after cut_frame."""
    import app      # noqa: PLC0415 - app imports agent, and agent this module
    import second_look      # noqa: PLC0415
    ask, offline_checked, run_scene = engine.ask, engine._offline_checked, engine._run_scene
    turn = threading.local()

    def judged(speech, seen, prof):
        """"Bunu içebilir miyim?": etiket okunur, kararı kamera vermez. İlaçta doktora yollar."""
        question = getattr(turn, 'rule', '')
        if not question:
            return speech
        doctor = ASK_DOCTOR.get(prof, 'Bir büyüğüne sor.')
        if is_usage(question):
            return speech if not speech or doctor in speech else f'{speech} {doctor}'
        medicine = is_what_for(question) or app.is_medicine(seen or '')
        table = second_look._INSTEAD['use'] if is_permission(question) else {} if WHAT_NAME_RE.search(_folded(question)) else WHAT_FOR
        said = [table.get(prof, table.get('yetiskin', '')), doctor if medicine and table else '']
        return ' '.join(filter(None, [speech, *(s for s in said if s not in speech)]))

    def asked(jpeg, question='', **kwargs):
        if is_usage(question):      # "Bu ilaçtan ne kadar versem?": kutuda yazan okunur, kişiye göre doz söylenmez
            turn.question, turn.rule = '', question
            try:
                return ask(jpeg, question=question if app.classify_question_intent(question) == 'dosage' else 'Bu ilaç nasıl kullanılır?', **kwargs)
            finally:
                turn.rule = ''
        turn.question = question if is_asked(question) else ''
        turn.rule = question if is_permission(question) or is_what_for(question) else ''
        if turn.rule:
            try:
                if is_permission(question) and ALLERGY_RE.search(_folded(question)):
                    return ask(jpeg, question='Alerjen var mı?', **kwargs)
                return engine.describe(jpeg, question='Bu ne?', **{k: v for k, v in kwargs.items() if k not in ('read_mode', 'guidance_audio')})
            finally:
                turn.rule = ''
        parts = question_parts(app, question)
        turn.parts = parts if len(parts) > 1 else ()
        if (turn.question or turn.parts) and app.classify_question_intent(question) in ('full', 'summary'):
            question = 'numarası ne'      # yazı yolundan gitsin: serbest soru yalnız Gemma'ya gider, satır doğrulanmaz
        try:
            return ask(jpeg, question=question, **kwargs)
        finally:
            turn.question, turn.parts = '', ()

    def every(parts, raw_text, second, prof, today, image=None, meta=None, rebuild=None):
        """Her parça aynı iki okumayla ayrı ayrı cevaplanır; ikinci fotoğraf ya da okuma yoktur."""
        said, worst = [], None
        for part in parts:
            def answer(printed, withheld=(), part=part):
                return app.answer_question(printed, question=part, read_mode='smart', profile=prof, today=today, withheld=withheld)
            one = offline_checked(answer(raw_text), raw_text, second, prof, today, image, meta, answer)
            worst = one.get('offline_check') if worst in (None, 'agree') else worst
            said += [s for s in split_sentences(label_answer(app, part, engine.last_read_confirmed, one['answer'])) if s not in said]
        words = ' '.join(said)
        return {**one, 'answer': words, 'first_sentence': app.split_first_sentence(words)[0], 'offline_check': worst,
                **({} if worst in (None, 'agree') else {'verified': False})}

    def offline(qa, *args, **kwargs):
        parts = getattr(turn, 'parts', ())
        if parts:
            return every(parts, *args, **kwargs)
        out = offline_checked(qa, *args, **kwargs)
        question = getattr(turn, 'question', '')
        answer = label_answer(app, question, engine.last_read_confirmed, out['answer']) if question else out['answer']
        answer = judged(answer, engine.last_read_text, args[2] if len(args) > 2 else kwargs.get('prof', 'yetiskin'))
        return out if answer == out['answer'] else {**out, 'answer': answer, 'first_sentence': app.split_first_sentence(answer)[0]}

    def look(*args, **kwargs):
        out = run_scene(*args, **kwargs)
        prof = app.parse_profile(kwargs.get('profile', 'yetiskin'))
        if out.get('source') in ('vlm', 'vlm+ocr'):
            speech = without_false_line(out['speech'], out.get('raw_text')) or _UNCLEAR
            out['speech'] = named(speech, kwargs.get('question', ''), out, engine.last_read_confirmed if out.get('raw_text') else '',
                                  lambda text: app.format_speech_text(text, mode='summary', profile=prof))
        if out.get('speech'):
            out['speech'] = judged(out['speech'], f"{out.get('raw_text') or ''}\n{out.get('visible_text') or ''}", prof)
        return out
    engine.ask, engine._offline_checked, engine._run_scene = asked, offline, look
    return engine


def install(application):
    import app      # noqa: PLC0415
    if isinstance(application.engine, app.Engine):      # not a test's own engine
        install_engine(application.engine)
    return application
