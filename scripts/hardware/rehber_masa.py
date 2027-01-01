#!/usr/bin/env python3
"""Masadaki bütün işler tek komutla: usb_read_bridge.py'nin köprüsü + alarm (TELEFONSUZ_AJAN.md §4.17).

Bütün seçenekler köprününkidir (usb_read_bridge.py --help); burada eklenenler:

    .tools/placement-python/bin/python scripts/hardware/rehber_masa.py --vlm gemma4:e4b-it-q4_K_M --connectors shop
    --alarm-file YOL   alarmların dosyası ('' = yalnız RAM)
    --no-alarm         alarm yok
    --ac               sayfa hazır olunca tarayıcıyı aç (--sergi ile /sunum, yoksa ana sayfa)
    --sergi            sergi kipi (docs/guides/SERGI_GUNU.md): bu bilgisayarın kayıtlı hafızası, ayarları ve alarmları
                       açılmaz, yenisi diske yazılmaz; bağlayıcı, internet araması, yüz tanıma, bilgisayar denetimi ve
                       kayıt klasörü verilirse açılmaz; Gemma bütün gün yüklü tutulur

usb_read_bridge.py Deney A için donuktur; buradaki ekler onu değiştirmeden sarar.
"""
import argparse
import functools
import io
import os
import re
import socket
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import usb_read_bridge as base  # noqa: E402  (adds services/ocr to sys.path)
import sunum  # noqa: E402

import asked  # noqa: E402
import cut_frame  # noqa: E402
import desk_alarm  # noqa: E402
import line_reader  # noqa: E402
import memory  # noqa: E402
import second_look  # noqa: E402

ORDER_CONFIRM_S = 60.0
LOAD_S = 180.0          # GPU doluyken Gemma'nın yüklenmesi 15 saniyeyi (köprünün sınırı) aşıyor
BOOT_S, BOOT_WAIT_S = 300.0, 75.0      # bilgisayar açılalı 5 dakika olmadıysa Ollama bu kadar beklenir
KEEP_S = 600.0          # sergi kipi: Ollama modeli 30 dakika boş kalınca bellekten atar
FAIR_OFF = ('--connectors', '--web', '--desk', '--faces', '--faces-store', '--auto-memory', '--save', '--server',
            '--token-file', '--memory-file', '--settings-file')


# Köprü "hepsini oku"yu okuma sayar ama "tamamını oku"yu Gemma'ya soru diye verirdi: "Görüntüyü net anlayamadım." (27 Aralık)
# ve cevaplar "tekrar oku", "tekrar dene" dedirtiyor.
_READ_ALL_RE = re.compile(r'(?:(?:lutfen|bana|bunun|yazinin|etiketin|kutunun|sayfanin|kagidin) )*(?:hepsini|tamamini|her seyi|bastan sona)'
                          r'(?: (?:bana|sesli|lutfen))* (?:oku|okur musun|okuyabilir misin|okusana|okuyun)(?: lutfen)?|'
                          r'(?:(?:lutfen|yanildin|yanlis|yanlis okudun|olmadi|hayir) )*(?:tekrar|yeniden) (?:oku|okur musun|okusana|dene|bak)(?: lutfen)?|'
                          r'bir daha (?:dene|bak)|yanlis okudun')
