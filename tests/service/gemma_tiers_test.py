"""Gemma for everything the wristband does (11 Dec 2026): agent and glass tiers on Ollama, defaults, consent.
No real model: every tier gets a FakeOllama `post` (ollama_fakes.py) or stays unused."""
import io
import os
import socket
import sys
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'services' / 'ocr'))
sys.path.insert(0, str(HERE))
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import agent_test as at  # noqa: E402
import glass_test as gt  # noqa: E402
import glass  # noqa: E402
import local_vlm  # noqa: E402
from agent import AGENT_SCHEMA, AGENT_SYSTEM_PROMPT, AgentLlm, AgentLlmUnavailable, OllamaAgentLlm, make_agent_llm  # noqa: E402
from app import App  # noqa: E402
from glass import GlassFinder, OllamaGlassFinder, make_glass_finder  # noqa: E402
from ollama_fakes import FakeOllama, images, ollama_reply, system_text, user_text  # noqa: E402


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


def gemma(content, error=None, done_reason='stop'):
    """A FakeOllama answering `content` (a dict is sent as JSON), or raising `error`."""
    return FakeOllama(ollama_reply(content, done_reason=done_reason, prompt_eval_count=300, eval_count=40), error=error)


class Defaults(unittest.TestCase):
    def test_everything_defaults_to_gemma(self):
        clean = {'REHBER_AGENT_LLM': '', 'REHBER_GLASS_VLM': '',
                 'REHBER_SCENE_ENABLED': '', 'REHBER_OLLAMA_MODEL': '', 'REHBER_OLLAMA_URL': ''}
        self.assertIs(OllamaAgentLlm, AgentLlm)
        self.assertIs(OllamaGlassFinder, GlassFinder)
        with patch.dict(os.environ, clean):
            llm, finder = make_agent_llm(), make_glass_finder()
            self.assertIsInstance(llm, OllamaAgentLlm)
            self.assertIsInstance(finder, OllamaGlassFinder)
            for tier in (llm, finder):
                self.assertTrue(tier.local)
                self.assertEqual((tier.model, tier.url, tier.status()),
                                 ('gemma4:e4b-it-q4_K_M', 'http://127.0.0.1:11434', 'ok'))
        with patch.dict(os.environ, dict(clean, REHBER_AGENT_LLM='0', REHBER_SCENE_ENABLED='0')):
            self.assertEqual(make_agent_llm().status(), 'disabled')
            self.assertEqual(make_glass_finder().status(), 'disabled')  # follows the scene switch
        with patch.dict(os.environ, dict(clean, REHBER_SCENE_ENABLED='0', REHBER_GLASS_VLM='1')):
            self.assertEqual(make_glass_finder().status(), 'ok')        # an explicit glass switch wins
        # The old provider switch is gone: it can no longer select a cloud model.
        with patch.dict(os.environ, dict(clean, REHBER_VLM_PROVIDER='anthropic')):
            for tier in (make_agent_llm(), make_glass_finder()):
                self.assertIn(type(tier), (AgentLlm, GlassFinder))
                self.assertEqual((tier.local, tier.status()), (True, 'ok'))

    def test_env_flag(self):
        for raw, expected in (('1', True), ('on', True), ('0', False), ('no', False), ('', 'd'), ('belki', 'd')):
            with patch.dict(os.environ, {'X_FLAG': raw}):
                self.assertEqual(local_vlm.env_flag('X_FLAG', 'd'), expected, raw)


