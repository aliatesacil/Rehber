#!/usr/bin/env python3
"""v13 kasasının resmi (hardware/v13-modullu/kasa/kasa.png), stl/ içindeki parçalardan; OPENSCAD gerekmez.

  .tools/placement-python/bin/python scripts/hardware/v13_case_picture.py
Soldan sağa: kamera kapağı açık, kapalı, üst kabuğun içi, arka kapak. Çizimdir; hiçbiri basılmadı.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_case as case  # noqa: E402
import v13_station_picture as picture  # noqa: E402

CENTRE = (27.7, 18.0, 6.0)
COLOURS = {'ust-kabuk': (86, 102, 126), 'arka-kapak': (206, 92, 86), 'kapak-durdurucu': (222, 140, 40), 'tus-zari-oku': (240, 236, 224), 'tus-zari-dur': (240, 236, 224),
           'pencere-kamera': (150, 190, 215), 'kamera-kapagi': (247, 190, 58)}


def parts(open_=False):
    d = case.fit.load()
    out = {n: trimesh.load(case.STL / f'{n}.stl') for n in COLOURS}
    if open_:
        out['kamera-kapagi'].apply_translation((-case.case(d)['surgu_yol'], 0, 0))
    return out


def main():
    picture.SCALE = 19.0
    turn = trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0), CENTRE)
    under = trimesh.load(case.STL / 'ust-kabuk.stl')
    under.apply_transform(turn)
    scenes = [[(m, COLOURS[n], 0) for n, m in parts(o).items()] for o in (True, False)]
    scenes += [[(under, COLOURS['ust-kabuk'], 0)], [(parts()['arka-kapak'], COLOURS['arka-kapak'], 0)]]
    s = picture.SIZE
    out = Image.new('RGB', (2 * s, 2 * s), 'white')
    for i, scene in enumerate(scenes):
        out.paste(picture.view(scene, CENTRE, az=-60, el=45 if i < 2 else 60), (i % 2 * s, i // 2 * s))
    out.save(case.CASE / 'kasa.png', optimize=True)


if __name__ == '__main__':
    main()
