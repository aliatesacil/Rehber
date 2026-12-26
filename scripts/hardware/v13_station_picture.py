#!/usr/bin/env python3
"""Şarj istasyonunun resmi (hardware/v13-modullu/istasyon.png): boş, saat inerken, saat otururken. OPENSCAD gerekir; saat, kasa/stl içindeki çizimdir."""
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_module_fit as fit  # noqa: E402
import v13_station as station  # noqa: E402

COLOURS = {'base': (222, 225, 229), 'nest': (247, 190, 58), 'watch': (86, 102, 126), 'strap': (52, 150, 142)}
SIZE, SCALE = 760, 11.6


def view(items, centre, az=35, el=28):
    a, e = np.radians([az, el])
    f = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    r = np.array([-np.sin(a), np.cos(a), 0])
    u = np.cross(f, r)
    light = f * 0.75 + u * 0.55 - r * 0.35
    light /= np.linalg.norm(light)
    n = SIZE * 2
    img, depth = np.full((n, n, 3), 255.0), np.full((n, n), -1e9)
    for mesh, colour, dz in items:
        v = mesh.vertices + (0, 0, dz) - np.array(centre)
        points = np.c_[v @ r * SCALE + n / 2, n / 2 - v @ u * SCALE, v @ f]
        for t, normal in zip(points[mesh.faces], mesh.face_normals):
            x0, y0 = np.maximum(np.floor(t[:, :2].min(0)).astype(int), 0)
            x1, y1 = np.minimum(np.ceil(t[:, :2].max(0)).astype(int), n - 1)
            d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
            if normal @ f <= 0 or x0 > x1 or y0 > y1 or abs(d) < 1e-9:
                continue
            x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            p = ((t[1, 1] - t[2, 1]) * (x - t[2, 0]) + (t[2, 0] - t[1, 0]) * (y - t[2, 1])) / d
            q = ((t[2, 1] - t[0, 1]) * (x - t[2, 0]) + (t[0, 0] - t[2, 0]) * (y - t[2, 1])) / d
            z = p * t[0, 2] + q * t[1, 2] + (1 - p - q) * t[2, 2]
            box = np.s_[y0:y1 + 1, x0:x1 + 1]
            seen = (p >= -1e-6) & (q >= -1e-6) & (p + q <= 1 + 1e-6) & (z > depth[box])
            depth[box][seen] = z[seen]
            img[box][seen] = np.array(colour) * (0.45 + 0.55 * max(0.0, normal @ light))
    edge = np.abs(np.diff(depth, axis=0, prepend=depth[:1])) + np.abs(np.diff(depth, axis=1, prepend=depth[:, :1]))
    img[(edge > 1.2) & (depth > -1e8)] *= 0.55
    return Image.fromarray(np.clip(img, 0, 255).astype('uint8')).resize((SIZE, SIZE), Image.LANCZOS)


def main():
    ist, d = station.load(), fit.load()
    with tempfile.TemporaryDirectory() as tmp:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda p: station.export(ist, d, p, Path(tmp) / f'{p}.stl'), COLOURS))
        mesh = {p: trimesh.load(Path(tmp) / f'{p}.stl') for p in COLOURS}
    # Saatin kendisi: kasa eksenleri istasyonunkine çevrilir (kasa/istasyon.scad'daki dizey)
    import v13_case_picture as watch_picture
    w, back, x = d['duvar_mm'], d['taban_mm'], d['ic_mm'][0]
    turn = np.array([[0, 0, 1, back], [0, 1, 0, w], [-1, 0, 0, x + w], [0, 0, 0, 1]], float)
    body = watch_picture.parts()
    for m in body.values():
        m.apply_transform(turn)
    stand = [(mesh[p], COLOURS[p], 0) for p in ('base', 'nest')]

    def watch(z):
        return [(m, watch_picture.COLOURS[n], z) for n, m in body.items()] + [(mesh['strap'], COLOURS['strap'], z)]
    scenes = [stand, stand + watch(32), stand + watch(0.02)]
    out = Image.new('RGB', (SIZE * 3, 800), 'white')
    for i, scene in enumerate(scenes):
        out.paste(view(scene, (-4, 20, 25)), (i * SIZE, 20))
    out.save(station.HERE / 'istasyon.png', optimize=True)


if __name__ == '__main__':
    main()