# Kamerayla ilgisi olmayan sözler: Gemma bunlara fotoğrafı anlatıyordu. Söylenen her cümle bu düzenekte doğrudur.
_CHAT = tuple((re.compile(said), answer) for said, answer in (
    (r'(?:cok )?(?:tesekkur\w*|sag ?ol\w*)(?: ederim| ederiz| rehber)*', 'Rica ederim.'),
    (r'(?:merhaba|selam|gunaydin|iyi gunler|iyi aksamlar)(?: rehber)?', 'Merhaba. Okumamı istediğin şeyi kameranın önüne tut.'),
    (r'(?:sen )?(?:kimsin|nesin|adin ne|senin adin ne)(?: sen)?',
     'Ben Rehber. Görme engelliler için yazıları, tarihleri ve fiyatları okurum; emin olmadığımı söylerim.'),
    (r'seni kim (?:yapti|gelistirdi|tasarladi)|kim (?:yapti|gelistirdi|tasarladi) seni', 'Beni liseli bir öğrenci ekibi geliştirdi; yapay zekâ araçlarından da yararlandılar.'),
    (r'(?:sen )?(?:su an )?internet\w* (?:bagli misin|gerekiyor mu|lazim mi|var mi|olmadan calisir misin)',
     'Okumak için internet gerekmez; yazıyı bu bilgisayardaki modeller okur.'),
    (r'(?:sen )?beni (?:goruyor|taniyor) musun', 'Kameranın önünü görürüm ama insanları anlatmam.')))
_COLD = re.compile(r'(?:bugun |yarin |disarida )?hava (?:nasil|kac derece|yagmurlu mu)(?: olacak)?')
# Hatırlatıcıyı saat kurar, masa yalnız alarm: Gemma "hatırlatabilirim" diye söz veriyordu ve hiçbir şey kurulmuyordu.
_REMIND_RE = re.compile(r'\b(?:hatirlat(?!ici|ma\b)|uyandir)\w*|\b(?:hatirlatici|zamanlayici)\w* kur\w*')
_DO_RE = re.compile(r'(?:\w+ ){0,3}(?:(?:annem|babam|ablam|abim|kardesim|esim|oglum|kizim|arkadasim|doktorum)\w* ara|(?:muzik|sarki|radyo|turku)\w* (?:cal|ac)|'
                    r'(?:mesaj|sms|mail|e ?posta)\w* (?:gonder|at|yaz|yolla)|(?:fikra|masal|hikaye) anlat)(?: lutfen| misin)?')
_NO_REMINDER = 'Hatırlatıcı kurmadım; bu masa düzeneğinde yok.'
_ALARM_HOW = "Alarm kurabilirim: 'Saat dokuza alarm kur' de."


class DeskBridge(base.Bridge):
    alarm = None       # desk_alarm.DeskAlarm

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        if self.faces is None and hasattr(self.reader, 'ASK_PERSON'):      # "Kim var?" yüz tanıma kapalıyken aynı cevabı verir
            self.reader.ASK_PERSON = 'Görüntüde bir kişi var. Kişileri anlatmıyorum.'

    def ask(self, question, source='ask'):
        if asked.is_comparison(question):
            self.reader.before = asked.before(self.conversation.recent(None, memory.MAX_TURNS))
        said = ' '.join(re.findall(r'\w+', self._folded(question)))
        if _READ_ALL_RE.fullmatch(said):
            return self.request_read(source=source, kind='text', shot=base.bridge_tools.shot_plan('read'))
        return super().ask(question, source=source)

    @staticmethod
    def _folded(text):
        return base._import_app().tr_fold(text or '')

    def reader_context(self, question):
        """Önceki cevaplar yalnız soru onlara dönüyorsa (memory.refers_back): yoksa model eski kareyi anlatıyor."""
        turns = self.conversation.recent(None) if memory.refers_back(question) else ()
        return memory.context_block(turns, self.memories.search(None, question or ''), guard=False)

    def try_instant(self, question):
        done = super().try_instant(question)
        if done is not None:
            return done
        said = ' '.join(re.findall(r'\w+', self._folded(question)))
        answer = next((a for pattern, a in _CHAT if pattern.fullmatch(said)), None)
        if answer is None and asked.is_about_last(question):      # "Az öncekinin fiyatı ne?": eldekinin fiyatı söylenmesin
            answer = asked.before(self.conversation.recent(None, memory.MAX_TURNS)).removesuffix(' Şimdiki:')
        if answer is None and _COLD.fullmatch(said):      # hesaplar açıksa hava sorusu buraya gelmeden cevaplanır
            answer = 'Hava durumunu bu düzenekte bilemem.'
        if answer is None and _REMIND_RE.search(said):
            answer = f'{_NO_REMINDER} {_ALARM_HOW}' if self.alarm is not None else _NO_REMINDER
        if answer is None and _DO_RE.fullmatch(said):
            answer = _CANNOT_DO
        return self._local(answer, 'ask', question, ask_path='instant') if answer else None

    def command(self, question, source='ask'):
        with self.cond:
            waiting = self.pending is not None
        if self.alarm is not None and (not waiting or self.alarm.ringing):   # a waiting "evet" is answered first
            said = self.alarm.command(question)
            if said is not None:
                return self._local(said, 'alarm', question, source)
        return super().command(question, source=source)

    def _ask_confirm(self, kind, data, answer, question, source, **extra):
        """Bir siparişin özeti uzundur (ürün, toplam, ödeme, adres): "evet" için daha uzun beklenir."""
        usual = self.confirm_s
        if kind == 'tool' and extra.get('tool') == 'shop_order' or isinstance(data, dict) and data.get('tool') == 'shop_order':
            self.confirm_s = max(usual, ORDER_CONFIRM_S)
        try:
            return super()._ask_confirm(kind, data, answer, question, source, **extra)
        finally:
            self.confirm_s = usual

    def cancel_read(self):
        """Durdur (düğme, Escape, sözlü "dur", kartın uzun basışı) çalan alarmı da kapatır."""
        closed = self.alarm is not None and self.alarm.stop()
        return {**super().cancel_read(), 'alarm_stopped': closed}


