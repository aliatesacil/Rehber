"""Ollama istem ön-eki ölçümü: sabit kurallar fotoğraftan SONRA (kullanıcı sözünde) ya da ÖNCE (system) gelince istemin
okunma süresi (prompt_eval_duration) ne oluyor? Her katmanın kendi istemi, birbirinden farklı kareler.

llama-server ortak ön-eki ancak son denetim noktasından kullanabiliyor ve bu model ~512 jetonun altında nokta bırakmıyor:
uzun kurallar (700+ jeton) öne alınınca kazanç var, kısa istemlerde yok. İstem sırası cevabı da değiştirebilir; bu betik
yalnız süreyi ölçer, cevapları katmanın kendi ölçüm betiği puanlar (ör. eval_sign_look.py --text-from).

Örnek: .tools/placement-python/bin/python scripts/tests/probe_model_prefix.py
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in ('services/ocr', 'scripts/hardware', 'scripts/tests'):
    sys.path.insert(0, str(ROOT / _p))
import desk_control  # noqa: E402
import desk_task  # noqa: E402
import eval_live_look  # noqa: E402
import glass  # noqa: E402
import live_look  # noqa: E402
import local_vlm  # noqa: E402
import panel_guide  # noqa: E402
import scene  # noqa: E402
import scene_look  # noqa: E402

FRAMES = 6


def prompts():
    """{ad: (kurallar, şema)}: soru ve odak gibi değişen parçalar bugünkü yerlerinde."""
    task = desk_task.Task('Dişçiden randevu al', 0.0)
    context = {'window': 'Randevu', 'app': 'firefox',
               'elements': [{'i': i, 'role': 'push button', 'name': f'Düğme {i}'} for i in range(12)]}
    return {
        'canlı bakış': live_look.LookMode().request()[:2],
        'panel rehberi': panel_guide.PanelMode('3').request()[:2],
        'köprü: ikinci bakış': scene_look.look_request(),
        'köprü: soru': scene_look.ask_request('Bu ne renk?', ''),
        'bilgisayar ekranı': desk_control.screen_request('Ekranda ne var?'),
        'bilgisayar görevi': desk_task.plan_request(task, context),
        'sahne': (scene.SYSTEM_PROMPT, scene.SCENE_SCHEMA),
        'kırık parça': (glass.GLASS_SYSTEM_PROMPT, glass.GLASS_SCHEMA),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out')
    args = ap.parse_args(argv)
    frames = [jpeg for _, seq in eval_live_look.build(1) for jpeg, _ in seq][:FRAMES]   # drawn; seed 1 is spent
    rows = []
    for name, (rules, schema) in prompts().items():
        for order, (system, user) in {'sonra': ('', rules), 'önce': (rules, 'Şimdi bu kareye bak.')}.items():
            times, tokens = [], None
            for jpeg in frames:
                body = local_vlm.build_chat(local_vlm.env_model(), system, user, schema, images=[jpeg], num_predict=8)
                data = local_vlm.http_post(local_vlm.env_url() + '/api/chat', body, 60)
                timing = local_vlm.timing_of(data) or {}
                times.append(timing.get('prompt_ms', 0))
                tokens = timing.get('input')
                time.sleep(0.02)
            rows.append({'prompt': name, 'rules': order, 'tokens': tokens, 'prompt_ms': times,
                         'median_ms': statistics.median(times[1:])})   # the first call fills the cache
            print(f'{name:20} kurallar {order:6} {tokens} jeton, istem medyan {rows[-1]["median_ms"]:.0f} ms {times}',
                  flush=True)
    if args.out:
        Path(args.out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
