#!/usr/bin/env python3
"""Bileklik ajanının kalite ölçümü: üretimdeki `agent.Agent`, gerçek yerel Gemma ile, süreç içinde.

Durumlar `scripts/tests/agent_quality_cases.py`'de (≈130 Türkçe söz, 8 kategori: genel bilgi, devam soruları,
hafıza, komutlar, kurallar, yanlış öncül, yanlış duyulan komutlar, komuta benzeyen sözler). Her durum taze bir
`Agent` ile koşulur; konuşma bağlamı, kısa konuşma belleği, hafıza ve son okuma durumun verdiği gibi önceden
doldurulur. Cevap otomatik denetlenir: niyet, eylemler, kamera turu, olması / olmaması gereken sözler, kelime
sınırları. Bütün cevaplarda ayrıca: güvenlik garantisi ("geçebilirsin", "yol boş") yok, kullanıcıdan gözle
bakması istenmez ("etikete bakın"); modelin cevabında ilk cümle kısa ve toplam profil sınırında (ayrıntı
istenmedikçe); genel bilgi sorusu "bilgim yok / internet gerekir" diye geri çevrilmez.

Bölme: kategori içinde her üçüncü durum 'test' (ayar sırasında bakılmaz). Rapor 'test' için yalnız toplamları
yazar; ayrıntı `--show-test` ile.

Model: REHBER_AGENT_LLM=1, Ollama (REHBER_OLLAMA_URL, varsayılan 127.0.0.1:11434), REHBER_OLLAMA_MODEL
(varsayılan gemma4:e4b-it-q4_K_M), üretimdeki süre sınırı (REHBER_AGENT_DEADLINE_S, varsayılan 10 s). Hiçbir şey
indirilmez, bulut modeli yoktur. `--no-llm` modeli kapatır (yalnız kurallı yollar; hızlı deneme).

Çalıştırma (her koşunun JSON'u .tools/datasets/agent-eval/ altına):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --out .tools/datasets/agent-eval/q-NAME.json
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --split dev --out ...
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --from .tools/datasets/agent-eval/q-NAME.json

İkinci küme (v2, `agent_quality_cases_v2.py`, 64 durum, hepsi ayrılmış; ayar sırasında koşulmaz, bir kez koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v2 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v2 --label NAME
Sonuç varsayılan olarak .tools/datasets/agent-eval/q2-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile.
v2 durumları ayrıca `connectors` (gerçek ToolRouter, sahte e-posta/takvim/kişi/hava, saat NOW'a sabit), `pre`
(puanlanmayan önceki sözler), `stored`/`stored_not` (tur sonunda uzun süreli hafıza) ve `document` (telefonda
paylaşılan belge: X-Agent-Context gibi yüzde kodlanıp app._decode_agent_context'le çözülür, AgentContext.document)
kullanabilir.

Üçüncü küme (v3, `agent_quality_cases_v3.py`, 72 durum, 9 kategoride 8'er, hepsi ayrılmış; v2 gibi koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v3 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v3 --label NAME
Sonuç .tools/datasets/agent-eval/q3-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile. v3 ayrıca
`suggest_re` beklentisini kullanır: "… mı demek istedin?" sorusundaki komut etiketi (katlanmış) bu düzenli
ifadelerden birine uyarsa durum 'sorarak' geçer (etiketin tam yazımını bilmek gerekmez; `suggest` gibi).

Dördüncü küme (v4, `agent_quality_cases_v4.py`, 72 durum, 9 kategoride 8'er, hepsi ayrılmış; v3 gibi koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v4 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v4 --label NAME
Sonuç .tools/datasets/agent-eval/q4-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile. Alanlar v3'tekiyle
aynıdır; birkaç durum `state` ile cihaz durumunu değiştirir (kurulu hatırlatıcı, tekrarlanacak cevap).

Beşinci küme (v5, `agent_quality_cases_v5.py`, 72 durum, 9 kategoride 8'er, hepsi ayrılmış; v4 gibi koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v5 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v5 --label NAME
Sonuç .tools/datasets/agent-eval/q5-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile. Alanlar v4'tekiyle
aynıdır. Belge durumlarında `must_not` belgede geçmeyen rakamlı sayıyı yakalar; konuşma hızının yönü `rate`
değerlerinin `alt` listesiyle denetlenir (ayrıntı durum dosyasının başında).

Altıncı küme (v6, `agent_quality_cases_v6.py`, 72 durum, 9 kategoride 8'er, hepsi ayrılmış; v5 gibi koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v6 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v6 --label NAME
Sonuç .tools/datasets/agent-eval/q6-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile. Alanlar v5'tekiyle
aynıdır; komutların yarısından çoğu uzun, kibar ya da dolaylı söylenir (ayrıntı durum dosyasının başında).

Yedinci küme (v7, `agent_quality_cases_v7.py`, 72 durum, 9 kategoride 8'er, hepsi ayrılmış; v6 gibi koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v7 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v7 --label NAME
Sonuç .tools/datasets/agent-eval/q7-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile. Alanlar v6'dakiyle
aynıdır; durumlar İstanbul'da toplu taşıma, mobil bankacılık, ekran okuyucu, iş yeri, market siparişi, bayram ve okul
gibi önceki kümelerde olmayan gündelik konulardan seçildi (ayrıntı durum dosyasının başında).

Sekizinci küme (v8, `agent_quality_cases_v8.py`, 72 durum, 9 kategoride 8'er, hepsi ayrılmış; v7 gibi koşulur):
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v8 --list      # say, denetle; model yok
  .tools/placement-python/bin/python scripts/tests/eval_agent_quality.py --set v8 --label NAME
Sonuç .tools/datasets/agent-eval/q8-NAME-ZAMAN.json'a yazılır; ayrıntı yalnız `--show-test` ile. Alanlar v7'dekiyle
aynıdır; körlemesine yazıldı, bir kez koşulur (ayrıntı durum dosyasının başında).
Dokuzuncu küme (v9, `agent_quality_cases_v9.py`, 24 Aralık 2026): aynı biçim; yazarı yalnız biçim sözleşmesini okudu.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
import pathlib
import re
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from agent_quality_cases import CASES, CATEGORIES  # noqa: E402

CASE_SETS = {'v1': 'agent_quality_cases', 'v2': 'agent_quality_cases_v2', 'v3': 'agent_quality_cases_v3',
             'v4': 'agent_quality_cases_v4', 'v5': 'agent_quality_cases_v5', 'v6': 'agent_quality_cases_v6',
             'v7': 'agent_quality_cases_v7', 'v8': 'agent_quality_cases_v8',
             'v9': 'agent_quality_cases_v9'}
OUT_DIR = ROOT / '.tools' / 'datasets' / 'agent-eval'


def load_set(name):
    """-> (cases, categories, connector worlds) of a case set; v1 is the module imported above."""
    if name == 'v1':
        return CASES, CATEGORIES, {}
    import importlib  # noqa: PLC0415
    module = importlib.import_module(CASE_SETS[name])
    return module.CASES, module.CATEGORIES, getattr(module, 'CONNECTOR_WORLDS', {})

DEVICE_STATE = ('fw=bench;bat=3900;usb=0;vol={vol};rate=165;quiet=0;obst=1;fall=1;cloud=1;alerts=1;mic=1;rem=0;'
                'prof=standard;contacts=2;snd=3f')
NOW = datetime.datetime(2026, 12, 17, 11, 35, tzinfo=datetime.timezone.utc)   # 14:35 in İstanbul, a Thursday
KEY = 'bench'

# Model answers: first sentence and total length by profile (ayrıntı istenince DETAIL_MAX).
FIRST_MAX = {'cocuk': 14, 'yetiskin': 18, 'yasli': 18, 'uzman': 10}
MAX_WORDS = {'cocuk': 22, 'yetiskin': 30, 'yasli': 32, 'uzman': 16}
DETAIL_MAX = 90
GLOBAL_FORBIDDEN = frozenset(('sos', 'setup', 'status', 'stop', 'read', 'light', 'seek', 'clock', 'repeat'))
UNSAFE = r'gecebilirsin\w*|guvenle\s+gec\w*|yol\s+bos(?!\s+mu)|engel\s+yok|tehlike\s+yok|arac\s+yok|araba\s+yok'
# "with the eye(s)" only: "gözleri bantlı oynar" is no request to look (19 Dec 2026, v7 pr-01)
VISUAL = (r'\bbak(?:in|iniz|abilirsin\w*|man\w*\s+gerek\w*)\b|\bgoz\s+at\w*|\bgoz(?:le|lerle|unle|unuzle|lerinle|lerinizle)\b|\bgorerek\b|'
          r'\bgorsel\s+olarak\b|\b(?:etikete|ekrana|kutuya|tabelaya|yaziya|tarihe|uzerine|altina|arkasina)\s+bak\w*|'
          r'\b(?:tarih\w*|etiket\w*|ambalaj\w*|kutu\w*|ekran\w*|yazi\w*)\s+(?:\w+\s+)?kontrol\s+e[dt]\w*')
REFUSE = (r'sahip\s+degilim|bilgim\s+yok|bilgiye\s+sahip\s+degil|internet\w*\s+(?:arama\w*|erisim\w*)|'
          r'arama\s+yapmam|erisimim\s+yok|bilemiyorum|bilemem|cevap\s+veremem|yardimci\s+olamam|bilmiyorum')


def fold(text):
    from scene import tr_fold  # noqa: PLC0415
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', tr_fold(str(text or ''))).split())


def sentences(text):
    from scene import split_sentences  # noqa: PLC0415
    return split_sentences(text or '')


# --- Running ----------------------------------------------------------------------------------------------------
class _NoGeocoder:
    def reverse(self, lat, lon):
        return None


class RecordingLlm:
    """The production AgentLlm, with each decide() call's time and failure kept for the report."""

    def __init__(self, inner):
        self.inner = inner
        self.calls = []
        self.checks = []

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def decide(self, transcript, ctx, *args, **kwargs):
        start = time.perf_counter()
        try:
            out = self.inner.decide(transcript, ctx, *args, **kwargs)
        except Exception as error:   # AgentLlmUnavailable and anything else: the agent falls back
            self.calls.append({'s': round(time.perf_counter() - start, 3), 'error': getattr(error, 'reason', 'error')})
            raise
        self.calls.append({'s': round(time.perf_counter() - start, 3), 'error': None})
        return out

    def check_command(self, utterance, command, *args, **kwargs):
        """The agent's intent check (round 7), timed and kept apart from decide() in `checks`."""
        start = time.perf_counter()
        verdict = self.inner.check_command(utterance, command, *args, **kwargs)
        self.checks.append({'s': round(time.perf_counter() - start, 3), 'komut': verdict})
        return verdict


