"""Privacy-preserving request metrics (REHBER_METRICS_FILE): one JSON line per request.

Kept: the minute (epoch seconds rounded down), the endpoint, the HTTP status, the time to the
response headers in ms, and a few answer-quality headers the server already sends (quality code,
aim, answer source, scene-model status, offline check, critical-value verdicts, cache hit, low-light).
Never kept: text, images, audio, tokens, device keys, request ids, IP addresses, locations.

`summarize(path)` turns the file into the numbers a report needs (counts, median/95th latency,
offline-check and dual-reader agreement), without reading anything else.
"""
import json
import statistics
import threading
import time

HEADER_FIELDS = {
    'X-Quality-Code': 'quality', 'X-Aim': 'aim', 'X-Answer-Source': 'source', 'X-Vlm-Status': 'vlm',
    'X-Offline-Check': 'offline_check', 'X-Critical-Values': 'critical', 'X-Cache-Hit': 'cache',
    'X-Low-Light-Enhanced': 'low_light', 'X-Cloud-Quota': 'quota',
}
_MAX_VALUE = 40


class MetricsLog:
    def __init__(self, path, clock=time.time):
        self.path = str(path)
        self._clock = clock
        self._lock = threading.Lock()

    def record(self, endpoint, status, headers, elapsed_ms):
        row = {'t': int(self._clock() // 60 * 60), 'path': endpoint,
               'status': int(str(status).split(' ', 1)[0]) if status else 0, 'ms': int(round(elapsed_ms))}
        for header, key in HEADER_FIELDS.items():
            value = (headers or {}).get(header)
            if value is not None:
                row[key] = str(value)[:_MAX_VALUE]
        line = json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n'
        with self._lock:
            with open(self.path, 'a', encoding='utf-8') as f:
                f.write(line)


def summarize(path):
    """{'requests', 'by_path': {path: {'n', 'errors', 'p50_ms', 'p95_ms'}}, 'offline_check': {...}, 'critical': {...}}."""
    by_path, offline, critical, total = {}, {}, {}, 0
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            total += 1
            bucket = by_path.setdefault(row.get('path', '?'), {'n': 0, 'errors': 0, 'ms': []})
            bucket['n'] += 1
            bucket['errors'] += int(row.get('status', 0) >= 500)
            bucket['ms'].append(int(row.get('ms', 0)))
            if 'offline_check' in row:
                offline[row['offline_check']] = offline.get(row['offline_check'], 0) + 1
            for part in str(row.get('critical', '')).split(','):
                name, _, count = part.partition('=')
                if name and count.isdigit():
                    critical[name] = critical.get(name, 0) + int(count)
    for bucket in by_path.values():
        ms = sorted(bucket.pop('ms'))
        bucket['p50_ms'] = int(statistics.median(ms)) if ms else None
        bucket['p95_ms'] = ms[min(len(ms) - 1, int(round(0.95 * (len(ms) - 1))))] if ms else None
    return {'requests': total, 'by_path': by_path, 'offline_check': offline, 'critical': critical}


if __name__ == '__main__':
    import sys
    print(json.dumps(summarize(sys.argv[1]), ensure_ascii=False, indent=2))