class AgentTier(unittest.TestCase):
    def test_request_and_validation(self):
        fake = gemma({'actions': [], 'look_mode': 'none', 'look_question': '', 'speech': 'Merhaba, buradayım.'})
        llm = OllamaAgentLlm(url='http://gemma:11434', enabled=True, deadline_s=5, post=fake)
        self.addCleanup(llm.close)
        out = llm.decide('bana bir şey söyle', at.make_ctx())
        self.assertEqual(out['speech'], 'Merhaba, buradayım.')
        payload = fake.calls[-1]
        self.assertEqual(fake.posts[-1], ('http://gemma:11434/api/chat', 5.0))
        self.assertEqual((payload['format'], system_text(payload)), (AGENT_SCHEMA, AGENT_SYSTEM_PROMPT))
        self.assertNotIn('images', payload['messages'][1])
        self.assertIn('bana bir şey söyle', user_text(payload))

    def test_failures_degrade(self):
        for fake, reason in ((gemma('düz metin'), 'malformed'),
                             (gemma({'speech': 'x'}), 'malformed'),
                             (gemma('{}', done_reason='length'), 'max_tokens'),
                             (gemma('', error=ConnectionRefusedError()), 'connection'),
                             (gemma('', error=TimeoutError()), 'timeout')):
            llm = OllamaAgentLlm(url='http://g', enabled=True, deadline_s=5, post=fake)
            self.addCleanup(llm.close)
            with self.assertRaises(AgentLlmUnavailable) as ctx:
                llm.decide('serbest bir istek', at.make_ctx())
            self.assertEqual(ctx.exception.reason, reason)

    def test_the_deadline_shuts_the_socket(self):
        # Ollama works on an answer until its client goes away: a call nobody waits for keeps the one GPU slot.
        for ask in (lambda llm: llm.decide('serbest bir istek', at.make_ctx()),
                    lambda llm: llm.check_command('sesi açar mısın', 'sesi aç', deadline_s=0.1)):
            left, server = socket.socketpair()
            cut = threading.Event()

            def post(url, payload, timeout_s, call=None):
                call._attach(left)
                try:
                    left.settimeout(5)
                    if left.recv(1) == b'':   # shut from the waiting thread
                        cut.set()
                    raise ConnectionResetError
                finally:
                    call._detach()
            post.takes_call = True
            llm = OllamaAgentLlm(url='http://g', enabled=True, deadline_s=0.1, post=post)
            with left, server:
                try:
                    self.assertIsNone(ask(llm))
                except AgentLlmUnavailable as error:
                    self.assertEqual(error.reason, 'timeout')
                self.assertTrue(cut.wait(2))
                llm.close()

    def test_a_prompt_that_does_not_fit_is_shortened_once(self):
        too_long = b'{"error":"the prompt is longer than the context length currently available to the model"}'
        good = ollama_reply({'actions': [], 'look_mode': 'none', 'look_question': '', 'speech': 'Toplantı ikide.'})
        for fits_after, reason in ((1, None), (2, 'context_length')):
            asked = []

            def post(url, payload, timeout_s):
                asked.append(user_text(payload))
                if len(asked) <= fits_after:
                    raise urllib.error.HTTPError(url, 400, 'Bad Request', None, io.BytesIO(too_long))
                return good
            llm = OllamaAgentLlm(url='http://g', enabled=True, deadline_s=5, post=post)
            self.addCleanup(llm.close)
            context = '<konusma>\n' + 'kullanıcı: eski söz\n' * 200 + 'kullanıcı: en yeni söz\n</konusma>'
            try:
                out = llm.decide('toplantı kaçta?', at.make_ctx(), context=context, document='Toplantı saat 14.00.')
                self.assertEqual((out['speech'], reason), ('Toplantı ikide.', None))
            except AgentLlmUnavailable as error:
                self.assertEqual(error.reason, reason)
            self.assertEqual(len(asked), 2)
            self.assertLess(len(asked[1]), len(asked[0]) * 0.7)
            for part in ('en yeni söz\n</konusma>', '<konusma>', 'Toplantı saat 14.00.', '<kullanici>toplantı kaçta?</kullanici>'):
                self.assertIn(part, asked[1])

    def test_an_unsafe_model_action_is_still_filtered(self):
        # The strict validator still runs on the local model: it cannot switch off the safety sound on its own.
        fake = gemma({'actions': [{'name': 'sounds', 'value': '-smoke'}], 'look_mode': 'none',
                      'look_question': '', 'speech': 'Duman alarmını kapattım.'})
        llm = OllamaAgentLlm(url='http://g', enabled=True, deadline_s=5, post=fake)
        self.addCleanup(llm.close)
        out = llm.decide('bugün hava nasıl', at.make_ctx())
        self.assertNotIn(('sounds', '-smoke'), out['actions'])
        self.assertNotIn('kapattım', out['speech'])


    def test_a_stop_the_user_did_not_ask_for_is_dropped(self):
        # Seen live with gemma4:e4b on 11 Dec 2026: "Bana kısa bir moral cümlesi söyle" -> speech + stop.
        reply = {'actions': [{'name': 'stop', 'value': ''}], 'look_mode': 'none', 'look_question': '',
                 'speech': 'Her gün yeni bir başlangıçtır.'}
        for text, kept in (('bana kısa bir moral cümlesi söyle', False), ('tamam yeter dur artık', True),
                           ('okumayı iptal et', True), ('şunu kapat', True)):
            llm = OllamaAgentLlm(url='http://g', enabled=True, deadline_s=5, post=gemma(reply))
            self.addCleanup(llm.close)
            out = llm.decide(text, at.make_ctx())
            self.assertEqual(('stop', None) in out['actions'], kept, text)