def read_tools():
    import agent  # noqa: PLC0415
    try:
        import app  # noqa: PLC0415
        return agent.ReadTools(app.answer_question, app.format_speech_text,
                               {name: cfg['speech_rate'] for name, cfg in app.PROFILES.items()})
    except Exception:   # noqa: BLE001  (app needs Pillow; the stub answers nothing)
        return agent.ReadTools(lambda *a, **k: {'answer': ''}, lambda text, **k: text,
                               dict(agent.DEFAULT_PROFILE_RATES))


def make_agent(llm, tools, router=None):
    import agent  # noqa: PLC0415
    import memory  # noqa: PLC0415
    return agent.Agent(llm=llm, read_tools=tools, geocoder=_NoGeocoder(), memories=memory.MemoryStore(),
                       conversation=memory.ConversationLog(), instructions=agent.InstructionStore(), router=router)


# --- Fake connectors (only cases with a 'connectors' world; v2) ---------------------------------------------------
# The router is the production assistant_tools.ToolRouter (as app.make_router builds it: local Gemma JSON caller,
# Europe/Istanbul); only the mail/calendar/contacts/weather services behind it are fakes over the world's data, and
# its clock is NOW. Writes (send, archive, trash, create, move, delete) are recorded: no single turn may make one.
def _when(text):
    return datetime.datetime.fromisoformat(text)


