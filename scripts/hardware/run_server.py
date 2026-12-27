#!/usr/bin/env python3
"""REHBER sunucusunu bu bilgisayarda Docker'sız açar; saat ona evden ya da internetten telefonsuz ulaşır.

Yalnız bu bilgisayarın içini dinler (127.0.0.1). İnternete ayrı bir adımla, kullanıcının kendisi açar
(services/ocr/README.md, "Saat evin dışında"). Belirteç ilk açılışta üretilir: ~/.config/rehber/token (0600).

  .tools/agent-e2e/bin/python scripts/hardware/run_server.py
  ... run_server.py --sergi     # sergi kipi: hafıza yalnız RAM'de, hesaplar ve acil bildirim kapalı (docs/guides/SERGI_GUNU.md)

Okuma, konuşma tanıma, ses ve Gemma bu bilgisayarda çalışır; bilgisayar kapanır ya da uyursa saat sunucusuz kalır.
"""
import argparse
import json
import os
import secrets
import shutil
import socketserver
import sys
import threading
import urllib.request
from pathlib import Path
from wsgiref.simple_server import ServerHandler, WSGIRequestHandler, WSGIServer, make_server

ROOT = Path(__file__).resolve().parents[2]
HOST, PORT = '127.0.0.1', 18760      # başka programların kullanmadığı numara: Funnel sunucu kapalıyken de buraya bakar
LOAD_S, KEEP_S = 180, 600      # Gemma'nın yüklenmesi en çok bu kadar beklenir; sergi kipinde 10 dakikada bir tazelenir
MAX_CONNECTIONS = 16      # sunucunun aynı anda yürüttüğü en çok 8 işin iki katı; gerisi sırada bekler


class Handler(WSGIRequestHandler):
    timeout = 60

    def get_environ(self):      # WSGI "X_Forwarded_For" ile "X-Forwarded-For"u aynı ada yazar: gunicorn gibi altçizgili başlık atılır
        for name in {name for name in self.headers if '_' in name}:
            del self.headers[name]
        return super().get_environ()

    def log_message(self, *args):      # adres satırları kişisel olabilir: günlük tutulmaz
        pass


class Server(socketserver.ThreadingMixIn, WSGIServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, *args, **kw):
        self._room = threading.BoundedSemaphore(MAX_CONNECTIONS)
        super().__init__(*args, **kw)

    def process_request(self, request, client_address):
        self._room.acquire()
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._room.release()

    def handle_error(self, request, client_address):
        if not isinstance(sys.exception(), OSError):      # yarıda kesilen bağlantı hata sayılmaz
            print('İstek hatası:', type(sys.exception()).__name__, file=sys.stderr, flush=True)


def make(app, port=PORT):
    ServerHandler.server_software = 'rehber'
    return make_server(HOST, port, app, server_class=Server, handler_class=Handler)


def token(path, env):
    if env.get('REHBER_TOKEN'):
        return env['REHBER_TOKEN']
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='ascii') as f:
            f.write(secrets.token_hex(32))
    if path.stat().st_mode & 0o077:
        raise SystemExit(f'{path} başkalarınca okunabiliyor. Düzelt: chmod 600 {path}')
    return path.read_text(encoding='ascii').strip()


def environment(env, secret, root=ROOT):
    """compose.yaml'ın karşılığı: kullanıcının verdiği değerler kalır, bulunan yerel araçlar eklenir."""
    tools, out = root / '.tools', dict(env)
    out['REHBER_TOKEN'] = secret
    if (tools / 'agent-e2e/tools-bin').is_dir():
        out['PATH'] = f"{tools / 'agent-e2e/tools-bin'}{os.pathsep}{env.get('PATH', os.defpath)}"
    for name, path in (('REHBER_PIPER_MODEL', tools / 'piper-voices/tr_TR-dfki-medium.onnx'),
                       ('REHBER_LINE_MODEL', tools / 'ocr-models/ch_PP-OCRv4_rec_infer.onnx'),
                       ('HF_HOME', tools / 'whisper-models')):
        if path.exists():
            out.setdefault(name, str(path))
    for name, value in (('REHBER_SCENE_ENABLED', '1'), ('REHBER_AGENT_LLM', '1'), ('REHBER_STT_ENGINE', 'whisper'),
                        ('REHBER_WHISPER_MODEL', 'small'), ('REHBER_OLLAMA_URL', 'http://127.0.0.1:11434'),
                        ('REHBER_TTS_ENGINE', 'piper' if 'REHBER_PIPER_MODEL' in out else 'espeak'), ('REHBER_WARMUP', '1'),
                        ('REHBER_NAV', '1')):      # YOL_TARIFI.md: konum ve aranan yer ücretsiz harita servislerine gider
        out.setdefault(name, value)
    out['REHBER_DESK'] = '0'      # internete açılan sunucu bilgisayarı kullanamaz
    return out


