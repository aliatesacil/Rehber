"""Yürüyüş yolunun biçimi ve bilekliğe giden yol paketi (docs/architecture/YOL_TARIFI.md §3.3).

Harita servisinin çizdiği yolu alır; dönüşleri yolun kendi açısından bulur, yakın dönüşleri birleştirir, yolu sadeleştirir
ve `RBN1` paketine yazar. Ağ, konuşma ve kullanıcı verisi bilmez. Paketi bileklikte okuyan kod: firmware/poc/WalkGuide.h."""
import math
import struct
import zlib

SHAPE, LEFT, RIGHT, ARRIVE, BACK = 0, 1, 2, 4, 5
TURNS = (LEFT, RIGHT, BACK)
MAGIC = b'RBN1'
MAX_POINTS = 256
MAX_TOTAL_M = 10000
MAX_GAP_M = 2000.0
M_PER_DEG = 111194.926644559     # WalkGuide.h kMetresPerE7

MIN_GAP_M = 1.05                 # the contract says 1 m; rounding to 1e-7 degrees takes a little
SIMPLIFY_M = 3.0
CHORD_M = 10.0                   # a direction is measured over this much of the path, so one wobbly point is no turn
MIN_CHORD_M = 5.0                # a turn this near to the start or the end has no direction before (after) it
MERGE_M = 12.0                   # the position on the wrist cannot tell two nearer turns apart
TURN_DEG = 30.0                  # a turn the service announces
BEND_DEG = 45.0                  # a bend it does not announce ...
BEND_WINDOW_M = 12.0             # ... within this much of the path
BEND_NEAR_M = 15.0               # an announced turn this near is the same corner
BACK_DEG = 150.0
SCAN_M = 1.0


class PathError(ValueError):
    """The points are no path that a wristband could follow."""