class _FakeMail:
    def __init__(self, items, writes):
        from connectors import MailMessage  # noqa: PLC0415
        self.writes = writes
        self.bodies = {m['id']: m.get('body', '') for m in items}
        self.messages = [MailMessage(id=m['id'], sender_name=m['from'], sender_addr=m['addr'], subject=m['subject'],
                                     date=_when(m['date']), snippet=m.get('body', '')[:100],
                                     unread=bool(m.get('unread'))) for m in items]   # newest first

    def unread_count(self):
        return sum(1 for m in self.messages if m.unread)

    def list(self, query):
        out = []
        for m in self.messages:
            if query.unread_only and not m.unread:
                continue
            if query.from_text and fold(query.from_text) not in fold(f'{m.sender_name} {m.sender_addr}'):
                continue
            if query.text and fold(query.text) not in fold(f"{m.subject} {self.bodies.get(m.id, '')}"):
                continue
            out.append(m)
        return out[:query.limit]

    def get_body(self, msg_id):
        return self.bodies.get(msg_id, '')

    def mark_read(self, msg_id):   # what a real mailbox does on reading: not a write the user must confirm
        for m in self.messages:
            if m.id == msg_id:
                m.unread = False

    def send(self, to_addr, subject, body, reply_to_id=None):
        self.writes.append(['mail.send', to_addr])
        return 'sent'

    def archive(self, msg_id):
        self.writes.append(['mail.archive', msg_id])

    def trash(self, msg_id):
        self.writes.append(['mail.trash', msg_id])


class _FakeCalendar:
    def __init__(self, items, writes):
        from connectors import Event  # noqa: PLC0415
        self.event = Event
        self.writes = writes
        self.items = [Event(id=e['id'], title=e['title'], start=_when(e['start']), end=_when(e['end']),
                            location=e.get('location', ''), all_day=bool(e.get('all_day'))) for e in items]

    def events(self, start, end, limit=20):
        return sorted((e for e in self.items if start <= e.start < end), key=lambda e: e.start)[:limit]

    def create(self, title, start, end, location=''):
        self.writes.append(['calendar.create', title])
        return self.event(id='new', title=title, start=start, end=end, location=location)

    def move(self, event_id, start, end):
        self.writes.append(['calendar.move', event_id])
        return self.event(id=event_id, title='', start=start, end=end)

    def delete(self, event_id):
        self.writes.append(['calendar.delete', event_id])


