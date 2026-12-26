#!/usr/bin/env python3
"""Dönen bakışın ölçekli resmi (hardware/v13-modullu/bakis.png): yürürken ve okurken kesit, üstten yerleşim."""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_look as look  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf'
INK, SHELL, CAMERA, GLASS, MIRROR, RAY = (36, 44, 56), (205, 211, 219), (86, 102, 126), (120, 200, 226), (226, 122, 30), (246, 199, 92)
S, W, H = 34, 1960, 1320


def section(d, b, plan, left, base, reading):
    """The cut through the lens: the front wall is on the right, the lid on top."""
    o, r_tv, a = look.mirror(b, plan), look.lens(b), b['ayna']
    (r, tv, _), cz, room = r_tv, a['eksen_z_mm'], plan['ic_mm']
    floor, lid, back = -plan['taban_mm'], room[2] + plan['kapak_mm'], -b['mercek']['bas_boyu_mm'] - 3

    def at(s, z):
        return left + (s - back) * S, base - (z - floor) * S

    def box(s0, z0, s1, z1, fill, line=None):
        d.rectangle([*at(s0, z1), *at(s1, z0)], fill=fill, outline=line, width=2)
    low, high = o['asagi']
    if reading:
        top = lid + 5.2
        reach = [(top - (cz + side * (r + tv * s))) for side, s in ((-1, low[0]), (1, high[0]))]
        d.polygon([at(0, cz - r), at(*low), at(*high), at(0, cz + r)], fill=RAY)
        d.polygon([at(*low), at(low[0] - tv * reach[0], top), at(high[0] + tv * reach[1], top), at(*high)], fill=RAY)
    else:
        end = o['duvar_dis'] + 6.5
        d.polygon([at(0, cz - r), at(end, cz - r - tv * end), at(end, cz + r + tv * end), at(0, cz + r)], fill=RAY)
    wall, outer = o['duvar_ic'], o['duvar_dis']
    box(back, floor, outer, 0, SHELL)
    box(back, room[2], o['ust'][0], lid, SHELL)
    box(o['ust'][1], room[2], outer, lid, SHELL)
    box(wall, floor, outer, o['on'][0], SHELL)
    box(wall, o['on'][1], outer, lid, SHELL)
    band = b['pencere']['bant_mm']
    box(o['ust'][0] - band, lid - 1, o['ust'][1] + band, lid, GLASS, INK)
    box(outer - 1, o['on'][0] - band, outer, o['on'][1] + band, GLASS, INK)
    half = b['mercek']['bas_mm'] / 2
    box(-b['mercek']['bas_boyu_mm'], cz - half, 0, cz + half, CAMERA, INK)
    ends, thick = (o['asagi'] if reading else o['yatik']), a['kalinlik_mm'] * S
    p, q = at(*ends[0]), at(*ends[1])
    n = math.dist(p, q)
    behind = -(q[1] - p[1]) / n * thick, (q[0] - p[0]) / n * thick
    d.polygon([p, q, (q[0] + behind[0], q[1] + behind[1]), (p[0] + behind[0], p[1] + behind[1])], fill=MIRROR)
    x, y = at(*o['pim'])
    d.line([q, (x, y)], fill=MIRROR, width=6)
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=INK)
    return at, o


def plan_view(d, plan, left, top, scale, font):
    """From above: where the parts of the new end are."""
    w = plan['duvar_mm']

    def box(name, fill, text):
        p = plan['parcalar'][name]
        x, y = left + (p['kose'][0] + w) * scale, top + (plan['ic_mm'][1] + w - p['kose'][1] - p['boyut'][1]) * scale
        d.rectangle([x, y, x + p['boyut'][0] * scale, y + p['boyut'][1] * scale], fill=fill, outline=INK, width=2)
        d.multiline_text((x + p['boyut'][0] * scale / 2, y + p['boyut'][1] * scale / 2), text, fill='white' if sum(fill) < 420 else INK,
                         font=font, anchor='mm', align='center')
    x1, y1, _ = look.outer(plan)
    d.rounded_rectangle([left, top, left + x1 * scale, top + y1 * scale], 14, fill=(238, 241, 245), outline=INK, width=4)
    light = (222, 227, 234)
    for name, fill, text in (('pil', light, 'pil'), ('xiao', light, 'işlemci'), ('ivme', light, ''), ('tus_oku', (247, 190, 58), 'OKU'),
                             ('tus_dur', (247, 190, 58), 'DUR'), ('kamera_yatik', CAMERA, 'kamera'), ('ayna', MIRROR, 'ayna'),
                             ('bobin', (190, 96, 60), ''), ('led', (250, 236, 170), ''), ('sarj', (120, 140, 160), '')):
        box(name, fill, text)


def main():
    b = look.load()
    plan = look.layout(b)
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    big, mid, small = (ImageFont.truetype(FONT.format(k), n) for k, n in (('-Bold', 34), ('', 25), ('', 21)))
    for k, (title, line) in enumerate((('Yürürken: yola bakar', 'Ayna kapağın altında yatar'), ('Okurken: elin sırtına bakar', 'Ayna 45° iner, saat dışarıdan değişmez'))):
        left = 60 + k * 980
        d.text((left, 34), title, fill=INK, font=big)
        d.text((left, 80), line, fill=INK, font=mid)
        at, o = section(d, b, plan, left, 760, bool(k))
        x, y = at(-b['mercek']['bas_boyu_mm'] / 2, b['ayna']['eksen_z_mm'])
        d.text((x, y), 'kamera', fill='white', font=mid, anchor='mm')
        d.text((left, 780), 'bilek tarafı', fill=INK, font=small)
        if k:
            d.text(at(3.6, 14.4), 'menü', fill=INK, font=mid, anchor='mm')
        else:
            d.text(at(15.4, 5.1), 'yol', fill=INK, font=mid, anchor='mm')
            d.text(at(3.7, 12.4), 'üst pencere', fill=INK, font=small, anchor='mm')
            d.text((at(o['duvar_dis'], 0)[0] - 20, 780), 'ön pencere', fill=INK, font=small, anchor='mm')
    plan_view(d, plan, 60, 870, 10, small)
    size = ' × '.join(f'{v:.1f}'.replace('.', ',') for v in look.outer(plan))
    for i, text in enumerate((f'Üstten: {size} mm, dışarı çıkan parça yok.', 'Üst kenar: ön pencere (yürürken öne bakan kenar).',
                              'Mavi: suya kapalı iki sabit pencere. Turuncu: ayna, yanında bobini.', 'Dışarıda hareketli parça yoktur.',
                              'Hesap ve ölçekli çizimdir; parça yapılmadı.')):
        d.text((800, 900 + 48 * i), text, fill=INK, font=mid)
    img.save(look.DATA.with_name('bakis.png'), optimize=True)


if __name__ == '__main__':
    main()