def uptime():
    try:
        return float(Path('/proc/uptime').read_text(encoding='ascii').split()[0])
    except (OSError, ValueError):
        return float('inf')


def coach(app, answer, framing, profile, question):
    """Soru yokken kadraj koçunun yönü de söylenir (sunucunun /v1/read yolu gibi)."""
    way = '' if question else app.analyze_framing_hint(framing, profile)
    return f'{answer} {way}' if way and way not in answer else answer


class EdgeReader(base.LocalReader):
    """Yalnız Tesseract (--vlm=): kareden taşan sayı söylenmez, yön söylenir (services/ocr/cut_frame.py)."""
    framing = None

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        cut_frame.install_engine(self.engine)

    def _ask(self, jpeg, question):
        parts = asked.question_parts(self.app, question)
        if len(parts) > 1:
            answers = [self._ask(jpeg, part) for part in parts]
            return {**answers[0], 'answer': base.bridge_tools.join_part_answers(answers)}
        r = super()._ask(jpeg, question)
        self.framing = r.get('framing')
        if asked.is_asked(question):
            r = {**r, 'answer': asked.line_for(question, self.engine.last_read_confirmed) or asked.NOT_ON_LABEL}
        return r

    def __call__(self, jpeg, question=None):
        self.framing = None
        r = super().__call__(jpeg, question)
        if r['ok']:
            r['answer'] = coach(self.app, r['answer'], self.framing, self.profile, question or self.question)
        return r


ONE_READER = 'Sayıyı yalnız bir okuyucu gördü, emin değilim.'      # tabelada ve serbest cevapta Tesseract çoğu zaman boş


_CROSS_RE = re.compile(r'\b(?:karsiya|yola?|cadde\w*|soka[kg]\w*)\b.*\b(?:gec|yuru|cik)\w*\s+m[iu]|\bgecebilir miyi[mz]\b|\b(?:yol|cadde) (?:bos|acik|guvenli) mu\b')
_CANNOT_CROSS = 'Karşıya geçip geçemeyeceğini fotoğraftan söyleyemem.'
# Yapmadığı bir işe söz vermesin: "Annenizi arıyorum" diyen bir düzenek, gelmeyecek yardımı bekletir.
_PROMISE_RE = re.compile(r'\b(?:hatirlat|ar|gonder|ilet|kur|kayde[dt]|cal|ac|kapat|baslat|siparis ed|haber ver|cagir)\w*'
                         r'(?:abilirim|ebilirim|iyorum|uyorum|acagim|ecegim|[iu]r[iu]m|d[iu]m|t[iu]m)\b')