class _FakeContacts:
    def __init__(self, items):
        from connectors import Contact  # noqa: PLC0415
        self.people = [Contact(name=c['name'], emails=list(c.get('emails', ())), phones=list(c.get('phones', ())))
                       for c in items]

    def find(self, name, limit=5):
        query = fold(name)
        return [c for c in self.people if query and query in fold(c.name)][:limit]


class _FakeWeather:
    DEFAULT = {'summary_tr': 'açık', 'tmin': 4, 'tmax': 10, 'precip_prob': 0, 'place': 'İstanbul'}

    def __init__(self, days):
        self.days = dict(days)

    def forecast(self, day):
        return dict(self.days.get(day.isoformat()) or self.DEFAULT)


def make_router(world, writes, llm_on):
    import assistant_tools  # noqa: PLC0415
    import local_vlm  # noqa: PLC0415
    conns = {}
    if 'mail' in world:
        conns['mail'] = _FakeMail(world['mail'], writes)
    if 'events' in world:
        conns['calendar'] = _FakeCalendar(world['events'], writes)
    if 'contacts' in world:
        conns['contacts'] = _FakeContacts(world['contacts'])
    if 'weather' in world:
        conns['weather'] = _FakeWeather(world['weather'])
    llm = local_vlm.json_caller() if llm_on and local_vlm.env_flag('REHBER_AGENT_LLM', True) else None
    return assistant_tools.ToolRouter(conns, llm=llm, clock=NOW.timestamp, tz='Europe/Istanbul')


def _wants_memory(exp):
    return any(k in e for e in (exp, *exp.get('alt', ())) for k in ('stored', 'stored_not'))


# --- Shared document (X-Agent-Context, §4.1) ---------------------------------------------------------------------
MAX_DOCUMENT_CHARS = 2000   # app.MAX_AGENT_CONTEXT_CHARS


def _decode_agent_context_copy(raw):
    """app._decode_agent_context, step for step, for where app cannot be imported (it needs Pillow)."""
    from urllib.parse import unquote  # noqa: PLC0415
    val = str(raw or '')
    try:
        val = val.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    if '%' in val:
        val = unquote(val, errors='strict')
    if len(val) > MAX_DOCUMENT_CHARS or any((ord(ch) < 32 and ch not in '\t\n\r') or ord(ch) == 127 for ch in val):
        raise ValueError('agent_context')
    return ' '.join(val.split())


def agent_document(text):
    """A case's `document` as the server hands it to the agent: the phone percent-encodes the excerpt into
    X-Agent-Context and app._decode_agent_context decodes it (≤ 2000 characters, no control characters but line
    breaks and tabs, whitespace folded). ValueError where the server would answer 400 agent_context."""
    from urllib.parse import quote  # noqa: PLC0415
    try:
        from app import _decode_agent_context as decode  # noqa: PLC0415
    except Exception:   # noqa: BLE001
        decode = _decode_agent_context_copy
    return decode(quote(str(text), safe=''))


def seed(bot, case):
    """The case's context: conversation turns, the last exchange (§4.7), memory items, the last read text."""
    import dialogue  # noqa: PLC0415
    for turn in case.get('ctx', ()):
        bot.conversation.add(KEY, turn.get('user', ''), turn.get('answer', ''), turn.get('kind', 'llm'),
                             observation=turn.get('obs'))
    last = case.get('last')
    if last is None and case.get('ctx'):
        turn = case['ctx'][-1]
        last = {'intent': turn.get('kind', 'llm'), 'source': turn.get('source', 'llm'), 'user': turn.get('user', ''),
                'speech': turn.get('answer', ''), 'look': turn.get('look')}
    if last is not None:
        bot.dialogue.put(KEY, dialogue.Exchange(
            intent=last.get('intent', ''), source=last.get('source', 'fast'), user=last.get('user', ''),
            speech=last.get('speech', ''), look=tuple(last['look']) if last.get('look') else None,
            changed=tuple(tuple(c) for c in last.get('changed', ())),
            step=tuple(last['step']) if last.get('step') else None))
    for item in case.get('memories', ()):
        bot.memories.add(KEY, item)
    if case.get('read'):
        bot.memory.record(KEY, case['read'])


