"""Broken-glass finder (/v1/glass, services/ocr/glass.py): header validation, floor geometry that
must match the wristband (CAM_PARCASI_VE_SESSIZ_YON.md §4.1), clustering of overlapping frames,
the Ollama request contract (local Gemma), strict validation of the model JSON, profile-aware Turkish
speech that never claims the floor is safe, and the WSGI contract. No network and no real model: an
injected FakeOllama `post` (ollama_fakes.py) stands in for the Ollama transport, and TTS is faked."""
import io
import json
import math
import re
import sys
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import glass  # noqa: E402
import local_vlm  # noqa: E402
from agent import match_intent  # noqa: E402
from app import App, EngineError  # noqa: E402
from glass import (  # noqa: E402
    Camera,
    Detection,
    GlassFinder,
    GlassRequestError,
    GlassUnavailable,
    cluster_targets,
    clock_from_azimuth,
    compose_glass_speech,
    detection_from_box,
    floor_point,
    guard_glass_speech,
    parse_camera_header,
    parse_frames_header,
    parse_pose_header,
    validate_glass,
)
from ollama_fakes import GEMMA, FakeOllama, images, ollama_reply, system_text, user_text  # noqa: E402
from scene import speech_cap, tr_fold  # noqa: E402

TOKEN = 'e5' * 32
TEST_URL = 'http://gemma.test:11434'   # never resolved: every finder here gets a FakeOllama post
REQUEST_ID = '0d' * 16
PROFILES = ('cocuk', 'yetiskin', 'yasli', 'uzman')
CAMERA = Camera(54.0, 41.0, 100.0)
SIZE = (320, 240)
# What the speech must never say: clean, safe, "no glass", "found them all", walk freely.
UNSAFE_FOLDED = re.compile(r'temiz|guven|\byok\b|kalmadi|hepsini|rahat(?:ca)?\s+yuru|guvenle')
TARGETS_RE = re.compile(r'-?\d{1,3}:\d{1,3}:[sl](?:;-?\d{1,3}:\d{1,3}:[sl]){0,3}')