_CANNOT_DO = 'Bunu bu masa düzeneğinde yapamam. Kameranın gördüğünü okurum.'
_MORE = {'yetiskin': "Devamı var; 'hepsini oku' de.", 'yasli': "Devamı var; 'hepsini oku' deyin.", 'uzman': "Devamı: 'hepsini oku'."}


_MAY_I_RE, _ALLERGY_RE, _ASK_DOCTOR = asked.MAY_I_RE, asked.ALLERGY_RE, asked.ASK_DOCTOR
_WHAT_FOR_RE, _WHAT_NAME_RE, _WHAT_FOR = asked.WHAT_FOR_RE, asked.WHAT_NAME_RE, asked.WHAT_FOR


class PatientReader(base.OllamaReader):
    """Köprünün okuyucusu; farkları: açılışta yüklemeyi bekler, hatayı ne yapılacağıyla söyler; kadraj koçunun yönünü
    söyler ve kareden taşan sayıyı söylemez (köprü, Tesseract'ın bulduğu yerleri atıyor; services/ocr/cut_frame.py)."""
    framing = None

    def _tesseract(self, jpeg, image, diag):
        with tempfile.TemporaryDirectory(prefix='rehber-vlm-') as tmp:
            text, meta = self.engine._extract_raw_text(image, diag, Path(tmp))
        self.framing = meta.get('framing')
        text = cut_frame.Text(text)      # yerler metinle birlikte gider: durdurulan eski okuma yenisininkini ezemez
        text.meta = {**meta, 'cut': cut_frame.cut_words(meta.get('layout'), image)}
        return text

    def __call__(self, jpeg, question=None):
        self.framing = None
        r = super().__call__(jpeg, question)
        if r.get('answer'):      # tabela cümlesi ("25. Sokak") aşağıdaki iki denetimden geçmez
            r['answer'] = cut_frame.guard(r['answer'], getattr(r.get('ocr_text'), 'meta', None), self.profile)
            sign = r.get('kind') in ('sign', 'direction')
            if sign or r.get('ask_path') == 'visual' and not r.get('web'):
                known = set(re.findall(r'\d+', r.get('ocr_text') or ''))
                if any(n not in known and (sign or len(n) > 1) for n in re.findall(r'\d+', r['answer'])):
                    r['answer'] += f' {ONE_READER}'
        if r.get('full_text'):
            r['answer'] = coach(self.app, r['answer'], self.framing, self.profile, question)
        return r

    before = ''      # DeskBridge.ask: "Bu, az öncekiyle aynı mı?" için az önce söylenen

    def ask(self, jpeg, question, text, ocr_text, diag, info, today, ocr_future=None):
        if asked.is_comparison(question):      # model bağlama bakıp "Evet, aynı" diyordu: ikisi okunur, dinleyen karşılaştırır
            try:
                text = text or self.transcribe(jpeg)[0]
            except (OSError, ValueError):      # "Bu ne?" aynı hatayı söyler
                pass
            out = self.ask(jpeg, 'Bu ne?', text, ocr_text, diag, info, today, ocr_future)
            answer = f'{self.before} {out["answer"]}'.strip() if out.get('answer') else out.get('answer')
            return {**out, 'question': question, 'intent': 'compare', 'answer': answer}
        said = self.app.tr_fold(question)
        crossing, may_i = _CROSS_RE.search(said), _MAY_I_RE.search(said)
        about = _WHAT_FOR_RE.search(said) and not may_i
        if about and ocr_future is not None:
            ocr_text = ocr_future.result() or ''
        medicine = bool(about) and self.app.is_medicine(text or ocr_text or '')
        if about and not medicine and not _WHAT_NAME_RE.search(said):      # "Bu ne işe yarar?" özet sanılıp yalnız yazı okunuyordu
            text = ''
        about = medicine
        if not crossing and not may_i and not about:
            printed, several = asked.is_asked(question), len(asked.question_parts(self.app, question)) > 1
            if (printed or several) and not text:
                try:
                    text = self.transcribe(jpeg)[0]
                except (OSError, ValueError):      # aşağıdaki soru aynı hatayı söyler
                    pass
            if (printed or several) and text and (several or self.app.classify_question_intent(question) not in self.ASK_TEXT_INTENTS):
                ocr_text = ocr_future.result() or '' if ocr_future is not None else ocr_text
                facts, checked = self._text_answer(text, ocr_text, diag, today, question)
                if several:
                    return {**info, 'ocr_text': ocr_text, 'kind': 'ask', 'question': question, 'intent': 'line', 'ask_path': 'text',
                            'ok': True, 'diagnosis': '', 'answer': facts, 'full_text': text, 'checked': checked}
                line = asked.line_for(question, self.engine.last_read_confirmed)
                if line:
                    return {**info, 'ocr_text': ocr_text, 'kind': 'ask', 'question': question, 'intent': 'line', 'ask_path': 'text',
                            'ok': True, 'diagnosis': '', 'answer': line, 'full_text': text, 'checked': []}
            out = super().ask(jpeg, question, text, ocr_text, diag, info, today, ocr_future)
            if out.get('ask_path') != 'visual':
                return out
            if _PROMISE_RE.search(self.app.tr_fold(out['answer'])):
                return {**out, 'answer': _CANNOT_DO}
            # Denetim cümlenin tamamını doz sanıyordu ("Bu bir ilaç mı?" → "Doz bilgisi iki okumada farklı çıktı"; ikisi de
            # 500 mg idi): böyle bir soruda etiket baştan, iki okuma kuralıyla okunur.
            seen = out.get('ocr_text') or ocr_text or ''
            if seen.strip() and out['checked'] and (self.app.is_medicine(seen) or any(c['status'] != 'verified' for c in out['checked'])):
                try:
                    text = text or self.transcribe(jpeg)[0]
                except (OSError, ValueError):
                    return out
                facts, checked = self._text_answer(text, seen, diag, today, 'Bu ne?') if text else ('', [])
                if facts:
                    return {**out, 'answer': facts, 'checked': checked, 'full_text': text, 'ask_path': 'label'}
            return out
        prof = self.app.parse_profile(self.profile)
        out = {**info, 'kind': 'ask', 'question': question, 'intent': 'permission', 'ask_path': 'rule', 'ok': True, 'diagnosis': '',
               'full_text': text or '', 'checked': []}
        if crossing:
            ear = cut_frame.scene.EAR_CHECK
            return {**out, 'answer': f'{_CANNOT_CROSS} {ear.get(prof, ear["yetiskin"])}'}
        facts = ''
        try:
            text = text or self.transcribe(jpeg)[0]
        except (OSError, ValueError) as e:      # model cevap vermedi: yalnız "karar veremem" denir
            out['vlm_error'] = f'{type(e).__name__}: {e}'
        if ocr_future is not None:
            out['ocr_text'] = ocr_text = ocr_future.result() or ''
        if text:
            facts, out['checked'] = self._text_answer(text, ocr_text, diag, today, 'Alerjen var mı?' if _ALLERGY_RE.search(said) else 'Bu ne?')
        cannot = second_look._INSTEAD['use'] if may_i else _WHAT_FOR
        doctor = _ASK_DOCTOR.get(prof, '') if text and self.app.is_medicine(text) else ''
        said_so = [cannot.get(prof, cannot['yetiskin']), doctor] if may_i or not _WHAT_NAME_RE.search(said) else []
        return {**out, 'full_text': text or '', 'answer': ' '.join(filter(None, [facts, *said_so])) or cannot['yetiskin']}

    def _text_answer(self, text, ocr_text, diag, today, question=None):
        """(cümle, denetim listesi): Gemma'nın yazısı, Tesseract'ın okumasıyla sunucunun kendi iki okuma kuralından
        (app.Engine._offline_checked) geçer. Köprününki sahne cümlesi içindir: en çok 3 cümle söyler, sayısını tanımadığı
        satırı haber vermeden atlar, "0,25 mg / Ağızdan alınır" kutusunda gücü söylemezdi (27 Aralık)."""
        app, engine, prof = self.app, self.engine, self.app.parse_profile(self.profile)
        seen, question = getattr(ocr_text, 'meta', None), question or self.question
        ocr_text = cut_frame.without_cut(ocr_text, seen)
        engine.last_read_text = text      # önceki karenin denetimleri karışmaz

        def read(part):
            def answer(printed, withheld=()):
                return app.answer_question(printed, question=part, read_mode=self.mode, profile=prof, today=today, withheld=withheld)
            return engine._offline_checked(answer(text), text, ocr_text, prof, today, None, None, answer)
        letter = not app.is_medicine(text) and app.classify_question_intent(question or '', self.mode) == 'summary'
        text = asked.unwrapped(text) if letter else text
        parts = asked.question_parts(app, question)
        parts = parts if len(parts) > 1 else base.bridge_tools.medicine_parts(app, question) or parts
        said = [read(part) for part in parts]
        said = [{**one, 'answer': asked.label_answer(app, part, engine.last_read_confirmed, one['answer'])} for part, one in zip(parts, said)]
        speech = base.bridge_tools.join_part_answers(said) if len(said) > 1 else said[0]['answer']
        speech = cut_frame.flowing(speech)
        speech = cut_frame.scene.filter_unsafe_speech(speech, profile=prof, of_picture=False)[0]
        speech = cut_frame.guard(speech, seen, self.profile, ocr_text)      # yanında SKT yazmayan tarih de
        if letter and len(text.split()) > len(speech.split()) + 8:      # yarım kalan mektup, bitmiş gibi duyulmasın
            speech = f'{speech} {_MORE.get(prof, _MORE["yetiskin"])}'
        if any(one.get('offline_check') not in (None, 'agree') for one in said):
            speech = cut_frame.with_way(speech, seen, self.profile)
        checks, found = engine.last_read_checks, app.extract_smart_highlights(text, today=today)
        checked = [{'kind': kind, 'value': value, 'status': 'verified'} for kind, value in checks['verified'].items()]
        return speech, checked + [
            {'kind': kind, 'value': found.get(kind) or '?', 'status': 'conflict' if status == 'conflict' else 'unconfirmed'}
            for kind, status in checks['unverified'].items()]

    def _checked_speech(self, speech, text, ocr_text, *rest):
        seen = getattr(ocr_text, 'meta', None)
        ocr_text = cut_frame.without_cut(ocr_text, seen)
        speech, checked = super()._checked_speech(speech, text, ocr_text, *rest)
        speech = cut_frame.guard(speech, seen, self.profile, ocr_text)
        if any(c['status'] != 'verified' for c in checked):
            speech = cut_frame.with_way(speech, seen, self.profile)
        return speech, checked

    def check(self):
        # Ollama ağ hazır olunca açılır; ağsız açılışta sistem ağı 60 saniyeye kadar bekler (NetworkManager-wait-online)
        until = time.monotonic() + (BOOT_WAIT_S if uptime() < BOOT_S else 0)
        try:
            while True:
                try:
                    return super().check()
                except RuntimeError as e:
                    if not isinstance(e.__cause__, ConnectionError) or time.monotonic() > until:
                        raise
                base.say('bilgisayar yeni açılmış, Ollama henüz hazır değil: bekliyorum')
                time.sleep(3)
        except RuntimeError as e:
            if isinstance(e.__cause__, ConnectionError):
                raise RuntimeError(f'Ollama kapalı ({self.url}). Aç: sudo systemctl start ollama; sonra bu komutu '
                                   'yeniden ver. İnternet gerekmez.') from e
            if 'HTTP 404' in str(e):
                raise RuntimeError(f'{self.model} bu bilgisayarda kurulu değil. Kurulu modeller: ollama list. '
                                   f'Kurmak internet ister: ollama pull {self.model}') from e
            raise

    def warm_up(self):
        base.say(f'{self.model} yükleniyor (genellikle 5-10 saniye, GPU doluysa daha uzun)')
        try:
            self._post('/api/generate', {'model': self.model, 'keep_alive': '30m'}, timeout=LOAD_S)
        except OSError as e:
            raise RuntimeError(f'{self.model} yüklenemedi ({e}). GPU belleğini kullanan başka programı kapat '
                               '(nvidia-smi gösterir), sonra bu komutu yeniden ver.') from e
        # Yüklenmek yetmez: ekran kartına sığmayan ya da pilde yavaşlayan modelin her okuması zaman aşımına uğrar.
        # Okuma boyunda boş bir kare bunu baştan gösterir, ilk gerçek okumayı da ısıtır (GPU'da ≈1,7 s).
        from PIL import Image
        buf = io.BytesIO()
        Image.new('L', (1600, 1200), 255).save(buf, 'JPEG')
        try:
            self.transcribe(buf.getvalue())
        except OSError as e:
            raise RuntimeError(f'{self.model} yüklendi ama okuma {self.timeout:.0f} saniyede yetişmiyor ({e}). Dizüstü '
                               'prizde mi? Ekran kartını kullanan başka programı kapat (nvidia-smi gösterir), sonra bu '
                               'komutu yeniden ver. Olmuyorsa --vlm= ekle: yalnız Tesseract okur.') from e


