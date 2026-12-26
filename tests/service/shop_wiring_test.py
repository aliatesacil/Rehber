#!/usr/bin/env python3
"""Siparişin asistana bağlanması: yönlendirici, bileklik asistanının "evet"i, kurulum komutu (§4.18). Tarayıcı açılmaz."""
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'tests' / 'service'), str(ROOT / 'scripts' / 'hardware')]

import assistant_tools  # noqa: E402
import connect_accounts  # noqa: E402
import connectors  # noqa: E402
import memory  # noqa: E402
import shop_order  # noqa: E402
from agent_test import make_agent, make_ctx  # noqa: E402
from shop_order_test import ADDRESS  # noqa: E402

SITE = {'name': 'Örnek Market', 'url': 'https://ornek.example/', 'search': 'https://ornek.example/ara?q={q}'}


class FakeFlow:
    """The browser's part, already tested with real pages (shop_order_test.py)."""
    pressed = []
    basket, added, left, keep = 0, None, None, None

    def __init__(self, *a, **k):
        pass

    def check_basket(self):
        pass

    def undo(self):
        self.added = None
        return 'out'

    def search(self, query):
        return [shop_order.Item('Selpak Tuvalet Kağıdı', 289.9, 'u1'), shop_order.Item('Solo Tuvalet Kağıdı', 199.9, 'u2')]

    def open(self, item):
        self.item = item

    def product(self, item):
        return {'name': item.name, 'price': item.price, 'picks': [], 'asked': {}, 'page': {}}

    def add(self, *a):
        self.added = {'name': self.item.name, 'count': 1}

    def checkout(self, product, count):
        return shop_order.Summary(product['name'], count, 319.8, 29.9, 'kapıda nakit', ['Mesafeli satış sözleşmesi'], 5)

    def finish(self, summary):
        FakeFlow.pressed.append(summary.product)
        return 'done', 'A-1234'


class FakeBrowser:
    def start(self):
        return self

    def close(self):
        pass


class WiringTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='rehber-siparis-')
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name) / 'baglanti'
        patch = mock.patch.object(shop_order, 'Flow', FakeFlow)
        patch.start()
        self.addCleanup(patch.stop)
        FakeFlow.pressed = []
        self.tool = shop_order.ShopTool([SITE], ADDRESS, self.dir, browser=FakeBrowser())
        self.agent = make_agent()
        self.agent.router = assistant_tools.ToolRouter({'shop': self.tool})

    def say(self, text, **state):
        return self.agent.respond(text, make_ctx(state=state, voice=True))

    def test_an_order_by_voice_from_the_wristband(self):
        self.assertIn('Hangisi', self.say('tuvalet kağıdı sipariş et').speech)
        self.assertIn('Toplam 319,80 lira', self.say('ikincisi').speech)
        self.assertEqual(FakeFlow.pressed, [])
        self.assertIn('Sipariş verildi', self.say('evet').speech)
        self.assertEqual(FakeFlow.pressed, ['Solo Tuvalet Kağıdı'])
        self.assertNotIn('Sipariş verildi', self.say('evet').speech)
        self.assertEqual(len(FakeFlow.pressed), 1)

    def test_anything_but_a_clear_yes_orders_nothing(self):
        for answer in ('hayır', 'tamam', 'olur', 'devam', 'saat kaç', 'önümde ne var', 'belki'):
            self.say('tuvalet kağıdı sipariş et')
            self.say('birincisi')
            got = self.say(answer).speech
            self.assertEqual(FakeFlow.pressed, [], answer)
            if answer == 'hayır':
                self.assertIn('Ürünü sepetten çıkardım', got)

    def test_its_own_commands_stay_the_wristbands(self):
        for text, intent in (('imdat', 'sos'), ('saat kaç', 'time'), ('oku', 'read')):
            self.say('tuvalet kağıdı sipariş et')
            self.assertEqual(self.say(text).intent, intent, text)

    def test_without_a_shop_it_says_so(self):
        for router in (None, assistant_tools.ToolRouter({})):
            self.agent.router = router
            got = self.say('iki paket tuvalet kağıdı sipariş et')
            self.assertIn('mağaza', got.speech)
            self.assertEqual(got.intent, 'shop_off')

    def test_what_the_shop_said_never_reaches_a_model(self):
        self.assertEqual(memory.connector_kind('shop_order'), 'shop')
        self.say('tuvalet kağıdı sipariş et')
        self.assertNotIn('Selpak', json.dumps(self.agent.conversation.recent('k'), ensure_ascii=False))

    def test_a_yes_that_was_not_spoken_orders_nothing(self):
        self.say('tuvalet kağıdı sipariş et')
        self.say('birincisi')
        self.agent.respond('evet', make_ctx())        # typed, a key or an arm gesture
        self.assertEqual(FakeFlow.pressed, [])

    def test_at_the_desk(self):
        try:
            import rehber_masa
        except ImportError as e:
            raise unittest.SkipTest(f'köprünün Python\'u gerekli: {e}') from e
        from desk_alarm_test import FakePort, FakeReader
        bridge = rehber_masa.DeskBridge(FakePort(), FakeReader(), log=lambda *a: None)
        bridge.router = assistant_tools.ToolRouter({'shop': self.tool}, polite=True)
        self.assertIn('Hangisi', bridge.ask('tuvalet kağıdı sipariş et')['answer'])
        got = bridge.ask('birincisi')
        self.assertGreaterEqual(got['confirm']['seconds'], 60)      # the question alone takes a quarter of a minute to hear
        self.assertFalse(bridge.ask('tamam')['confirmed'])
        self.assertEqual(FakeFlow.pressed, [])
        self.assertIn('Sipariş verildi', bridge.ask('evet')['answer'])
        self.assertEqual(bridge.confirm_s, rehber_masa.base.desk_control.CONFIRM_S)

    def test_forget(self):
        self.say('tuvalet kağıdı sipariş et')
        self.agent.router.forget(key='k')
        self.assertIsNone(self.agent.router.handle('birincisi', key='k'))

    def test_router_names_it(self):
        self.assertTrue(self.agent.router.available()['shop'])
        self.assertFalse(assistant_tools.ToolRouter({}).available()['shop'])

    # --- set-up -----------------------------------------------------------------------------------------------------
    def setup_shop(self, *more, answers=None):
        given = iter(answers or [ADDRESS[k] for k in shop_order.ADDRESS_KEYS])
        out = io.StringIO()
        with mock.patch('builtins.input', lambda prompt='': next(given)):
            code = connect_accounts.main(['--dir', str(self.dir), 'shop', '--name', 'Örnek Market', '--url', SITE['url'], *more], out=out)
        return code, out.getvalue()

    def test_set_up_by_command(self):
        code, said = self.setup_shop('--max-total', '750')
        self.assertEqual(code, 0, said)
        self.assertNotIn(ADDRESS['phone'], said)
        self.assertEqual(os.stat(self.dir / shop_order.ADDRESS_FILE).st_mode & 0o777, 0o600)
        self.assertNotIn(ADDRESS['street'], (self.dir / 'connectors.json').read_text())
        if shop_order.browser_drive.find_firefox():
            tool = connectors.load_connectors(self.dir, 'shop')['shop']
            self.assertEqual((tool.max_total, tool.sites[0]['name']), (750, 'Örnek Market'))
            self.assertNotIn('shop', connectors.load_connectors(self.dir, 'mail,weather'))
        self.assertEqual([r['ready'] for r in connectors.status_report(self.dir) if r['service'] == 'shop'],
                         [shop_order.browser_drive.find_firefox() is not None])
        code, _said = self.setup_shop('--keep-address')      # a second shop, the same address
        self.assertEqual(code, 0)

    def test_a_wrong_address_is_not_saved(self):
        wrong = [ADDRESS[k] if k != 'phone' else '12' for k in shop_order.ADDRESS_KEYS]
        code, said = self.setup_shop(answers=wrong)
        self.assertNotEqual(code, 0)
        self.assertIn('cep telefonu', said)
        self.assertFalse((self.dir / shop_order.ADDRESS_FILE).exists())

    def test_revoke_removes_the_address_too(self):
        self.setup_shop()
        connect_accounts.main(['--dir', str(self.dir), 'revoke', 'shop'], out=io.StringIO())
        self.assertFalse((self.dir / shop_order.ADDRESS_FILE).exists())
        self.assertNotIn('shop', json.loads((self.dir / 'connectors.json').read_text()))

    def test_an_address_others_can_read_is_refused(self):
        self.setup_shop()
        os.chmod(self.dir / shop_order.ADDRESS_FILE, 0o644)
        self.assertEqual(connectors.load_connectors(self.dir, 'shop'), {})


if __name__ == '__main__':
    unittest.main()