# --- geometry helpers ---------------------------------------------------------------------------
def pose(pitch_down=45.0, yaw_right=0.0, roll_right=0.0):
    """Camera->world R (rows) for a camera pitched down, turned right and rolled right."""
    th = math.radians(pitch_down)
    # columns: image right, image down, optical axis (world X fwd, Y left, Z up)
    level = [[0.0, -math.sin(th), math.cos(th)], [-1.0, 0.0, 0.0], [0.0, -math.cos(th), -math.sin(th)]]
    rl = math.radians(roll_right)   # roll about the optical axis (camera z)
    roll = [[math.cos(rl), -math.sin(rl), 0.0], [math.sin(rl), math.cos(rl), 0.0], [0.0, 0.0, 1.0]]
    ps = -math.radians(yaw_right)   # turning right is a negative rotation about world Z
    yaw = [[math.cos(ps), -math.sin(ps), 0.0], [math.sin(ps), math.cos(ps), 0.0], [0.0, 0.0, 1.0]]

    def mul(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(yaw, mul(level, roll))


def pose_header(rotations):
    return ';'.join(','.join(f'{v:.4f}' for row in r for v in row) for r in rotations)


def project(R, x, y, camera=CAMERA):
    """World floor point (cm) -> normalised image point, the inverse of floor_point."""
    v = (x, y, -camera.height_cm)
    cam = [sum(R[k][i] * v[k] for k in range(3)) for i in range(3)]   # R^T v
    cx = 0.5 + cam[0] / cam[2] / (2 * math.tan(math.radians(camera.hfov) / 2))
    cy = 0.5 + cam[1] / cam[2] / (2 * math.tan(math.radians(camera.vfov) / 2))
    return cx, cy


def box_at(R, x, y, size=SIZE, half=8):
    """Gemma's [ymin, xmin, ymax, xmax] on 0-1000 around the floor point; `half` in pixels of `size`."""
    cx, cy = project(R, x, y)
    hx, hy = half / size[0], half / size[1]
    return [round(v * 1000) for v in (cy - hy, cx - hx, cy + hy, cx + hx)]


# --- fakes ----------------------------------------------------------------------------------
def frame_flags(count, overrides=None):
    out = []
    for n in range(1, count + 1):
        item = {'frame': n, 'floor_visible': True, 'too_dark': False, 'glare': False}
        item.update((overrides or {}).get(n, {}))
        out.append(item)
    return out


def shard(frame, box, kind='cam', size='kucuk', confidence='yuksek'):
    return {'frame': frame, 'box_2d': box, 'kind': kind, 'size': size, 'confidence': confidence}


def frame_json(flags=None, shards=()):
    """What the model writes about one frame."""
    flags = flags or frame_flags(1)[0]
    return {**{k: flags[k] for k in ('floor_visible', 'too_dark', 'glare')},
            'shards': [{k: v for k, v in s.items() if k != 'frame'} for s in shards]}


def glass_reply(frames, shards, done_reason='stop', raw=None, done=True):
    """The Ollama /api/chat replies of one scan, one per frame (usage 1000 in, 60 out each); `raw` replaces the content."""
    contents = [raw] if raw is not None else [
        json.dumps(frame_json(f, [s for s in shards if s['frame'] == f['frame']])) for f in frames or frame_flags(1)]
    return [ollama_reply(c, done=done, done_reason=done_reason, prompt_eval_count=1000, eval_count=60) for c in contents]


class ScanOllama(FakeOllama):
    """FakeOllama whose `response` may be a list: the answers about frame 1, 2, 3 of each scan."""

    def __call__(self, url, payload, timeout_s):
        answer = super().__call__(url, payload, timeout_s)
        if not isinstance(answer, list):
            return answer
        answer = answer[(len(self.calls) - 1) % len(answer)]
        if isinstance(answer, BaseException):
            raise answer
        return answer


class CloudGlassFinder(GlassFinder):
    """A finder that is NOT local (a model off this server): the per-request consent still applies to it."""
    local = False


def make_finder(response=None, error=None, delay=0.0, deadline_s=None, enabled=True, finder_cls=GlassFinder):
    fake = ScanOllama(response, error, delay)
    finder = finder_cls(url=TEST_URL, post=fake, enabled=enabled, deadline_s=deadline_s)
    return finder, fake


def make_jpeg(size=SIZE, color=(150, 140, 130), exif_orientation=None):
    img = Image.new('RGB', size, color)
    draw = ImageDraw.Draw(img)
    for x in range(0, size[0], 16):
        draw.line([(x, 0), (x, size[1])], fill=(color[0] // 2, color[1] // 2, color[2] // 2), width=2)
    buf = io.BytesIO()
    if exif_orientation is not None:
        exif = Image.Exif()
        exif[0x0112] = exif_orientation
        exif[0x010F] = 'REHBER-test'   # any metadata must be dropped before the cloud
        img.save(buf, 'JPEG', exif=exif.tobytes())
    else:
        img.save(buf, 'JPEG')
    return buf.getvalue()


class FakeEngine:
    """TTS only: speaks `mp3:<text>` so tests can read what would be heard."""
    def __init__(self):
        self.spoken = []
        self.fail = False

    def speak(self, text, speech_rate=165):
        if self.fail:
            raise EngineError()
        self.spoken.append((text, speech_rate))
        return b'mp3:' + text.encode('utf-8')


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


def assert_safe(test, speech):
    test.assertTrue(speech)
    test.assertIsNone(UNSAFE_FOLDED.search(tr_fold(speech)), speech)


# --- geometry ---------------------------------------------------------------------------------
class GeometryTest(unittest.TestCase):
    def test_45_degrees_down_straight_ahead(self):
        az, dist, point = floor_point(pose(45), 0.5, 0.5, 54, 41, 100)
        self.assertAlmostEqual(az, 0.0, places=6)
        self.assertAlmostEqual(dist, 100.0, places=6)
        self.assertAlmostEqual(point[0], 100.0, places=6)
        self.assertAlmostEqual(point[1], 0.0, places=6)

    def test_right_side_is_positive_azimuth(self):
        right = floor_point(pose(45), 0.8, 0.5, 54, 41, 100)
        left = floor_point(pose(45), 0.2, 0.5, 54, 41, 100)
        self.assertGreater(right[0], 5)
        self.assertLess(right[2][1], 0)          # world Y is left: the right side has Y < 0
        self.assertAlmostEqual(left[0], -right[0], places=6)
        self.assertGreater(right[1], 100)

    def test_turned_and_rolled_camera(self):
        az, dist, _ = floor_point(pose(45, yaw_right=30), 0.5, 0.5, 54, 41, 100)
        self.assertAlmostEqual(az, 30.0, places=6)
        self.assertAlmostEqual(dist, 100.0, places=6)
        az, _, _ = floor_point(pose(45, yaw_right=-120), 0.5, 0.5, 54, 41, 100)
        self.assertAlmostEqual(az, -120.0, places=6)
        # Image bottom is nearer than image top when the camera is upright...
        top, bottom = floor_point(pose(45), 0.5, 0.2, 54, 41, 100), floor_point(pose(45), 0.5, 0.8, 54, 41, 100)
        self.assertLess(bottom[1], top[1])
        # ... but after a 90° wrist roll the image's right side faces the user.
        near_side = floor_point(pose(45, roll_right=90), 0.8, 0.5, 54, 41, 100)
        far_side = floor_point(pose(45, roll_right=90), 0.2, 0.5, 54, 41, 100)
        self.assertLess(near_side[1], far_side[1])

    def test_projection_round_trip(self):
        R = pose(50, yaw_right=-20, roll_right=10)
        for x, y in ((80, 0), (120, -40), (60, 35), (200, 90)):
            cx, cy = project(R, x, y)
            _, _, point = floor_point(R, cx, cy, 54, 41, 100)
            self.assertAlmostEqual(point[0], x, places=6)
            self.assertAlmostEqual(point[1], y, places=6)

    def test_ray_above_the_floor_has_unknown_distance(self):
        az, dist, point = floor_point(pose(0), 0.5, 0.5, 54, 41, 100)   # level: horizon
        self.assertEqual((round(az, 6), dist, point), (0.0, 0.0, None))
        az, dist, point = floor_point(pose(-30, yaw_right=60), 0.5, 0.5, 54, 41, 100)   # looking up
        self.assertAlmostEqual(az, 60.0, places=6)
        self.assertEqual((dist, point), (0.0, None))
        # A ray just below the threshold (-0.02) still meets the floor far away.
        self.assertIsNotNone(floor_point(pose(2), 0.5, 0.5, 54, 41, 100)[2])

    def test_azimuth_convention_and_clock(self):
        self.assertEqual(glass.azimuth_deg(-1.0, 0.0), 180.0)
        self.assertEqual(glass.azimuth_deg(-1.0, -0.0), 180.0)   # never -180
        self.assertAlmostEqual(glass.azimuth_deg(0.0, -1.0), 90.0)   # right
        self.assertAlmostEqual(glass.azimuth_deg(0.0, 1.0), -90.0)   # left
        cases = {0: 12, 14: 12, 15: 1, 44: 1, 45: 2, 60: 2, 89: 3, 90: 3, 165: 6, 180: 6, -15: 11,
                 -30: 11, -45: 10, -90: 9, -165: 6, -179: 6, 105: 4}
        for az, hour in cases.items():
            self.assertEqual(clock_from_azimuth(az), hour, az)

    def test_detection_distance_is_the_near_edge(self):
        det = detection_from_box(0, (0.45, 0.45, 0.55, 0.55), pose(45), CAMERA)
        self.assertAlmostEqual(det.az, 0.0, places=6)
        self.assertLess(det.near_cm, 100.0)
        self.assertGreater(det.near_cm, 85.0)
        self.assertAlmostEqual(det.point[0], 100.0, places=6)
        far = detection_from_box(0, (0.45, 0.45, 0.55, 0.55), pose(5), CAMERA)   # ~8-11 m: unknown
        self.assertEqual((far.near_cm, far.point), (0.0, None))
        self.assertAlmostEqual(far.az, 0.0, places=6)
        sky = detection_from_box(0, (0.45, 0.0, 0.55, 0.02), pose(5), CAMERA)   # above the horizon
        self.assertEqual((sky.near_cm, sky.point), (0.0, None))


class ClusterTest(unittest.TestCase):
    def det(self, x, y, size='kucuk', confidence='orta', frame=0):
        dist = math.hypot(x, y)
        return Detection(frame, glass.azimuth_deg(x, y), dist, (x, y), 'cam', size, confidence)

    def test_same_shard_in_two_frames_is_one_target(self):
        targets = cluster_targets([self.det(100, -30, frame=0), self.det(110, -20, 'buyuk', frame=1)])
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0].size, 'l')   # large if any member is large
        self.assertEqual(targets[0].az, round(glass.azimuth_deg(105, -25)))
        self.assertEqual(targets[0].cm, round(math.hypot(100, -30)))   # the nearer member

    def test_separate_shards_stay_separate_nearest_first(self):
        targets = cluster_targets([self.det(150, 0), self.det(60, 40), self.det(150, 60)])
        self.assertEqual([t.cm for t in targets], sorted(t.cm for t in targets))
        self.assertEqual(len(targets), 3)

    def test_at_most_four_and_unknown_distance_last(self):
        dets = [self.det(50 + 40 * i, 0) for i in range(6)]
        dets.append(Detection(0, 70.0, 0.0, None, 'belirsiz', 'kucuk', 'dusuk'))
        targets = cluster_targets(dets + [Detection(0, -60.0, 0.0, None, 'cam', 'buyuk', 'orta')], max_targets=8)
        self.assertEqual([t.cm for t in targets[-2:]], [0, 0])
        self.assertEqual([t.az for t in targets[-2:]], [-60, 70])   # unknowns by |az|
        self.assertEqual(len(cluster_targets(dets)), 4)
        self.assertEqual([t.cm for t in cluster_targets(dets)], [50, 90, 130, 170])

    def test_unknown_distance_merges_by_angle(self):
        a = Detection(0, 40.0, 0.0, None, 'cam', 'kucuk', 'orta')
        b = Detection(1, 50.0, 0.0, None, 'cam', 'buyuk', 'orta')
        c = Detection(2, 70.0, 0.0, None, 'cam', 'kucuk', 'orta')
        targets = cluster_targets([a, b, c])
        self.assertEqual(len(targets), 2)
        self.assertEqual((targets[0].az, targets[0].size), (45, 'l'))
        # circular mean across the ±180 seam
        seam = cluster_targets([Detection(0, 175.0, 0.0, None, 'cam', 'kucuk', 'orta'),
                                Detection(1, -175.0, 0.0, None, 'cam', 'kucuk', 'orta')])
        self.assertEqual([t.az for t in seam], [180])

    def test_highest_confidence_names_the_kind(self):
        low = Detection(0, 0.0, 100.0, (100.0, 0.0), 'belirsiz', 'kucuk', 'dusuk')
        high = Detection(1, 0.0, 95.0, (105.0, 5.0), 'seramik', 'kucuk', 'yuksek')
        target = cluster_targets([low, high])[0]
        self.assertEqual((target.kind, target.confidence), ('seramik', 'yuksek'))
        self.assertEqual(target.header_token(), f'{target.az}:95:s')


# --- headers -----------------------------------------------------------------------------------
class HeaderTest(unittest.TestCase):
    def test_frames(self):
        self.assertEqual(parse_frames_header('100,200,300', 600), [100, 200, 300])
        self.assertEqual(parse_frames_header(' 600 ', 600), [600])
        for raw, length, status in ((None, 10, 400), ('', 10, 400), ('5,a', 10, 400), ('0,10', 10, 400),
                                    ('5,4', 10, 400), ('-5,15', 10, 400), ('5,,5', 10, 400),
                                    ('1,1,1,1', 4, 413), ('1.5', 1, 400)):
            with self.subTest(raw=raw):
                with self.assertRaises(GlassRequestError) as ctx:
                    parse_frames_header(raw, length)
                self.assertEqual((ctx.exception.status, ctx.exception.reason), (status, 'frames'))

    def test_pose(self):
        r1, r2 = pose(45), pose(40, yaw_right=35, roll_right=-5)
        parsed = parse_pose_header(pose_header([r1, r2]), 2)
        self.assertEqual(len(parsed), 2)
        self.assertAlmostEqual(parsed[1][0][1], r2[0][1], places=4)
        self.assertEqual(len(parse_pose_header(pose_header([r1]) + ';', 1)), 1)   # trailing ';'
        scaled = [[2 * v for v in row] for row in r1]
        reflected = [r1[0], r1[1], [-v for v in r1[2]]]
        skewed = [[1, 0, 0], [0.1, 1, 0], [0, 0, 1]]
        bad = [None, '', pose_header([r1]), pose_header([r1, r2, r1]), pose_header([scaled, r2]),
               pose_header([reflected, r2]), pose_header([skewed, r2]), '1,0,0,0,1,0,0,0;' + pose_header([r2]),
               'nan,0,0,0,1,0,0,0,1;' + pose_header([r2]), '1e0,0,0,0,1,0,0,0,1;' + pose_header([r2])]
        for raw in bad:
            with self.subTest(raw=raw):
                with self.assertRaises(GlassRequestError) as ctx:
                    parse_pose_header(raw, 2)
                self.assertEqual((ctx.exception.status, ctx.exception.reason), (400, 'pose'))

    def test_camera(self):
        self.assertEqual(parse_camera_header(None), Camera(54.0, 41.0, 100.0))
        self.assertEqual(parse_camera_header(''), Camera(54.0, 41.0, 100.0))
        self.assertEqual(parse_camera_header('hfov=66,vfov=50.5,h=85'), Camera(66.0, 50.5, 85.0))
        self.assertEqual(parse_camera_header('h=120'), Camera(54.0, 41.0, 120.0))
        for raw in ('hfov=10', 'vfov=121', 'h=29', 'h=201', 'hfov=60,hfov=61', 'fov=60', 'h', 'h=abc',
                    'h=100;hfov=50', 'h=inf'):
            with self.subTest(raw=raw):
                with self.assertRaises(GlassRequestError) as ctx:
                    parse_camera_header(raw)
                self.assertEqual((ctx.exception.status, ctx.exception.reason), (400, 'camera'))


# --- model contract ------------------------------------------------------------------------------
class ValidationTest(unittest.TestCase):
    def test_boxes_are_clamped_or_dropped(self):
        def item(box, kind='cam', size='kucuk', confidence='yuksek'):
            return {'box_2d': box, 'kind': kind, 'size': size, 'confidence': confidence}
        ok = [100, 100, 200, 200]
        data = {**frame_json(), 'shards': [
            item([40, -60, 1250, 125]),                 # clamped to the frame
            item([50, 500, 60, 400]),                   # inverted: dropped
            item([50, 50, 60, 50]),                     # empty: dropped
            item([10, 1250, 20, 1500]),                 # outside: dropped
            item([1, 1, 9]),                            # three numbers: dropped
            item([1, 1, 9, '9']), item([1, 1, 9, True]), item([1, 1, 9, float('nan')]),   # not numbers: dropped
            item({'x0': 1, 'y0': 1, 'x1': 9, 'y1': 9}),   # the old pixel form: dropped
            item(ok, kind='plastik'), item(ok, size='orta'), item(ok, confidence='kesin'),   # enum: dropped
            {'box_2d': ok, 'kind': 'cam', 'size': 'kucuk'}, 'cam',
            item([20, 10.5, 40.5, 30], 'seramik', 'buyuk', 'dusuk'),
        ]}
        flags, shards = validate_glass(data)
        self.assertEqual(flags, {'floor_visible': True, 'too_dark': False, 'glare': False})
        self.assertEqual(len(shards), 2)
        first, second = shards
        self.assertEqual(first['box'], (0.0, 0.04, 0.125, 1.0))   # (x0, y0, x1, y1) on 0..1
        self.assertEqual((second['kind'], second['size'], second['confidence']), ('seramik', 'buyuk', 'dusuk'))
        self.assertEqual(second['box'], (0.0105, 0.02, 0.03, 0.0405))

    def test_per_frame_cap(self):
        boxes = [shard(1, [0, i * 10, 50, i * 10 + 50]) for i in range(10)]
        data = frame_json(shards=boxes)
        self.assertEqual(len(validate_glass(data)[1]), glass.MAX_SHARDS_PER_FRAME)
        self.assertEqual(glass.GLASS_SCHEMA['properties']['shards']['maxItems'], glass.MAX_SHARDS_PER_FRAME)

    def test_malformed_top_level(self):
        good = frame_json()
        for data in (None, [], {'shards': []}, {**good, 'speech': 'temiz'}, {**good, 'shards': 'cam'},
                     {**good, 'floor_visible': 'yes'}, {**good, 'glare': 1}, {'frames': [], 'shards': []}):
            with self.subTest(data=data):
                with self.assertRaises(GlassUnavailable) as ctx:
                    validate_glass(data)
                self.assertEqual(ctx.exception.reason, 'malformed')


class RequestContractTest(unittest.TestCase):
    def test_request_shape(self):
        with patch.dict('os.environ', {'REHBER_OLLAMA_MODEL': '', 'REHBER_GLASS_DEADLINE_S': ''}):
            finder, fake = make_finder(glass_reply(frame_flags(2), []))
        self.addCleanup(finder.close)
        frames = [glass.prepare_frame(make_jpeg((1600, 1200))), glass.prepare_frame(make_jpeg(SIZE))]
        found = finder.find(frames)
        self.assertEqual(found['shards'], [])
        self.assertEqual(found['usage'], {'input': 2000, 'output': 120})   # both calls together
        self.assertEqual(len(fake.calls), 2)      # one frame per request
        payload = fake.calls[0]
        self.assertEqual(fake.posts[0][0], TEST_URL + '/api/chat')
        for _, timeout_s in fake.posts:            # one deadline for the whole scan
            self.assertLessEqual(timeout_s, glass.GLASS_DEADLINE_S)
            self.assertGreater(timeout_s, glass.GLASS_DEADLINE_S - 1.0)
        self.assertEqual(payload['model'], GEMMA)
        self.assertEqual((payload['stream'], payload['think']), (False, False))
        self.assertEqual(payload['format'], glass.GLASS_SCHEMA)   # Ollama structured output = the strict schema
        self.assertEqual(payload['options'], {'temperature': 0, 'num_predict': glass.NUM_PREDICT,
                                              'num_ctx': local_vlm.env_num_ctx()})
        self.assertEqual(payload['messages'][0], {'role': 'system', 'content': glass.GLASS_SYSTEM_PROMPT})
        self.assertIn('YERDEKİ', system_text(payload))
        self.assertEqual([m['role'] for m in payload['messages']], ['system', 'user'])
        # The frames in order, one each; only the image differs, so the rules before it stay in the prompt cache.
        self.assertEqual({user_text(c) for c in fake.calls}, {'Bu karede yerdeki kırık cam ve seramik parçalarını işaretle.'})
        self.assertEqual([len(images(c)) for c in fake.calls], [1, 1])
        sent = [images(c)[0] for c in fake.calls]
        self.assertEqual(sent, [f['jpeg'] for f in frames])
        sizes = []
        for raw in sent:
            self.assertNotIn(b'Exif', raw)
            with Image.open(io.BytesIO(raw)) as img:
                self.assertEqual(img.format, 'JPEG')
                self.assertEqual(dict(img.getexif()), {})
                sizes.append(img.size)
        self.assertEqual(sizes, [(1024, 768), (320, 240)])   # downscaled to <= 1024 px, sensor orientation

    def test_schema_is_strict(self):
        def walk(node):
            if node.get('type') == 'object':
                self.assertIs(node['additionalProperties'], False)
                self.assertEqual(set(node['required']), set(node['properties']))
                for child in node['properties'].values():
                    walk(child)
            if node.get('type') == 'array':
                walk(node['items'])
        walk(glass.GLASS_SCHEMA)
        self.assertEqual(list(glass.GLASS_SCHEMA['properties']), ['floor_visible', 'too_dark', 'glare', 'shards'])

    def test_frames_keep_sensor_orientation_and_lose_metadata(self):
        frame = glass.prepare_frame(make_jpeg((320, 240), exif_orientation=6))
        self.assertEqual(frame['size'], (320, 240))   # EXIF rotation ignored: pose refers to sensor axes
        with Image.open(io.BytesIO(frame['jpeg'])) as img:
            self.assertEqual(dict(img.getexif()), {})
            self.assertNotIn('exif', img.info)
        with self.assertRaises(glass.GlassImageError):
            glass.prepare_frame(b'\xff\xd8not a jpeg')
        buf = io.BytesIO()
        Image.new('RGB', (8, 8)).save(buf, 'PNG')
        with self.assertRaises(glass.GlassImageError):
            glass.prepare_frame(buf.getvalue())

    def test_error_mapping(self):
        cases = [
            (TimeoutError('t'), 'timeout'),
            (ConnectionRefusedError(111, 'Connection refused'), 'connection'),
            (urllib.error.URLError(ConnectionRefusedError(111, 'Connection refused')), 'connection'),
            (urllib.error.HTTPError(TEST_URL + '/api/chat', 500, 'Internal Server Error', {}, None), 'api_error'),
            (urllib.error.HTTPError(TEST_URL + '/api/chat', 404, 'model not found', {}, None), 'api_error'),
            (json.JSONDecodeError('x', '<html>', 0), 'malformed'),
            (RuntimeError('x'), 'client_error'),
        ]
        frames = [glass.prepare_frame(make_jpeg())]
        for error, reason in cases:
            with self.subTest(reason=reason, error=type(error).__name__):
                finder, fake = make_finder(error=error)
                self.addCleanup(finder.close)
                with self.assertRaises(GlassUnavailable) as ctx:
                    finder.find(frames)
                self.assertEqual(ctx.exception.reason, reason)
                self.assertEqual(len(fake.calls), 1)

    def test_length_incomplete_and_bad_json(self):
        frames = [glass.prepare_frame(make_jpeg())]
        no_message = glass_reply([], [])
        del no_message[0]['message']
        for response, reason in ((glass_reply([], [], 'length'), 'max_tokens'),
                                 (glass_reply([], [], raw='{"frames": [', done_reason='length'), 'max_tokens'),
                                 (glass_reply([], [], done=False, done_reason=None), 'incomplete'),
                                 (glass_reply([], [], raw='{not json'), 'malformed'),
                                 (glass_reply([], [], raw=''), 'malformed'),
                                 (glass_reply([], [], raw='Yerde cam yok.'), 'malformed'),
                                 (glass_reply([], [], raw='[]'), 'malformed'),
                                 (no_message, 'malformed'),
                                 (None, 'malformed')):
            with self.subTest(reason=reason, response=response):
                finder, _ = make_finder(response)
                self.addCleanup(finder.close)
                with self.assertRaises(GlassUnavailable) as ctx:
                    finder.find(frames)
                self.assertEqual(ctx.exception.reason, reason)

    def test_status_and_env_switch(self):
        self.assertEqual(GlassFinder(enabled=False).status(), 'disabled')
        for url in ('ftp://gemma.test', '127.0.0.1:11434'):   # an address the tier cannot use
            finder, fake = make_finder(glass_reply(frame_flags(1), []))
            finder.url = url
            self.assertEqual((GlassFinder(url=url, enabled=True, post=fake).status(), finder.status()),
                             ('client_init', 'client_init'))
            with self.assertRaises(GlassUnavailable) as ctx:
                finder.find([glass.prepare_frame(make_jpeg())])
            self.assertEqual((ctx.exception.reason, fake.calls), ('client_init', []))
        finder, _ = make_finder()
        self.assertTrue(finder.available())
        self.assertTrue(finder.local)
        self.assertIs(glass.OllamaGlassFinder, GlassFinder)
        clean = {'REHBER_SCENE_ENABLED': '', 'REHBER_GLASS_VLM': '', 'REHBER_OLLAMA_URL': '', 'REHBER_OLLAMA_MODEL': ''}
        with patch.dict('os.environ', clean):   # local Gemma: on unless switched off
            default = glass.make_glass_finder()
            self.assertIs(type(default), GlassFinder)
            self.assertEqual((default.enabled, default.url, default.model), (True, 'http://127.0.0.1:11434', GEMMA))
        with patch.dict('os.environ', dict(clean, REHBER_SCENE_ENABLED='1')):
            self.assertTrue(GlassFinder().enabled)
        with patch.dict('os.environ', dict(clean, REHBER_SCENE_ENABLED='0')):
            self.assertFalse(GlassFinder().enabled)   # an empty glass switch follows the scene switch
        with patch.dict('os.environ', {'REHBER_SCENE_ENABLED': '1', 'REHBER_GLASS_VLM': '0'}):
            self.assertFalse(GlassFinder().enabled)
        with patch.dict('os.environ', {'REHBER_SCENE_ENABLED': '0', 'REHBER_GLASS_VLM': '1',
                                       'REHBER_GLASS_DEADLINE_S': '12'}):
            finder = GlassFinder()
            self.assertEqual((finder.enabled, finder.deadline_s), (True, 12.0))
        with patch.dict('os.environ', {'REHBER_GLASS_DEADLINE_S': '90'}):
            self.assertEqual(GlassFinder().deadline_s, glass.GLASS_DEADLINE_S)

    def test_deadline(self):
        finder, fake = make_finder(glass_reply(frame_flags(1), []), delay=0.5, deadline_s=0.05)
        self.addCleanup(finder.close)
        start = time.monotonic()
        with self.assertRaises(GlassUnavailable) as ctx:
            finder.find([glass.prepare_frame(make_jpeg())])
        self.assertEqual(ctx.exception.reason, 'timeout')
        self.assertLess(time.monotonic() - start, 0.4)
        self.assertEqual(fake.posts[0][1], 1.0)   # the transport timeout never drops below one second


# --- speech -------------------------------------------------------------------------------------
def target(az, cm, size='s', kind='cam', confidence='yuksek'):
    return glass.Target(az, cm, size, kind, confidence, clock_from_azimuth(az))


class SpeechTest(unittest.TestCase):
    def test_found(self):
        speech = compose_glass_speech('found', [target(60, 75), target(-30, 140, 'l', 'belirsiz')])
        self.assertEqual(speech, 'Saat iki yönünde, yaklaşık bir adım ötede cam parçaları görüyorum. '
                                 'Saat on bir yönünde, iki adım ötede büyük bir parça var. '
                                 'Başka parçalar da olabilir; ayakkabısız yürüme.')
        speech = compose_glass_speech('found', [target(0, 30), target(180, 0, 'l', 'seramik', 'dusuk')])
        self.assertEqual(speech, 'Tam önünde, ayağının dibinde cam parçaları görüyorum. '
                                 'Arkanda büyük bir seramik parçası olabilir. '
                                 'Başka parçalar da olabilir; ayakkabısız yürüme.')
        speech = compose_glass_speech('found', [target(90, 0)], profile='yasli')
        self.assertEqual(speech, 'Saat üç yönünde cam parçaları görüyorum. '
                                 'Başka parçalar da olabilir; ayakkabısız yürümeyin.')
        self.assertEqual(compose_glass_speech('found', [target(60, 75)], profile='uzman'),
                         'Saat iki, bir adım: cam parçaları. Başka parça olabilir; ayakkabısız yürüme.')
        self.assertIn('bir büyüğüne haber ver', compose_glass_speech('found', [target(0, 75)], profile='cocuk'))
        self.assertIn('ayağınızın dibinde', compose_glass_speech('found', [target(0, 39)], profile='yasli'))

    def test_found_is_capped_but_keeps_first_target_and_caution(self):
        many = [target(-150 + 75 * i, 300 + 100 * i, 'l', 'seramik', 'dusuk') for i in range(4)]
        for profile in PROFILES:
            with self.subTest(profile=profile):
                speech = compose_glass_speech('found', many, profile=profile)
                self.assertLessEqual(len(speech), speech_cap(profile))
                self.assertTrue(speech.startswith(glass.target_sentence(many[0], profile)))
                self.assertIn('ayakkab', speech)
                self.assertIn('olabilir', speech)

    def test_statuses(self):
        self.assertEqual(compose_glass_speech('none'),
                         'Bu taramada kırık parça göremedim. Saydam küçük parçaları kaçırabilirim; '
                         'ayakkabısız yürüme ve elinle yoklama.')
        self.assertIn('Bazı karelerde zemini göremedim.', compose_glass_speech('none', partial=True))
        self.assertIn('elinizle yoklamayın', compose_glass_speech('none', profile='yasli'))
        self.assertIn('Kolunu yere doğru', compose_glass_speech('no_floor'))
        self.assertIn('karanlık', compose_glass_speech('dark'))
        self.assertEqual(compose_glass_speech('no_consent'),
                         "Cam parçası aramak için bulut izni gerekiyor. Ajana 'bulut iznini aç' diyebilirsin.")
        self.assertTrue(compose_glass_speech('no_consent', profile='yasli').endswith('diyebilirsiniz.'))
        self.assertTrue(compose_glass_speech('unavailable').startswith('Cam araması şu an yapılamıyor.'))

    def test_consent_phrase_is_what_the_agent_understands(self):
        for profile in PROFILES:
            phrase = re.search(r"'([^']+)'", compose_glass_speech('no_consent', profile=profile)).group(1)
            self.assertEqual(match_intent(phrase), ('cloud', {'on': 1, 'question': False}))

    def test_no_speech_ever_promises_safety(self):
        samples = [[target(60, 75)], [target(0, 20, 'l')], [target(-90, 0, 's', 'belirsiz', 'dusuk')],
                   [target(30 * i, 50 * i + 40) for i in range(4)]]
        for profile in PROFILES:
            for status in glass.STATUSES:
                for targets in (samples if status == 'found' else [[]]):
                    for partial in (False, True):
                        speech = compose_glass_speech(status, targets, profile, partial)
                        with self.subTest(profile=profile, status=status, speech=speech):
                            assert_safe(self, speech)
                            if status in ('found', 'none', 'unavailable'):
                                self.assertIn('ayakkab', tr_fold(speech).replace('ı', 'i'))
                            if status in ('found', 'none'):
                                self.assertIn('olabilir' if status == 'found' else 'kacirabilirim', tr_fold(speech))

    def test_guard_removes_guarantees(self):
        text = ('Saat iki yönünde cam parçaları görüyorum. Yerde başka cam yok. Zemin temiz. '
                'Artık güvenle yürüyebilirsin. Hepsini buldum.')
        speech, changed = guard_glass_speech(text)
        self.assertTrue(changed)
        self.assertEqual(speech, 'Saat iki yönünde cam parçaları görüyorum. Ayakkabısız yürüme ve elinle yoklama.')
        speech, changed = guard_glass_speech('Önün açık, rahatça yürü.', profile='yasli')
        self.assertTrue(changed)
        assert_safe(self, speech)
        self.assertIn('yoklamayın', speech)
        clean = 'Saat iki yönünde cam parçaları görüyorum. Başka parçalar da olabilir; ayakkabısız yürüme.'
        self.assertEqual(guard_glass_speech(clean), (clean, False))


# --- scan ---------------------------------------------------------------------------------------
class ScanTest(unittest.TestCase):
    def setUp(self):
        self.poses = [pose(45, yaw_right=-40), pose(45), pose(45, yaw_right=30)]
        self.jpegs = [make_jpeg() for _ in self.poses]

    def run_scan(self, response=None, consent=True, error=None, profile='yetiskin', jpegs=None, poses=None,
                 enabled=True):
        finder, fake = make_finder(response, error=error, enabled=enabled)
        self.addCleanup(finder.close)
        result = glass.scan(finder, jpegs or self.jpegs, poses or self.poses, CAMERA, profile=profile,
                            cloud_consent=consent)
        return result, fake

    def test_overlapping_frames_found(self):
        # Shard A at 1.6 m, ~17° right: seen by frames 2 and 3. Shard B at 0.8 m, ~40° left: frame 1.
        ax, ay, bx, by = 150, -45, 60, 50
        shards = [shard(2, box_at(self.poses[1], ax, ay), size='kucuk'),
                  shard(3, box_at(self.poses[2], ax, ay), size='buyuk', confidence='orta'),
                  shard(1, box_at(self.poses[0], bx, by), kind='seramik')]
        result, fake = self.run_scan(glass_reply(frame_flags(3), shards))
        self.assertEqual(result.status, 'found')
        self.assertEqual(len(result.targets), 2)
        near, far = result.targets
        self.assertAlmostEqual(near.az, glass.azimuth_deg(bx, by), delta=2)
        self.assertAlmostEqual(far.az, glass.azimuth_deg(ax, ay), delta=2)
        self.assertLess(near.cm, math.hypot(bx, by))
        self.assertGreater(near.cm, math.hypot(bx, by) - 20)
        self.assertLess(far.cm, math.hypot(ax, ay))
        self.assertGreater(far.cm, math.hypot(ax, ay) - 25)
        self.assertEqual((near.size, far.size), ('s', 'l'))
        self.assertEqual((near.clock, far.clock), (11, 1))
        self.assertEqual(result.speech, 'Saat on bir yönünde, yaklaşık bir adım ötede seramik parçaları görüyorum. '
                                        'Saat bir yönünde, iki adım ötede büyük bir cam parçası var. '
                                        'Başka parçalar da olabilir; ayakkabısız yürüme.')
        self.assertTrue(TARGETS_RE.fullmatch(result.targets_header()))
        self.assertEqual(result.targets_header(), f'{near.az}:{near.cm}:s;{far.az}:{far.cm}:l')
        self.assertEqual(len(fake.calls), 3)   # one call per frame
        self.assertEqual(result.as_json()['vlm_tokens'], {'input': 3000, 'output': 180})

    def test_none_and_partial(self):
        result, _ = self.run_scan(glass_reply(frame_flags(3), []))
        self.assertEqual((result.status, result.targets, result.targets_header()), ('none', [], ''))
        self.assertTrue(result.speech.startswith('Bu taramada kırık parça göremedim.'))
        self.assertNotIn('Bazı karelerde', result.speech)
        result, _ = self.run_scan(glass_reply(frame_flags(3, {2: {'floor_visible': False}}), []))
        self.assertEqual(result.status, 'none')
        self.assertIn('Bazı karelerde zemini göremedim.', result.speech)

    def test_no_floor_and_dark_from_the_model(self):
        flags = frame_flags(3, {n: {'floor_visible': False} for n in (1, 2, 3)})
        result, _ = self.run_scan(glass_reply(flags, []))
        self.assertEqual(result.status, 'no_floor')
        self.assertEqual(result.frames[0], {'floor_visible': False, 'too_dark': False, 'glare': False})
        flags = frame_flags(3, {1: {'too_dark': True}, 2: {'floor_visible': False}, 3: {'too_dark': True}})
        result, _ = self.run_scan(glass_reply(flags, []))
        self.assertEqual(result.status, 'dark')
        # A shard in a dark frame is still reported.
        flags = frame_flags(1, {1: {'too_dark': True, 'floor_visible': False}})
        result, _ = self.run_scan(glass_reply(flags, [shard(1, box_at(self.poses[1], 100, 0))]),
                                  jpegs=self.jpegs[:1], poses=self.poses[1:2])
        self.assertEqual((result.status, result.targets[0].clock), ('found', 12))

    def test_pitch_black_frames_skip_the_model(self):
        black = [make_jpeg(color=(3, 3, 3)) for _ in self.poses]
        result, fake = self.run_scan(glass_reply(frame_flags(3), []), jpegs=black)
        self.assertEqual((result.status, fake.calls), ('dark', []))
        self.assertEqual(result.vlm_status, 'skipped_quality')
        # One lit frame is enough to ask the model.
        result, fake = self.run_scan(glass_reply(frame_flags(3), []), jpegs=black[:2] + self.jpegs[:1])
        self.assertEqual((result.status, len(fake.calls)), ('none', 3))

    def test_a_frame_without_an_answer_does_not_cost_the_others(self):
        replies = glass_reply(frame_flags(3), [shard(1, box_at(self.poses[0], 60, 50))])
        cut = glass_reply([], [], 'length')[0]      # the model ran into its output cap on frame 2
        result, fake = self.run_scan([replies[0], cut, replies[2]])
        self.assertEqual((result.status, len(result.targets), len(fake.calls)), ('found', 1, 3))
        self.assertEqual(result.frames[1], glass.UNSEEN)
        # Nothing found, one frame not looked at: the answer says that not everything was seen.
        result, _ = self.run_scan([replies[1], TimeoutError('slow'), replies[2]])
        self.assertEqual((result.status, result.vlm_status), ('none', 'ok'))
        self.assertIn('Bazı karelerde zemini göremedim.', result.speech)
        # No frame answered: the scan is unavailable, for the first reason.
        result, _ = self.run_scan([cut, ConnectionRefusedError(111, 'refused'), cut])
        self.assertEqual((result.status, result.vlm_status), ('unavailable', 'max_tokens'))

    def test_no_consent_never_calls_or_decodes(self):
        result, fake = self.run_scan(glass_reply(frame_flags(3), []), consent=False,
                                     jpegs=[b'\xff\xd8garbage'] * 3)
        self.assertEqual((result.status, fake.calls, result.frames), ('no_consent', [], []))
        self.assertIn("'bulut iznini aç'", result.speech)

    def test_model_failures_are_unavailable(self):
        cases = [dict(error=RuntimeError('down')), dict(error=ConnectionRefusedError(111, 'refused')),
                 dict(error=TimeoutError('slow')), dict(response=glass_reply([], [], 'length')),
                 dict(response=glass_reply([], [], raw='nope')), dict(enabled=False)]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                result, _ = self.run_scan(**kwargs)
                self.assertEqual(result.status, 'unavailable')
                self.assertTrue(result.speech.startswith('Cam araması şu an yapılamıyor.'))
                self.assertEqual(result.targets_header(), '')
        result, fake = self.run_scan(enabled=False, consent=False)
        self.assertEqual((result.status, result.vlm_status, fake.calls), ('unavailable', 'disabled', []))

    def test_json_shape(self):
        shards = [shard(2, box_at(self.poses[1], 120, -60), size='buyuk')]
        result, _ = self.run_scan(glass_reply(frame_flags(3), shards))
        data = result.as_json()
        self.assertEqual(set(data), {'status', 'speech', 'targets', 'frames', 'vlm_status', 'vlm_tokens'})
        self.assertEqual(set(data['targets'][0]), {'az', 'dist_cm', 'size', 'clock', 'kind', 'confidence'})
        self.assertEqual((data['targets'][0]['size'], data['targets'][0]['clock']), ('l', 1))
        self.assertEqual(len(data['frames']), 3)
        json.dumps(data)


# --- WSGI ---------------------------------------------------------------------------------------
class GlassHttpTest(unittest.TestCase):
    def setUp(self):
        self.engine = FakeEngine()
        self.poses = [pose(45, yaw_right=-30), pose(45, yaw_right=15)]
        self.frames = [make_jpeg(), make_jpeg()]

    def make_app(self, response=None, error=None, enabled=True, finder_cls=GlassFinder):
        self.finder, self.fake = make_finder(response or glass_reply(frame_flags(2), []), error, enabled=enabled,
                                             finder_cls=finder_cls)
        self.addCleanup(self.finder.close)
        return App(TOKEN, self.engine, glass_finder=self.finder)

    def call(self, app, frames=None, sizes=None, poses=None, camera='hfov=54,vfov=41,h=100',
             content_type='image/jpeg', length=None, **headers):
        frames = self.frames if frames is None else frames
        body = b''.join(frames)
        env = {
            'PATH_INFO': '/v1/glass', 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + TOKEN,
            'HTTP_X_REQUEST_ID': REQUEST_ID, 'CONTENT_TYPE': content_type,
            'CONTENT_LENGTH': str(len(body) if length is None else length), 'wsgi.input': io.BytesIO(body),
            'HTTP_X_GLASS_FRAMES': ','.join(str(len(f)) for f in frames) if sizes is None else sizes,
            'HTTP_X_GLASS_POSE': pose_header(self.poses[:len(frames)]) if poses is None else poses,
            'HTTP_X_CLOUD_CONSENT': '1',
        }
        if camera is not None:
            env['HTTP_X_GLASS_CAMERA'] = camera
        for key, value in headers.items():
            if value is None:
                env.pop(key, None)
            else:
                env[key] = value
        captured = []
        data = b''.join(app(env, lambda status, hdrs: captured.extend([status, dict(hdrs)])))
        return captured[0], captured[1], data

    def test_found_audio_reply(self):
        shards = [shard(1, box_at(self.poses[0], 70, 40, half=6)), shard(2, box_at(self.poses[1], 160, -40), size='buyuk')]
        app = self.make_app(glass_reply(frame_flags(2), shards))
        status, headers, body = self.call(app, HTTP_X_PROFILE='senior', HTTP_X_SPEECH_RATE='150')
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'audio/mpeg')
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(headers['X-Request-Id'], REQUEST_ID)
        self.assertEqual(headers['X-Glass-Status'], 'found')
        self.assertTrue(TARGETS_RE.fullmatch(headers['X-Glass-Targets']), headers['X-Glass-Targets'])
        first, second = (t.split(':') for t in headers['X-Glass-Targets'].split(';'))
        self.assertLess(int(first[0]), 0)       # left, nearer
        self.assertGreater(int(second[0]), 0)   # right, farther, large
        self.assertLess(int(first[1]), int(second[1]))
        self.assertEqual((first[2], second[2]), ('s', 'l'))
        spoken, rate = self.engine.spoken[-1]
        self.assertEqual(body, b'mp3:' + spoken.encode('utf-8'))
        self.assertEqual(rate, 150)
        self.assertIn('ayakkabısız yürümeyin', spoken)
        self.assertEqual(headers['Content-Length'], str(len(body)))
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual([len(images(c)) for c in self.fake.calls], [1, 1])   # one frame per request

    def test_json_reply(self):
        app = self.make_app()
        status, headers, body = self.call(app, HTTP_ACCEPT='application/json')
        self.assertEqual(status, '200 OK')
        self.assertTrue(headers['Content-Type'].startswith('application/json'))
        data = json.loads(body)
        self.assertEqual((data['status'], data['targets']), ('none', []))
        self.assertEqual(len(data['frames']), 2)
        self.assertTrue(data['speech'].startswith('Bu taramada kırık parça göremedim.'))
        self.assertEqual(headers['X-Glass-Status'], 'none')
        self.assertNotIn('X-Glass-Targets', headers)
        self.assertEqual(self.engine.spoken, [])   # no TTS for JSON

    def test_local_finder_needs_no_consent_header(self):
        # 11 Dec 2026: the frames never leave the server (local Gemma), so no X-Cloud-Consent is needed.
        app = self.make_app()
        for consent in ('0', None, '1'):
            with self.subTest(consent=consent):
                before = len(self.fake.calls)
                status, headers, _ = self.call(app, HTTP_X_CLOUD_CONSENT=consent)
                self.assertEqual((status, headers['X-Glass-Status']), ('200 OK', 'none'))
                self.assertEqual(len(self.fake.calls), before + 2)

    def test_no_consent_and_unavailable_are_200(self):
        app = self.make_app(finder_cls=CloudGlassFinder)   # a finder that is not local keeps the consent
        status, headers, body = self.call(app, HTTP_X_CLOUD_CONSENT='0')
        self.assertEqual((status, headers['X-Glass-Status']), ('200 OK', 'no_consent'))
        self.assertIn("'bulut iznini aç'".encode('utf-8'), body)
        status, headers, _ = self.call(app, HTTP_X_CLOUD_CONSENT=None)
        self.assertEqual(headers['X-Glass-Status'], 'no_consent')
        self.assertEqual(self.fake.calls, [])
        status, headers, _ = self.call(app, HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual((headers['X-Glass-Status'], len(self.fake.calls)), ('none', 2))
        for kwargs in (dict(error=RuntimeError('down')), dict(error=ConnectionRefusedError(111, 'refused')),
                       dict(enabled=False), dict(response=glass_reply([], [], 'length'))):
            app = self.make_app(**kwargs)
            status, headers, body = self.call(app)
            with self.subTest(kwargs=kwargs):
                self.assertEqual((status, headers['X-Glass-Status']), ('200 OK', 'unavailable'))
                self.assertNotIn('X-Glass-Targets', headers)
                self.assertTrue(body.startswith('mp3:Cam araması şu an yapılamıyor.'.encode('utf-8')))

    def test_tts_failure_keeps_headers(self):
        shards = [shard(1, box_at(self.poses[0], 70, 40))]
        app = self.make_app(glass_reply(frame_flags(2), shards))
        self.engine.fail = True
        status, headers, body = self.call(app)
        self.assertEqual((status, body, headers['X-Glass-Status']), ('200 OK', b'', 'found'))
        self.assertTrue(TARGETS_RE.fullmatch(headers['X-Glass-Targets']))

    def test_unexpected_bug_is_spoken_not_500(self):
        app = self.make_app(glass_reply(frame_flags(2), [shard(1, box_at(self.poses[0], 70, 40))]))
        with patch.object(glass, 'cluster_targets', side_effect=KeyError('gizli')), \
                self.assertLogs('rehber.app', 'ERROR') as logs:
            status, headers, body = self.call(app)
        self.assertEqual((status, headers['X-Glass-Status']), ('200 OK', 'unavailable'))
        self.assertNotIn('X-Glass-Targets', headers)
        self.assertTrue(body.startswith('mp3:Cam araması şu an yapılamıyor.'.encode('utf-8')))
        self.assertNotIn('gizli', ''.join(logs.output))
        self.assertEqual(self.call(app)[0], '200 OK')   # the slot was released

    def test_request_errors(self):
        app = self.make_app()
        f = self.frames
        big = make_jpeg((1200, 900), color=(200, 10, 90))
        cases = [
            (dict(HTTP_AUTHORIZATION='Bearer ' + 'x' * 64), '401 Unauthorized', 'authorization'),
            (dict(HTTP_X_REQUEST_ID='ABC'), '400 Bad Request', 'request_id'),
            (dict(REQUEST_METHOD='GET'), '404 Not Found', 'endpoint'),
            (dict(content_type='image/png'), '415 Unsupported Media Type', 'jpeg_required'),
            (dict(content_type=''), '415 Unsupported Media Type', 'jpeg_required'),
            (dict(length='abc'), '400 Bad Request', 'length'),
            (dict(frames=[], sizes='0', poses=''), '400 Bad Request', 'empty'),
            (dict(length=str(glass.MAX_BODY_BYTES + 1)), '413 Payload Too Large', 'length'),
            (dict(sizes=None, HTTP_X_GLASS_FRAMES=None), '400 Bad Request', 'frames'),
            (dict(sizes=f'{len(f[0])},{len(f[1]) - 1}'), '400 Bad Request', 'frames'),
            (dict(frames=f + f[:2], poses=pose_header(self.poses * 2)), '413 Payload Too Large', 'frames'),
            (dict(poses=pose_header(self.poses[:1])), '400 Bad Request', 'pose'),
            (dict(poses=None, HTTP_X_GLASS_POSE=None), '400 Bad Request', 'pose'),
            (dict(poses='1,0,0,0,1,0,0,0,2;' + pose_header(self.poses[1:])), '400 Bad Request', 'pose'),
            (dict(camera='hfov=200'), '400 Bad Request', 'camera'),
            (dict(camera='h=100,zoom=2'), '400 Bad Request', 'camera'),
            (dict(frames=[f[0], b'\x00\x00' + f[1][2:]]), '400 Bad Request', 'frame_jpeg'),
            (dict(length=str(len(f[0]) + len(f[1]) + 10), sizes=f'{len(f[0])},{len(f[1]) + 10}'),
             '400 Bad Request', 'incomplete'),
            (dict(frames=[f[0], b'\xff\xd8\xff\xe0broken']), '422 Unprocessable Entity', 'image'),
        ]
        for kwargs, expected, reason in cases:
            env_over = {k: v for k, v in kwargs.items() if k.isupper()}
            call_kw = {k: v for k, v in kwargs.items() if not k.isupper()}
            with self.subTest(reason=reason, expected=expected):
                status, headers, data = self.call(app, **call_kw, **env_over)
                self.assertEqual(status, expected)
                self.assertEqual(json.loads(data), {'error': reason})
                self.assertNotIn('X-Glass-Status', headers)
        self.assertEqual(self.fake.calls, [])
        status, _, _ = self.call(app, frames=[big, big], camera=None)   # 2 big frames still fit
        self.assertEqual(status, '200 OK')
        self.assertEqual(len(self.fake.calls), 2)

    def test_camera_header_reaches_the_geometry(self):
        shards = [shard(1, box_at(self.poses[0], 100, 0))]
        app = self.make_app(glass_reply(frame_flags(1), shards))
        _, h100, _ = self.call(app, frames=self.frames[:1], HTTP_ACCEPT='application/json')
        _, h50, _ = self.call(app, frames=self.frames[:1], camera='h=50', HTTP_ACCEPT='application/json')
        d100 = int(h100['X-Glass-Targets'].split(':')[1])
        d50 = int(h50['X-Glass-Targets'].split(':')[1])
        self.assertAlmostEqual(d50 * 2, d100, delta=2)

    def test_busy_slot(self):
        app = self.make_app()
        app._glass_slot.acquire()
        try:
            status, _, data = self.call(app)
        finally:
            app._glass_slot.release()
        self.assertEqual((status, json.loads(data)), ('503 Service Unavailable', {'error': 'busy'}))
        app.slot.acquire()   # an OCR read in flight does not block a glass scan
        try:
            self.assertEqual(self.call(app)[0], '200 OK')
        finally:
            app.slot.release()

    def test_nothing_is_logged(self):
        shards = [shard(1, box_at(self.poses[0], 70, 40))]
        app = self.make_app(glass_reply(frame_flags(2), shards))
        with self.assertNoLogs('rehber', level='DEBUG'):
            self.call(app)
            self.call(app, HTTP_X_CLOUD_CONSENT='0')


if __name__ == '__main__':
    unittest.main()
