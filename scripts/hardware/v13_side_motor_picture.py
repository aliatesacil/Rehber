#!/usr/bin/env python3
"""Yan motor kapsülünün resmi (hardware/v13-modullu/yon-motoru.png), stl/ içindeki parçalardan; OPENSCAD gerekmez.

  .tools/placement-python/bin/python scripts/hardware/v13_side_motor_picture.py
Solda saat, kayış ve sağ yandaki (sol bilekte başparmak yanındaki) kapsül; sağda kapsül açık, deri yüzünden. Çizimdir; hiçbiri basılmadı.
"""
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_case_picture as watch  # noqa: E402
import v13_side_motor as side  # noqa: E402
import v13_station_picture as picture  # noqa: E402

COLOURS = {'kapsul': (206, 92, 86), 'kapak': (240, 236, 224), 'motor': (150, 158, 170), 'kayis': (52, 150, 142), 'kablo': (30, 30, 34), 'epoksi': (247, 190, 58)}
A, B = 29.0, 21.6                                       # çevresi 160 mm olan bilek kesiti (elips)


def wrist(around, y_mid, z_top):
    """Bileğin üstünden başparmak yanına (küçük y) doğru yürünen boy → (nokta, dışarı yön, saate doğru yön)."""
    t, s = 0.0, 0.0
    while s < around:
        s += math.hypot(A * math.cos(t), B * math.sin(t)) * 1e-3
        t += 1e-3
    out = np.array([0, -math.sin(t) / A, math.cos(t) / B])
    out /= np.linalg.norm(out)
    return np.array([0, y_mid - A * math.sin(t), z_top - B + B * math.cos(t)]), out, np.cross(out, [1, 0, 0])


def box(size, at, out, back):
    m = trimesh.creation.box(size)
    frame = np.eye(4)
    frame[:3, 0], frame[:3, 1], frame[:3, 2], frame[:3, 3] = [1, 0, 0], back, out, at
    m.apply_transform(frame)
    return m


def worn(y, d):
    k, x, mid, top = y['kapsul'], d['kasa']['olcu']['kulak_x'], d['ic_mm'][1] / 2, -d['taban_mm']
    at, place = side.places(y, d)[160]['ortadan'], lambda s: wrist(s, mid, top)
    items = [(m, watch.COLOURS[n], 0) for n, m in watch.parts().items()]
    frame = np.eye(4)
    point, out, back = place(at)
    frame[:3, 0], frame[:3, 1], frame[:3, 2] = [1, 0, 0], back, out
    frame[:3, 3] = point + np.array([x - k['en'] / 2, 0, 0])
    pod = trimesh.load(side.STL['body'])
    pod.apply_transform(frame)
    items.append((pod, COLOURS['kapsul'], 0))
    lift = lambda s: side.pod(y)['ust'] * min(1.0, max(0.0, (k['boy'] / 2 + 7 - abs(s - at)) / 7))       # noqa: E731  kayış kapsülün üstünden geçer
    edge = x + k['en'] / 2 + 0.6                         # kablo kayışın kenarından dolanır
    arc = [(p + o * (lift(s) + 1.1), o) for s in np.arange(30.0, 66, 0.6) for p, o, _ in [place(s)]]
    pin = np.array([0, -d['duvar_mm'] - d['kasa']['olcu']['mil_disari'], d['kasa']['olcu']['mil_z']])
    line = [(pin + (arc[0][0] - pin) * t, arc[0][1]) for t in np.linspace(0, 1, 24)] + arc
    for (p, _), (q, o) in zip(line, line[1:]):
        if np.linalg.norm(p - q) < 1e-6:
            continue
        b = (p - q) / np.linalg.norm(p - q)
        items.append((box((k['kayis'][0], 1.1 * np.linalg.norm(p - q) + 0.1, k['kayis'][1]), (p + q) / 2 + [x, 0, 0], np.cross([1, 0, 0], b), b), COLOURS['kayis'], 0))
    hole, start = y['gecis'], np.array([sum(y['gecis']['x']) / 2, -d['duvar_mm'], y['gecis']['z']])
    enter = frame[:3, :3] @ [k['kablo_girisi'][2], k['boy'] / 2 - 0.2, k['kablo_girisi'][1]] + frame[:3, 3]
    wire = [start, start + [0, -3.5, -0.8], pin + [start[0] + 5, -5.5, 1.5], [edge, *(place(at - 13)[0] + place(at - 13)[1] * 5.0)[1:]], [edge, *(place(at - 10)[0] + place(at - 10)[1] * 3.2)[1:]], enter]
    for a, b in zip(wire, wire[1:]):
        items.append((trimesh.creation.cylinder(0.9, segment=[a, b], sections=12), COLOURS['kablo'], 0))
        items.append((trimesh.creation.icosphere(subdivisions=1, radius=0.95).apply_translation(b), COLOURS['kablo'], 0))
    items.append((trimesh.creation.box((hole['dis_silikon'][0], hole['dis_silikon'][2], hole['dis_silikon'][1])).apply_translation(start - [0, hole['dis_silikon'][2] / 2, 0]), COLOURS['kapak'], 0))
    return items


def opened(y):
    k = y['kapsul']
    x0, x1, half, deep = k['epoksi_odasi']
    turn = trimesh.transformations.rotation_matrix(math.pi, (1, 0, 0))      # deri yüzü yukarı
    motor = trimesh.creation.cylinder(k['motor'][0] / 2, k['motor'][1], sections=48)
    motor.apply_translation((k['motor_x'], 0, -k['kapak'][2] - k['motor'][1] / 2 + 7.0))
    fill = trimesh.creation.box((x1 - x0, 2 * half, deep))
    fill.apply_translation(((x0 + x1) / 2, 0, -k['kapak'][2] - deep / 2))
    body, lid = trimesh.load(side.STL['body']), trimesh.load(side.STL['lid'])
    body.apply_transform(turn)
    lid.apply_transform(turn)
    lid.apply_translation((0, 0, 14.0))
    return [(body, COLOURS['kapsul'], 0), (motor, COLOURS['motor'], 0), (fill, COLOURS['epoksi'], 0), (lid, COLOURS['kapak'], 0)]


def main():
    y, d, s = side.load(), side.fit.load(), picture.SIZE
    out = Image.new('RGB', (2 * s, s), 'white')
    picture.SCALE = 15.0
    out.paste(picture.view(worn(y, d), (27.7, 2.0, -6.0), az=-62, el=22), (0, 0))
    picture.SCALE = 38.0
    out.paste(picture.view(opened(y), (13.0, 0.0, 3.0), az=-55, el=38), (s, 0))
    out.save(side.HERE / 'yon-motoru.png', optimize=True)


if __name__ == '__main__':
    main()