_banknote = base.bridge_tools.recognize_banknote


def whole_note(jpeg, text='', ocr_text='', **kw):
    """Paranın kareden taşan rakamı ipucu sayılmaz: 50'nin yarısı "5" okunur."""
    seen = getattr(ocr_text, 'meta', None)
    return _banknote(jpeg, text=cut_frame.without_cut(text, seen), ocr_text=cut_frame.without_cut(ocr_text, seen), **kw)


def third_reader(root=base.ROOT):
    """Üçüncü okuyucuyu (services/ocr/line_reader.py) aç: yalnız Tesseract okurken iki okuma aynı yanlışı yapabilir (4° eğik
    etikette 579,90 yerine "979,90"); run_server.py de açar. Kitaplığı bu Python'da yoksa komşu kurulumdan yalnız o
    yüklenir. Dosya ya da kitaplık yoksa False: iki okuma tek başına karar verir."""
    model = root / '.tools/ocr-models/ch_PP-OCRv4_rec_infer.onnx'
    if model.is_file():
        os.environ.setdefault('REHBER_LINE_MODEL', str(model))
    os.environ.setdefault('ORT_DISABLE_TELEMETRY', '1')
    beside = root / f'.tools/agent-e2e/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages'
    if not line_reader.runtime_available() and beside.is_dir():
        sys.path.append(str(beside))
        try:
            line_reader.runtime_available()      # içe aktarılan kitaplık yüklü kalır
        finally:
            sys.path.remove(str(beside))
    return line_reader.from_env().available()