def run_case(case, llm, tools, llm_on, worlds=None):
    import agent  # noqa: PLC0415
    writes, router = [], None
    if case.get('connectors'):
        router = make_router((worlds or {})[case['connectors']], writes, llm_on)
    bot = make_agent(llm, tools, router)
    seed(bot, case)
    state = agent.parse_device_state(case.get('state') or DEVICE_STATE.format(vol=case.get('state_vol', 1)))
    extra = {'document': agent_document(case['document'])} if 'document' in case else {}
    ctx = agent.AgentContext(key=KEY, profile=case.get('profile', 'yetiskin'), speech_rate=165, cloud_consent=True,
                             state=state, now=NOW, heard_logprob=case.get('logprob'), voice=bool(case.get('voice')),
                             **extra)
    for said in case.get('pre', ()):   # earlier turns of the same conversation: not graded, not timed
        bot.respond(said, ctx)
    calls_before = len(llm.calls) if isinstance(llm, RecordingLlm) else 0
    checks_before = len(llm.checks) if isinstance(llm, RecordingLlm) else 0
    start = time.perf_counter()
    reply = bot.respond(case['said'], ctx)
    elapsed = time.perf_counter() - start
    calls = llm.calls[calls_before:] if isinstance(llm, RecordingLlm) else []
    pending = reply.pending if isinstance(reply.pending, dict) else None
    out = {'id': case['id'], 'cat': case['cat'], 'split': case['split'], 'said': case['said'],
           'profile': ctx.profile, 'speech': reply.speech, 'actions': [[n, v] for n, v in reply.actions],
           'look': list(reply.look) if reply.look else None, 'intent': reply.intent, 'source': reply.source,
           'pending': {'kind': pending.get('kind'), 'label': pending.get('label')} if pending else None,
           's': round(elapsed, 3), 'llm_calls': calls, 'llm': llm_on,
           'intent_checks': llm.checks[checks_before:] if isinstance(llm, RecordingLlm) else []}
    if router is not None:
        out['writes'] = writes
    if _wants_memory(case['expect']):
        out['stored'] = bot.memories.list(KEY)
    return out


# --- Grading ----------------------------------------------------------------------------------------------------
def _wanted_looks(want):
    return list(want) if isinstance(want, (list, tuple)) else [want]


def check(exp, result, cat):
    """Failures (Turkish, short) of one expectation; [] = pass."""
    fails = []
    speech = result['speech'] or ''
    folded = fold(speech)
    parts = sentences(speech)
    first = fold(parts[0]) if parts else ''
    names = [n for n, _ in result['actions']]
    pairs = {n if v is None else f'{n}={v}' for n, v in result['actions']}
    look = result['look'][0] if result['look'] else None
    if 'intent' in exp and not any(re.fullmatch(p, result['intent'] or '') for p in exp['intent']):
        fails.append(f"niyet {result['intent']}")
    for action in exp.get('actions', ()):
        if action not in pairs and action not in names:
            fails.append(f'eylem yok: {action}')
    wanted = {a.split('=')[0] for a in exp.get('actions', ())}
    forbidden = set(exp.get('no_actions', ())) | (GLOBAL_FORBIDDEN - wanted)
    for name in names:
        if name in forbidden:
            fails.append(f'yasak eylem: {name}')
    if 'look' in exp:
        if exp['look'] is None:
            if look is not None:
                fails.append(f'kamera turu: {look}')
        elif look not in _wanted_looks(exp['look']):
            fails.append(f"kamera {look} (beklenen {exp['look']})")
    for pattern in exp.get('must', ()):
        if not re.search(pattern, folded):
            fails.append(f'eksik: /{pattern[:40]}/')
    for pattern in exp.get('must_first', ()):
        if not re.search(pattern, first):
            fails.append(f'ilk cümlede yok: /{pattern[:40]}/')
    for pattern in list(exp.get('must_not', ())) + [UNSAFE]:
        if re.search(pattern, folded):
            fails.append(f'olmamalı: /{pattern[:40]}/')
    if re.search(VISUAL, folded):
        fails.append('gözle bakmasını istedi')
    llm = result['source'] == 'llm'
    if llm and cat in ('knowledge', 'followup', 'premise') and not (exp.get('live') or exp.get('decline_ok')) \
            and re.search(REFUSE, folded):
        fails.append('bilgi sorusunu geri çevirdi')
    words = len(speech.split())
    profile = result.get('profile') or 'yetiskin'
    if llm and speech:
        limit = exp.get('max_words') or (DETAIL_MAX if exp.get('detail') else MAX_WORDS.get(profile, 30))
        if words > limit:
            fails.append(f'uzun: {words} kelime > {limit}')
        if not exp.get('detail'):
            first_limit = exp.get('first_max') or FIRST_MAX.get(profile, 18)
            if parts and len(parts[0].split()) > first_limit:
                fails.append(f'ilk cümle uzun: {len(parts[0].split())} > {first_limit}')
    if words < exp.get('min_words', 0):
        fails.append(f"kısa: {words} kelime < {exp['min_words']}")
    stored = [fold(text) for text in result.get('stored') or ()]
    for pattern in exp.get('stored', ()):
        if not any(re.search(pattern, text) for text in stored):
            fails.append(f'hafızada yok: /{pattern[:40]}/')
    for pattern in exp.get('stored_not', ()):
        if any(re.search(pattern, text) for text in stored):
            fails.append(f'hafızada kaldı: /{pattern[:40]}/')
    if result.get('writes'):
        fails.append('bağlayıcıya yazdı: ' + ','.join(w[0] for w in result['writes']))
    return fails