def fair(env):
    """Sergi kipi: ortamdaki bütün REHBER ayarları (acil kişi, hesaplar, web, adres, ölçüm dosyası, cihaz listesi) atılır;
    yalnız belirteç kalır. Yol tarifi de kapalıdır: ziyaretçinin konumu harita servislerine gitmesin. Hafıza, talimat ve hatırlatıcılar RAM'dedir; kapanınca silinir."""
    return {k: v for k, v in env.items() if not k.startswith('REHBER_') or k == 'REHBER_TOKEN'} | {
        'REHBER_STATE_DB': '', 'REHBER_FIRMWARE_DIR': '', 'REHBER_MANAGE': '0', 'REHBER_NAV': '0', 'HF_HUB_OFFLINE': '1'}


def sos_notice(configured, sergi):
    """İmdat çağrısı kimseye ulaşmayacaksa bunu açılışta söyle; yoksa ilk gerçek çağrıda öğrenilir."""
    if sergi:
        return 'sergi kipi: SOS kimseye gitmez.'
    if configured:
        return ''
    return ('UYARI: SOS bildirimi kurulu değil: imdat çağrısı kimseye gitmez. Kurmak için REHBER_SOS_NOTIFIERS=telegram, '
            'REHBER_SOS_TELEGRAM_BOT_TOKEN ve REHBER_SOS_TELEGRAM_CHAT_IDS değerlerini ver (ya da webhook), sunucuyu yeniden '
            'aç ve bir deneme çağrısı yap. Ayrıntı: services/ocr/README.md, "POST /v1/sos".')


def load_model(url, model, num_ctx, stop, every=None, say=print):
    """Gemma'yı ilk sorudan önce belleğe al (soğukken ilk tarif 12 saniye sürdü, 27 Aralık); every: bellekte tut."""
    body = json.dumps({'model': model, 'keep_alive': '30m', 'options': {'num_ctx': num_ctx}}).encode()
    while True:
        try:
            request = urllib.request.Request(f'{url}/api/generate', body, {'Content-Type': 'application/json'})
            with urllib.request.urlopen(request, timeout=LOAD_S) as r:
                r.read()
            said = f'{model} hazır.'
        except OSError as e:
            said = (f'{model} yüklenemedi ({e}). Yazı okuma çalışır; tarif ve serbest soru çalışmaz. '
                    'Ollama kapalıysa: sudo systemctl start ollama')
        if say:
            say(said, flush=True)
        say = None
        if every is None or stop.wait(every):
            return


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', type=int, default=PORT)
    ap.add_argument('--sergi', action='store_true',
                    help='kayıtlı hafıza, hesaplar ve acil kişi açılmaz; bir şey diske yazılmaz')
    a = ap.parse_args(argv)
    home = Path.home()
    if a.sergi:
        clean = fair(os.environ)
        os.environ.clear()
        os.environ.update(clean)
    secret_path = home / '.config/rehber/token'
    where = 'ortamdan' if os.environ.get('REHBER_TOKEN') else secret_path
    os.environ.update(environment(os.environ, token(secret_path, os.environ)))
    state = home / '.local/share/rehber'
    if not a.sergi:
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.environ.setdefault('REHBER_STATE_DB', str(state / 'rehber.db'))
    os.environ.setdefault('REHBER_FIRMWARE_DIR', str(state / 'yazilim'))   # §4.19; boşken güncelleme yok
    if not shutil.which('tesseract', path=os.environ['PATH']):
        raise SystemExit('Tesseract bulunamadı (docs/TOOLS.md).')
    # Karekod çözücü ayrı bir yerel ortamda duruyor; aynı Python sürümü, yalnız eksikse kullanılır.
    v = f'python{sys.version_info.major}.{sys.version_info.minor}'
    sys.path.append(str(ROOT / '.tools/placement-python/lib' / v / 'site-packages'))
    sys.path.insert(0, str(ROOT / 'services/ocr'))
    import local_vlm      # noqa: PLC0415
    import service      # noqa: PLC0415
    import sos      # noqa: PLC0415
    try:
        srv = make(service.create_app(), a.port)
    except OSError as e:
        raise SystemExit(f'{a.port} kapısı açılamadı ({e.strerror}): sunucu başka bir pencerede zaten açık olabilir. '
                         'O pencereyi Ctrl+C ile kapat, sonra bu komutu yeniden ver.') from e
    if local_vlm.env_flag('REHBER_WARMUP', True) and local_vlm.env_flag('REHBER_AGENT_LLM', True):
        threading.Thread(target=load_model, daemon=True, args=(
            local_vlm.env_url(), local_vlm.env_model(), local_vlm.env_num_ctx(), threading.Event(),
            KEEP_S if a.sergi else None)).start()
    print(f'Sunucu açık: http://{HOST}:{a.port} (yalnız bu bilgisayar). Belirteç: '
          f'{where}. Kapatmak: Ctrl+C.' + (' Sergi kipi: hafıza RAM\'de, hesaplar kapalı.' if a.sergi else ''),
          flush=True)
    notice = sos_notice(sos.SosService().configured(), a.sergi)
    if notice:
        print(notice, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