def distance_m(a, b):
    """Metres between two (lat, lon), exact enough over the few kilometres of a walk."""
    east = _wrap(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(b[0] - a[0], east) * M_PER_DEG


def _wrap(deg):
    return (deg + 180.0) % 360.0 - 180.0


def decode_polyline(text, precision=6):
    """Google polyline -> [(lat, lon)]; raises PathError for anything that is not one."""
    scale, points, value, shift, pair = 10.0 ** precision, [], 0, 0, []
    lat = lon = 0
    for ch in str(text):
        bits = ord(ch) - 63
        if not 0 <= bits <= 63 or shift > 35:
            raise PathError('polyline')
        value |= (bits & 31) << shift
        if bits & 32:
            shift += 5
            continue
        pair.append(~(value >> 1) if value & 1 else value >> 1)
        value = shift = 0
        if len(pair) == 2:
            lat, lon, pair = lat + pair[0], lon + pair[1], []
            points.append((lat / scale, lon / scale))
            if not (abs(points[-1][0]) <= 85 and abs(points[-1][1]) <= 180):
                raise PathError('polyline')
    if pair or shift:
        raise PathError('polyline')
    return points


class _Line:
    """The path in metres east / north of its first point, with the distance walked up to every point."""

    def __init__(self, points):
        cos = math.cos(math.radians(points[0][0]))
        self.xy = [(_wrap(lon - points[0][1]) * M_PER_DEG * cos, (lat - points[0][0]) * M_PER_DEG) for lat, lon in points]
        self.at = [0.0]
        for a, b in zip(self.xy, self.xy[1:]):
            self.at.append(self.at[-1] + math.dist(a, b))
        self.length = self.at[-1]
        self._seg = 0

    def place(self, s):
        """The point `s` metres along the path."""
        s = min(max(s, 0.0), self.length)
        k = self._seg if self.at[self._seg] <= s else 0
        while k + 2 < len(self.at) and self.at[k + 1] < s:
            k += 1
        self._seg = k
        (ax, ay), (bx, by), step = self.xy[k], self.xy[k + 1], self.at[k + 1] - self.at[k]
        t = (s - self.at[k]) / step if step else 0.0
        return ax + (bx - ax) * t, ay + (by - ay) * t

    def bearing(self, s0, s1):
        (ax, ay), (bx, by) = self.place(s0), self.place(s1)
        return math.degrees(math.atan2(bx - ax, by - ay))

    def bend(self, i):
        """How much the path itself turns at point i: right is positive."""
        (ax, ay), (bx, by), (cx, cy) = self.xy[i - 1], self.xy[i], self.xy[i + 1]
        return _wrap(math.degrees(math.atan2(cx - bx, cy - by) - math.atan2(bx - ax, by - ay)))

    def turning(self, first, last, before=0.0, after=None):
        """The change of direction from in front of `first` to behind `last` (metres along the path): right is positive,
        two lefts are -180 and not +180. `before` / `after`: the neighbour turns, which are not measured with it."""
        a, b = max(before, first - CHORD_M), min(self.length if after is None else after, last + CHORD_M)
        turn = _wrap(self.bearing(last, b) - self.bearing(a, first))
        wound = sum(self.bend(i) for i in range(1, len(self.xy) - 1) if a < self.at[i] < b)
        return turn + 360.0 * round((wound - turn) / 360.0)


def _clean(points):
    """(points at least MIN_GAP_M apart, old index -> new index); both ends stay."""
    kept, where = [points[0]], [0]
    for p in points[1:]:
        if distance_m(kept[-1], p) >= MIN_GAP_M:
            kept.append(p)
        where.append(len(kept) - 1)
    if len(kept) > 1 and kept[-1] != points[-1]:
        kept[-1] = points[-1]
        if len(kept) > 2 and distance_m(kept[-2], kept[-1]) < MIN_GAP_M:
            del kept[-2]
            where = [min(i, len(kept) - 1) for i in where]
    if len(kept) < 2 or distance_m(kept[-2], kept[-1]) < MIN_GAP_M:
        raise PathError('short')
    return kept, where


def _bends(line):
    """The points where the path turns by more than BEND_DEG within BEND_WINDOW_M, whatever the service says: indices. The
    direction is measured with a chord in front of the window and one behind it, so that a wobbling line is no bend."""
    half, found, group = BEND_WINDOW_M / 2, [], []

    def own(s, turn):   # the corners inside the window that turn the same way: a bend seen only by the chords is not here yet
        return [i for i in range(1, len(line.xy) - 1) if abs(line.at[i] - s) <= half and (line.bend(i) > 0) == (turn > 0)
                and abs(line.bend(i)) >= 5.0]

    def close():
        if group:   # the first stretch that turns the most: the corner itself, or the start of a long curve
            top = max(abs(t) for _, t in group)
            most = [s for s, t in group if abs(t) >= top - 3.0]
            middle = (most[0] + max(s for s in most if s - most[0] <= 14.0)) / 2
            near = own(middle, group[0][1]) or own(most[0], group[0][1])
            if near:
                found.append(max(near, key=lambda i: (round(abs(line.bend(i)) / 10.0), -abs(line.at[i] - middle))))
            group.clear()

    s = MIN_CHORD_M
    while s <= line.length - MIN_CHORD_M:
        a, b = max(1.0, s - half), min(line.length - 1.0, s + half)
        turn = _wrap(line.bearing(b, min(line.length, b + CHORD_M)) - line.bearing(max(0.0, a - CHORD_M), a))
        bent = abs(turn) > BEND_DEG and bool(own(s, turn))
        if group and (not bent or (turn > 0) != (group[-1][1] > 0)):
            close()
        if bent:
            group.append((s, turn))
        s += SCAN_M
    close()
    return sorted(set(found))


class _Corner:
    def __init__(self, first, last, announced, side):
        self.first, self.last, self.announced, self.side = first, last, announced, side
        self.turn = 0.0

    @property
    def middle(self):
        return (self.first + self.last) / 2


def _corners(line, announced):
    """The turns to feel: [_Corner]. `announced`: [(metres along the path, side or 0)], the service's own turns."""
    corners = sorted([_Corner(s, s, True, side) for s, side in announced] + [_Corner(line.at[i], line.at[i], False, 0) for i in _bends(line)],
                     key=lambda c: c.first)
    while len(corners) > 1:   # the nearest pair first, until no two are too near
        gap, i = min((corners[i + 1].middle - corners[i].middle, i) for i in range(len(corners) - 1))
        if gap >= MERGE_M:
            break
        a, b = corners[i], corners.pop(i + 1)
        corners[i] = _Corner(min(a.first, b.first), max(a.last, b.last), a.announced or b.announced, a.side or b.side)
    for i, corner in enumerate(corners):
        corner.turn = line.turning(corner.first, corner.last, corners[i - 1].last if i else 0.0,
                                   corners[i + 1].first if i + 1 < len(corners) else line.length)
    kept = [c for c in corners if c.first >= MIN_CHORD_M and line.length - c.last >= MIN_CHORD_M and
            (abs(c.turn) >= TURN_DEG if c.announced else abs(c.turn) > BEND_DEG)]
    # one corner is one turn: the bend just before or behind an announced turn to the same side is that turn
    return [c for c in kept if c.announced or not any(
        o.announced and (o.turn > 0) == (c.turn > 0) and
        min(abs(o.first - c.last), abs(c.first - o.last)) <= BEND_NEAR_M for o in kept)]


def _kind(corner):
    if abs(corner.turn) >= BACK_DEG and corner.last - corner.first < 3.0:
        return BACK
    return RIGHT if corner.turn > 0 else LEFT


def _pin(line, corner, taken):
    """The point of the path that carries the turn: the sharpest one to that side in the corner."""
    near = [i for i in range(1, len(line.xy) - 1) if i not in taken and corner.first - 8.0 <= line.at[i] <= corner.last + 8.0]
    if not near:
        near = [i for i in range(1, len(line.xy) - 1) if i not in taken]
    if not near:
        return None

    def off(i):
        return max(corner.first - line.at[i], line.at[i] - corner.last, 0.0)
    inside = [i for i in near if off(i) <= 1.5] or near
    own = [i for i in inside if (line.bend(i) > 0) == (corner.turn > 0) and abs(line.bend(i)) >= 15.0]
    own = own or [i for i in near if (line.bend(i) > 0) == (corner.turn > 0) and abs(line.bend(i)) >= 15.0]
    if own:
        return max(own, key=lambda i: (round(abs(line.bend(i)) / 10.0), -off(i), -i))
    return min(near, key=lambda i: abs(line.at[i] - corner.middle))


def _simplify(xy, pins, tolerance):
    """Douglas-Peucker; the points in `pins` always stay."""
    keep = set(pins) | {0, len(xy) - 1}
    order = sorted(keep)
    stack = list(zip(order, order[1:]))
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = xy[a], xy[b]
        dx, dy = bx - ax, by - ay
        size = dx * dx + dy * dy
        worst, at = tolerance, None
        for i in range(a + 1, b):
            px, py = xy[i][0] - ax, xy[i][1] - ay
            t = min(1.0, max(0.0, (px * dx + py * dy) / size)) if size else 0.0
            off = math.hypot(px - t * dx, py - t * dy)
            if off > worst:
                worst, at = off, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return sorted(keep)


def _spaced(order, points, kinds):
    """Without shape points that came to lie on top of their neighbour (a small loop that was simplified away)."""
    out = []
    for i in order:
        while out and distance_m(points[out[-1]], points[i]) < MIN_GAP_M and len(out) > 1 and out[-1] not in kinds:
            out.pop()
        if out and distance_m(points[out[-1]], points[i]) < MIN_GAP_M and i not in kinds and i != order[-1]:
            continue
        out.append(i)
    return out


def _split_long(points):
    """No two neighbours further apart than MAX_GAP_M."""
    out = [points[0]]
    for lat, lon, kind in points[1:]:
        a = out[-1]
        parts = math.ceil(distance_m(a, (lat, lon)) / (MAX_GAP_M * 0.95))
        for k in range(1, parts):
            out.append((a[0] + (lat - a[0]) * k / parts, a[1] + (lon - a[1]) * k / parts, SHAPE))
        out.append((lat, lon, kind))
    return out


def build(points, announced):
    """([(lat, lon, kind)], metres) for the wristband. `points`: the path the map service drew; `announced`: its turns,
    [(index in points, 'left' / 'right' / None)]. Raises PathError."""
    if len(points) < 2:
        raise PathError('short')
    clean, where = _clean(points)
    line = _Line(clean)
    sides = {'left': LEFT, 'right': RIGHT}
    told = sorted({where[i]: sides.get(side, 0) for i, side in announced if 0 <= i < len(where)}.items())
    kinds = {}
    for corner in _corners(line, [(line.at[i], side) for i, side in told if 0 < i < len(clean) - 1]):
        pin = _pin(line, corner, kinds)
        if pin is not None:
            kinds[pin] = _kind(corner)
    tolerance = SIMPLIFY_M
    while True:
        order = _spaced(_simplify(line.xy, kinds, tolerance), clean, kinds)
        route = _split_long([(*clean[i], ARRIVE if i == len(clean) - 1 else kinds.get(i, SHAPE)) for i in order])
        if len(route) <= MAX_POINTS:
            break
        if tolerance > 100.0:
            raise PathError('points')
        tolerance *= 1.5
    return route, max(1, round(line.length))


# --- The packet -----------------------------------------------------------------------------
def pack(route, metres):
    """RBN1; raises PathError for a route the wristband would refuse."""
    if not 2 <= len(route) <= MAX_POINTS or not 1 <= metres <= MAX_TOTAL_M:
        raise PathError('size')
    body = bytearray(MAGIC + struct.pack('<HHI', len(route), 0, metres))
    for lat, lon, kind in route:
        body += struct.pack('<iiB', round(lat * 1e7), round(lon * 1e7), kind)
    packet = bytes(body) + struct.pack('<I', zlib.crc32(body))
    unpack(packet)
    return packet


def unpack(packet):
    """([(lat, lon, kind)], metres) of a perfect packet, else PathError: the same rules as Route::valid in WalkGuide.h."""
    if len(packet) < 16 or packet[:4] != MAGIC:
        raise PathError('magic')
    count, zero, metres = struct.unpack_from('<HHI', packet, 4)
    if zero or not 2 <= count <= MAX_POINTS or len(packet) != 16 + 9 * count or not 1 <= metres <= MAX_TOTAL_M:
        raise PathError('size')
    if zlib.crc32(packet[:-4]) != struct.unpack_from('<I', packet, len(packet) - 4)[0]:
        raise PathError('crc')
    route = []
    for i in range(count):
        lat, lon, kind = struct.unpack_from('<iiB', packet, 12 + 9 * i)
        if abs(lat) > 850000000 or abs(lon) > 1800000000 or kind not in (SHAPE, ARRIVE) + TURNS or \
                (i == count - 1) != (kind == ARRIVE) or (i == 0 and kind != SHAPE):
            raise PathError('point')
        route.append((lat / 1e7, lon / 1e7, kind))
        if i and not 1.0 <= distance_m(route[-2], route[-1]) <= MAX_GAP_M:
            raise PathError('gap')
    return route, metres


# --- Where on it ------------------------------------------------------------------------------
def ahead(route, lat, lon):
    """What lies in front of a position on the route: {'off': metres beside it, 'left': metres to the end,
    'turn': kind of the next turn or ARRIVE, 'turn_m': metres to it}."""
    line = _Line([p[:2] for p in route])
    cos = math.cos(math.radians(route[0][0]))
    x, y = _wrap(lon - route[0][1]) * M_PER_DEG * cos, (lat - route[0][0]) * M_PER_DEG
    best = None
    for k, ((ax, ay), (bx, by)) in enumerate(zip(line.xy, line.xy[1:])):
        dx, dy = bx - ax, by - ay
        t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        off = math.hypot(ax + dx * t - x, ay + dy * t - y)
        if best is None or off < best[0] - 0.01:
            best = (off, line.at[k] + t * (line.at[k + 1] - line.at[k]))
    off, here = best
    turn = next((i for i in range(1, len(route)) if route[i][2] != SHAPE and line.at[i] > here - 1.0), len(route) - 1)
    return {'off': off, 'left': max(0.0, line.length - here), 'turn': route[turn][2], 'turn_m': max(0.0, line.at[turn] - here)}