def keep_loaded(reader, stop, every=KEEP_S):
    """Modeli bellekte tut: uzun bir aradan sonraki ilk soru yeniden yüklemeyi beklemesin."""
    while not stop.wait(every):
        try:
            reader._post('/api/generate', {'model': reader.model, 'keep_alive': '30m'}, timeout=LOAD_S)
        except OSError:      # bir sonraki okuma aynı hatayı kullanıcıya zaten söyler
            pass


def fair_args(rest):
    """--sergi: kişisel veri açan seçenekleri geri çevir, diske yazanları RAM'e al."""
    for arg in rest:
        name = arg.split('=', 1)[0]
        if name.startswith('--') and len(name) > 2 and any(off.startswith(name) for off in FAIR_OFF):
            raise SystemExit(f'{name} sergi kipinde açılmaz: kişisel bilgi okunabilir ya da diske yazılabilir. '
                             'Bu seçeneği sil.')
    if not any(arg.split('=', 1)[0] == '--vlm' for arg in rest):
        rest = [*rest, '--vlm', base.VLM_DEFAULT]
    return [*rest, '--memory-file', '', '--settings-file', '']


def busy_port(rest):
    """Sayfanın kapısı doluysa numarası, değilse 0. Köprü bunu ancak model yüklendikten sonra, izle söylerdi."""
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument('--http', type=int, default=8090)
    ap.add_argument('--once', action='store_true')
    try:
        known = ap.parse_known_args(rest)[0]
    except SystemExit:      # köprü kendi hata iletisini versin
        return 0
    if not known.http or known.once:
        return 0
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(('127.0.0.1', known.http))
        except OSError:
            return known.http
    return 0