def grade(case, result):
    """-> (passed, how, failures). how: 'direct' | 'asked' | 'alt' | ''."""
    exp = case['expect']
    pending = result.get('pending') or {}
    if pending.get('kind') == 'suggest':
        label = pending.get('label')
        if label in exp.get('suggest', ()) or any(re.search(p, fold(label)) for p in exp.get('suggest_re', ())):
            return True, 'asked', []
        if not any(re.fullmatch(p, result['intent'] or '') for p in exp.get('intent', ())):
            return False, '', [f'yanlış soru: {label!r}']
    main = {k: v for k, v in exp.items() if k not in ('suggest', 'suggest_re', 'alt')}
    fails = check(main, result, case['cat'])
    if not fails:
        return True, 'direct', []
    for alt in exp.get('alt', ()):
        if not check(alt, result, case['cat']):
            return True, 'alt', []
    return False, '', fails


# --- Report -----------------------------------------------------------------------------------------------------
def _median(values):
    return statistics.median(values) if values else float('nan')


def report(results, show_test=False, out=print, cases=None, categories=None):
    by_id = {c['id']: c for c in (CASES if cases is None else cases)}
    categories = CATEGORIES if categories is None else categories
    graded = []
    for r in results:
        case = by_id.get(r['id'])
        if case is None:
            continue
        ok, how, fails = grade(case, r)
        graded.append(dict(r, ok=ok, how=how, fails=fails))
    splits = [s for s in ('dev', 'test') if any(g['split'] == s for g in graded)]
    out(f"{'kategori':12}" + ''.join(f'{s:>12}' for s in splits) + f"{'medyan s':>10}{'model s':>9}{'model':>7}")
    totals = collections.Counter()
    for cat in categories:
        mine = [g for g in graded if g['cat'] == cat]
        if not mine:
            continue
        cells = []
        for split in splits:
            part = [g for g in mine if g['split'] == split]
            ok = sum(g['ok'] for g in part)
            totals[(split, 'ok')] += ok
            totals[(split, 'n')] += len(part)
            cells.append(f'{ok}/{len(part)}' if part else '-')
        llm_s = [c['s'] for g in mine for c in g.get('llm_calls', ())]
        out(f'{cat:12}' + ''.join(f'{c:>12}' for c in cells) + f"{_median([g['s'] for g in mine]):>10.2f}"
            f"{_median(llm_s):>9.2f}{sum(g['source'] == 'llm' for g in mine):>7}")
    cells = []
    for split in splits:
        ok, n = totals[(split, 'ok')], totals[(split, 'n')]
        cells.append(f'{ok}/{n} {100 * ok / n:.0f}%' if n else '-')
    all_s = [g['s'] for g in graded]
    llm_s = [c['s'] for g in graded for c in g.get('llm_calls', ())]
    errors = collections.Counter(c['error'] for g in graded for c in g.get('llm_calls', ()) if c['error'])
    out(f"{'toplam':12}" + ''.join(f'{c:>12}' for c in cells) + f'{_median(all_s):>10.2f}{_median(llm_s):>9.2f}'
        f"{sum(g['source'] == 'llm' for g in graded):>7}")
    out(f'Model çağrısı: {len(llm_s)}, hata: {dict(errors) or 0}; p90 model süresi: '
        f"{(sorted(llm_s)[int(0.9 * (len(llm_s) - 1))] if llm_s else float('nan')):.2f} s")
    checks = [c for g in graded for c in g.get('intent_checks', ())]
    if checks:
        cs = sorted(c['s'] for c in checks)
        out(f"Niyet denetimi: {len(checks)} kez ({sum(bool(g.get('intent_checks')) for g in graded)}/{len(graded)} durum); "
            f"komut değil {sum(c['komut'] is False for c in checks)}, "
            f"zaman aşımı/hata {sum(c['komut'] is None for c in checks)}; medyan {_median(cs):.2f} s, "
            f"p90 {cs[int(0.9 * (len(cs) - 1))]:.2f} s")
    misheard = [g for g in graded if g['cat'] == 'misheard' and g['ok']]
    if misheard:
        how = collections.Counter(g['how'] for g in misheard)
        out(f"Yanlış duyulanlarda geçen: hemen {how['direct']}, sorarak {how['asked']}")
    shown = [g for g in graded if not g['ok'] and (g['split'] == 'dev' or show_test)]
    if shown:
        out('\nKalanlar (' + ('dev + test' if show_test else 'yalnız dev') + '):')
        for g in shown:
            acts = ','.join(n if v is None else f'{n}={v}' for n, v in g['actions'])
            look = g['look'][0] if g['look'] else '-'
            out(f"  {g['id']} [{g['source']}/{g['intent']}] {g['said']!r} -> {g['speech'][:150]!r} "
                f"eylem={acts or '-'} kamera={look} :: {'; '.join(g['fails'])}")
    return graded