class GlassTier(unittest.TestCase):
    def setUp(self):
        self.poses = [gt.pose(45, yaw_right=-30), gt.pose(45, yaw_right=15)]
        shards = [gt.shard(1, gt.box_at(self.poses[0], 70, 40, half=6))]
        self.fake = gt.ScanOllama(gt.glass_reply(gt.frame_flags(2), shards))
        self.finder = OllamaGlassFinder(url='http://g', enabled=True, deadline_s=5, post=self.fake)
        self.addCleanup(self.finder.close)

    def test_every_frame_is_asked_about(self):
        result = glass.scan(self.finder, [gt.make_jpeg(), gt.make_jpeg()], self.poses, gt.CAMERA, cloud_consent=True)
        self.assertEqual(result.status, 'found')
        self.assertEqual([len(images(c)) for c in self.fake.calls], [1, 1])   # one frame per request
        self.assertEqual(self.fake.calls[-1]['format'], glass.GLASS_SCHEMA)

    def test_http_scan_needs_no_cloud_consent_with_the_local_model(self):
        app = App(gt.TOKEN, gt.FakeEngine(), glass_finder=self.finder)
        http = gt.GlassHttpTest()
        http.poses, http.frames = self.poses, [gt.make_jpeg(), gt.make_jpeg()]
        status, headers, _ = http.call(app, HTTP_X_CLOUD_CONSENT=None)
        self.assertEqual((status, headers['X-Glass-Status']), ('200 OK', 'found'))
        # A finder that is not local (a model off this server) still needs the consent header.
        cloud, cloud_fake = gt.make_finder(gt.glass_reply(gt.frame_flags(2), []), finder_cls=gt.CloudGlassFinder)
        self.addCleanup(cloud.close)
        status, headers, _ = http.call(App(gt.TOKEN, gt.FakeEngine(), glass_finder=cloud), HTTP_X_CLOUD_CONSENT=None)
        self.assertEqual((headers['X-Glass-Status'], cloud_fake.calls), ('no_consent', []))


class AgentConsent(at.HttpBase):
    def test_all_local_tiers_count_as_consent(self):
        app = self.make_app()
        seen = []
        real = self.agent.respond

        def spy(transcript, ctx):
            seen.append(ctx.cloud_consent)
            return real(transcript, ctx)
        self.agent.respond = spy
        self.say(app, 'saat kaç')
        self.assertEqual(seen, [False])                       # the fake engine has no local scene tier: header needed
        self.engine.scene = type('Local', (), {'local': True})()
        self.agent.llm.local = True
        app.glass.local = True
        self.say(app, 'saat kaç')
        self.assertEqual(seen, [False, True])                 # all on Gemma: nothing leaves the server
        self.agent.llm.local = False
        self.say(app, 'saat kaç')
        self.assertEqual(seen[-1], False)                     # one non-local tier left: header needed again


if __name__ == '__main__':
    unittest.main()