def split_args(argv):
    ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    ap.add_argument('--sergi', action='store_true')
    ap.add_argument('--alarm-file', default=str(desk_alarm.DEFAULT_FILE))
    ap.add_argument('--no-alarm', action='store_true')
    ap.add_argument('--ac', action='store_true')
    return ap.parse_known_args(argv)


def start_alarm(bridge, path, play, log=print):
    """Alarmı köprüye bağla: ton ve söz bilgisayarın hoparlöründen (sayfa kapalı olsa da)."""
    def say(text):
        if bridge.speech is not None:
            play(bridge.speech(text))
    bridge.alarm = desk_alarm.DeskAlarm(path or None, ring=lambda level: play(desk_alarm.tone(level)), say=say, log=log)
    threading.Thread(target=bridge.alarm.run, args=(bridge.stop,), daemon=True).start()
    log(f'alarm açık: {len(bridge.alarm.table())} kurulu alarm')


_serve_http = base.serve_http


def serve_pages(bridge, port, token=None, open_at=None):
    """Köprünün sayfası + jüriye dönük /sunum (sunum.py). open_at: hazır olunca tarayıcıda açılacak adres."""
    server = sunum.attach(_serve_http(bridge, port, token), bridge)
    here = f'http://127.0.0.1:{server.server_address[1]}'
    base.say(f'jüri ekranı: {here}/sunum   konuşmacının notları: {here}/sunum?notlar')
    if open_at:
        threading.Thread(target=webbrowser.open, args=(here + open_at,), daemon=True).start()
    return server