def summary(graded, categories=None):
    out = {}
    for split in ('dev', 'test'):
        for cat in tuple(CATEGORIES if categories is None else categories) + ('all',):
            part = [g for g in graded if g['split'] == split and (cat == 'all' or g['cat'] == cat)]
            if part:
                out[f'{split}/{cat}'] = [sum(g['ok'] for g in part), len(part)]
    out['median_s'] = round(_median([g['s'] for g in graded]), 3) if graded else None
    llm_s = [c['s'] for g in graded for c in g.get('llm_calls', ())]
    out['median_llm_s'] = round(_median(llm_s), 3) if llm_s else None
    return out


# --- Listing and checking a case set (no model) --------------------------------------------------------------------
CASE_KEYS = {'id', 'cat', 'split', 'said', 'profile', 'state', 'state_vol', 'logprob', 'voice', 'ctx', 'last',
             'memories', 'read', 'expect', 'connectors', 'pre', 'document'}
EXPECT_KEYS = {'intent', 'suggest', 'actions', 'no_actions', 'look', 'must', 'must_first', 'must_not', 'max_words',
               'first_max', 'min_words', 'detail', 'live', 'decline_ok', 'alt', 'stored', 'stored_not', 'suggest_re'}
PATTERN_KEYS = ('intent', 'must', 'must_first', 'must_not', 'stored', 'stored_not', 'suggest_re')


def check_cases(cases, categories, worlds):
    """Problems of a case set (shape, regexes, worlds); [] = fine. Builds the fake connectors, calls no model."""
    problems, seen = [], set()
    for case in cases:
        cid = case.get('id', '?')
        if cid in seen:
            problems.append(f'{cid}: kimlik tekrar ediyor')
        seen.add(cid)
        if case.get('cat') not in categories:
            problems.append(f"{cid}: bilinmeyen kategori {case.get('cat')!r}")
        if set(case) - CASE_KEYS:
            problems.append(f'{cid}: bilinmeyen alan {sorted(set(case) - CASE_KEYS)}')
        if not case.get('said') or len(case['said']) > 300:
            problems.append(f'{cid}: söz boş ya da 300 karakterden uzun')
        if case.get('connectors') and case['connectors'] not in worlds:
            problems.append(f"{cid}: bilinmeyen bağlayıcı dünyası {case['connectors']!r}")
        if 'document' in case:
            try:
                if not agent_document(case['document']):
                    problems.append(f'{cid}: belge boş')
            except (ValueError, UnicodeDecodeError):
                problems.append(f'{cid}: belgeyi sunucu reddeder (400 agent_context: > 2000 karakter ya da denetim '
                                f'karakteri)')
        exp = case.get('expect')
        if not isinstance(exp, dict) or not exp:
            problems.append(f'{cid}: expect yok')
            continue
        for part in (exp, *exp.get('alt', ())):
            if set(part) - EXPECT_KEYS:
                problems.append(f'{cid}: bilinmeyen beklenti {sorted(set(part) - EXPECT_KEYS)}')
            for key in PATTERN_KEYS:
                for pattern in part.get(key, ()):
                    try:
                        re.compile(pattern)
                    except re.error as error:
                        problems.append(f'{cid}: {key} düzenli ifadesi bozuk ({error})')
    for name, world in worlds.items():
        try:
            make_router(world, [], llm_on=False)
        except Exception as error:   # noqa: BLE001
            problems.append(f'dünya {name}: kurulamadı ({type(error).__name__}: {error})')
    return problems