def main(argv=None):
    own, rest = split_args(sys.argv[1:] if argv is None else argv)
    if own.sergi:
        rest, own.alarm_file = fair_args(rest), ''
    busy = busy_port(rest)
    if busy:
        print(f'{busy} kapısı dolu: REHBER başka bir pencerede açık olabilir. Tarayıcıda http://127.0.0.1:{busy}/ '
              f'açılıyorsa onu kullan; açılmıyorsa eski pencereyi Ctrl+C ile kapat ya da --http {busy + 1} ekle.',
              file=sys.stderr)
        return 2
    if not third_reader():
        base.say('üçüncü okuyucu kapalı: dosyası ya da kitaplığı yok (services/ocr/README.md)')
    base.OllamaReader, base.LocalReader = PatientReader, EdgeReader
    base.bridge_tools.recognize_banknote = whole_note
    play = None if own.no_alarm else desk_alarm.player()
    if play is None and not own.no_alarm:
        base.say('alarm kapalı: ses çalıcı yok (pw-play, paplay ya da aplay)')

    class Started(DeskBridge):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            if play is not None:
                start_alarm(self, own.alarm_file, play, log=base.say)
            if own.sergi:
                base.say('sergi kipi: hafıza, ayar ve alarm yalnız RAM\'de; kişisel hesaplar kapalı; SOS kimseye gitmez')
                if isinstance(self.reader, base.OllamaReader):
                    threading.Thread(target=keep_loaded, args=(self.reader, self.stop), daemon=True).start()
            else:
                base.say('SOS: masa düzeneği kimseye acil çağrı göndermez')
    base.Bridge = Started
    base.serve_http = functools.partial(serve_pages, open_at=("/sunum" if own.sergi else "/") if own.ac else None)
    return base.main(rest)


if __name__ == '__main__':
    sys.exit(main())