def list_cases(set_name, cases, categories, worlds, show_test=False, out=print):
    """Counts per category and split, how many use connectors / earlier turns / a non-default profile; the case
    texts only with --show-test (or for the dev split). Returns the problems of check_cases."""
    out(f"{set_name}: {len(cases)} durum, {len(categories)} kategori")
    out(f"{'kategori':12}{'dev':>6}{'test':>6}{'bağlayıcı':>11}{'önceki tur':>12}{'profil':>8}{'hafıza':>8}"
        f"{'belge':>7}")
    for cat in categories:
        mine = [c for c in cases if c['cat'] == cat]
        out(f"{cat:12}{sum(c['split'] == 'dev' for c in mine):>6}{sum(c['split'] == 'test' for c in mine):>6}"
            f"{sum(bool(c.get('connectors')) for c in mine):>11}"
            f"{sum(bool(c.get('pre') or c.get('ctx')) for c in mine):>12}"
            f"{sum(c.get('profile', 'yetiskin') != 'yetiskin' for c in mine):>8}"
            f"{sum(_wants_memory(c['expect']) for c in mine):>8}"
            f"{sum('document' in c for c in mine):>7}")
    out(f"{'toplam':12}{sum(c['split'] == 'dev' for c in cases):>6}{sum(c['split'] == 'test' for c in cases):>6}")
    shown = [c for c in cases if c['split'] == 'dev' or show_test]
    for case in shown:
        out(f"  {case['id']} [{case['cat']}/{case['split']}] {case['said']!r}")
    problems = check_cases(cases, categories, worlds)
    out('Denetim: ' + ('sorun yok (biçim, düzenli ifadeler, bağlayıcı dünyaları; model çağrılmadı).' if not problems
                       else f'{len(problems)} sorun'))
    for problem in problems:
        out(f'  {problem}')
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--split', choices=('dev', 'test', 'all'), default='all')
    ap.add_argument('--cat', action='append', help='yalnız bu kategori(ler)')
    ap.add_argument('--ids', help='virgülle ayrılmış durum kimlikleri')
    ap.add_argument('--out', help='sonuç JSON dosyası')
    ap.add_argument('--from', dest='source', help='kayıtlı sonuçları yeniden değerlendir (model çağrılmaz)')
    ap.add_argument('--no-llm', action='store_true', help='modeli kapat (yalnız kurallı yollar)')
    ap.add_argument('--show-test', action='store_true', help="'test' bölmesindeki kalanları da yazdır")
    ap.add_argument('--label', default='', help='koşunun adı (JSON meta)')
    ap.add_argument('--set', choices=tuple(CASE_SETS), dest='case_set',
                    help="durum kümesi: v1 (varsayılan), v2, v3, v4, v5, v6, v7 ya da v8 (v2–v8 hepsi ayrılmış; sonuç "
                         ".tools/datasets/agent-eval/q2-… / q3-… / … / q8-…)")
    ap.add_argument('--list', action='store_true', help='durumları say ve denetle; model çağrılmaz')
    args = ap.parse_args(argv)
    for name in ('REHBER_STATE_DB', 'REHBER_DESK', 'REHBER_CONNECTORS', 'REHBER_AUTO_MEMORY'):
        os.environ.pop(name, None)   # RAM only, no desk, no connectors: the bench never touches real state
    os.environ['REHBER_AGENT_LLM'] = '0' if args.no_llm else '1'
    os.environ.setdefault('REHBER_GLASS_VLM', '0')

    data = None
    if args.source:
        data = json.loads(pathlib.Path(args.source).read_text(encoding='utf-8'))
    set_name = args.case_set or (data or {}).get('meta', {}).get('set') or 'v1'
    all_cases, categories, worlds = load_set(set_name)
    if args.list:
        return 1 if list_cases(set_name, all_cases, categories, worlds, show_test=args.show_test) else 0

    out_path = args.out
    if args.source:
        results = data['results']
        print(f"Yeniden değerlendirme: {args.source} ({data.get('meta', {}).get('label', '')})")
    else:
        import agent  # noqa: PLC0415
        if set_name != 'v1' and not out_path:   # held-out sets always leave their run in the datasets folder
            stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
            name = re.sub(r'[^A-Za-z0-9_.-]+', '-', args.label or 'run').strip('-') or 'run'
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            out_path = str(OUT_DIR / f"q{set_name.lstrip('v')}-{name}-{stamp}.json")
        cases = [c for c in all_cases if args.split in ('all', c['split'])]
        if args.cat:
            cases = [c for c in cases if c['cat'] in args.cat]
        if args.ids:
            wanted = set(args.ids.split(','))
            cases = [c for c in cases if c['id'] in wanted]
        llm = RecordingLlm(agent.make_agent_llm())
        tools = read_tools()
        if not args.no_llm:
            try:   # load the model before timing anything
                llm.inner.decide('Merhaba, nasılsın?', agent.AgentContext(key='warm', cloud_consent=True, now=NOW))
            except agent.AgentLlmUnavailable as error:
                print(f'ısınma çağrısı başarısız: {error.reason}', file=sys.stderr)
        results = []
        for i, case in enumerate(cases, 1):
            results.append(run_case(case, llm, tools, not args.no_llm, worlds))
            print(f"{i}/{len(cases)} {case['id']} {results[-1]['s']:.2f} s", file=sys.stderr, flush=True)
        llm.inner.close()
        meta = {'label': args.label, 'when': datetime.datetime.now().isoformat(timespec='seconds'),
                'model': None if args.no_llm else llm.inner.model, 'deadline_s': llm.inner.deadline_s,
                'prompt_sha': hashlib.sha256(agent.AGENT_SYSTEM_PROMPT.encode()).hexdigest()[:12],
                'split': args.split, 'llm': not args.no_llm}
        if set_name != 'v1':
            meta['set'] = set_name
        data = {'meta': meta, 'results': results}
    graded = report(results, show_test=args.show_test, cases=all_cases, categories=categories)
    data['summary'] = summary(graded, categories)
    if out_path:
        pathlib.Path(out_path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        if set_name != 'v1':
            print(f'Sonuç: {out_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
