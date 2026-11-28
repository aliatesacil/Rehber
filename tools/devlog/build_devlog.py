"""REHBER devlog builder: copies the project's documents into ~/Desktop/devlog and builds DEVLOG.md (one long
Markdown file) and index.html (the browsable viewer). Moved into the project on 2026-11-06 from the scratch
folder of the tool that first built the devlog (build_devlog.py + build_index.py + template.html), with:
  - a sync step (that tool copied the files by hand),
  - PNG previews kept (work since v61 has PNG renders only; the old pipeline replaced them with a caption).
Usage: python3 tools/devlog/build_devlog.py [--dst DIR]"""
import os, json, re, shutil, sys, html as _h
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", ".."))
DST = sys.argv[sys.argv.index("--dst")+1] if "--dst" in sys.argv else os.path.expanduser("~/Desktop/devlog")
SCOPE = ["README.md", "docs", "hardware", "mechanical", "firmware", "apps/android"]   # as the first devlog

def sync():
    """Copy every .md and .svg in SCOPE, and every .png a document shows, keeping modification times."""
    n = {"md": 0, "svg": 0, "png": 0}
    files = []
    for top in SCOPE:
        p = os.path.join(SRC, top)
        if os.path.isfile(p): files.append(top); continue
        for dp, dn, fs in os.walk(p):
            dn[:] = [d for d in dn if not d.startswith(".") and d not in ("node_modules", "build", "checks")]
            files += [os.path.relpath(os.path.join(dp, f), SRC) for f in fs if f.endswith((".md", ".svg"))]
    pngs = set()
    for rel in [f for f in files if f.endswith(".md")]:
        txt = open(os.path.join(SRC, rel), encoding="utf-8", errors="replace").read()
        for t in re.findall(r'\]\(([^)\s]+\.png)\)', txt):
            if t.startswith(("http://", "https://")): continue
            q = os.path.normpath(os.path.join(os.path.dirname(rel), t))
            if os.path.isfile(os.path.join(SRC, q)): pngs.add(q)
    for rel in files + sorted(pngs):
        s, d = os.path.join(SRC, rel), os.path.join(DST, rel)
        ext = rel.rsplit(".", 1)[1]
        if ext != "md" and os.path.exists(d) and os.path.getsize(d) == os.path.getsize(s) and int(os.path.getmtime(d)) == int(os.path.getmtime(s)):
            continue                                     # drawing unchanged
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d); n[ext] += 1
    print("synced", n, "->", DST)

os.makedirs(DST, exist_ok=True)
sync()

def restore_times():
    for dp, _, fs in os.walk(DST):
        for f in fs:
            p = os.path.join(dp, f)
            s = os.path.join(SRC, os.path.relpath(p, DST))
            if os.path.exists(s):
                st = os.stat(s)
                os.utime(p, (st.st_atime, st.st_mtime))

restore_times()
exec(open(os.path.join(HERE, "part1.py"), encoding="utf-8").read())
restore_times()

cats = {
    "overview": {"label": "Genel Bakış", "color": "#38bdf8", "desc": "Projenin güncel durumu ve tüm son gelişmeler (README)"},
    "hardware": {"label": "Donanım", "color": "#a78bfa", "desc": "KiCad devre/PCB araştırmaları ve donanım adayları"},
    "mechanical": {"label": "Mekanik", "color": "#f59e0b", "desc": "CAD, gövde, menteşe, kavrama ve sığma çalışmaları"},
    "firmware": {"label": "Yazılım", "color": "#10b981", "desc": "STM32 / ESP32 / Android yazılım hedefleri"},
    "docs": {"label": "Sürüm Kayıtları", "color": "#f472b6", "desc": "Tarihsel sürüm ve konu belgeleri (V03–V11 vb.)"},
    "other": {"label": "Diğer", "color": "#94a3b8", "desc": "Diğer belgeler"},
}

import datetime
MO = {m: i + 1 for i, m in enumerate("ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split())}
DPAT = re.compile(r'(?:(20\d\d)-(\d\d)-(\d\d))|(?:(\d{1,2})\s*(ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık)\s*(20\d\d))', re.I)
LO, HI = datetime.date(2026, 10, 1), datetime.date.today()

def find_dates(t):
    out = []
    for m in DPAT.finditer(t):
        try:
            if m.group(1): d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            else: d = datetime.date(int(m.group(6)), MO[m.group(5).lower()], int(m.group(4)))
        except ValueError:
            continue
        if LO <= d <= HI: out.append((m.start(), d))
    return out

# 1) per-document dates: project date written in the doc wins, else file mtime
doc_date = {}
for e in entries_data:
    raw = open(os.path.join(DST, e["rel"]), encoding="utf-8").read()
    mt = datetime.datetime.strptime(e["date"], "%Y-%m-%d %H:%M")
    ds = find_dates(raw[:1500])
    if ds and ds[0][1] != mt.date():
        e["date"] = ds[0][1].strftime("%Y-%m-%d") + " 12:00"
    doc_date[e["rel"]] = e["date"]

def strip_md(t):
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', t)
    t = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', t)
    return re.sub(r'[*`#]', '', t).strip()

def make_title(unit):
    t = strip_md(unit)
    t = re.sub(r'^-\s+', '', t)
    m = re.match(r'^(?:20\d\d-\d\d-\d\d|\d{1,2}\s*\w+\s*20\d\d)\s*[—:-]\s*(.+)$', t)
    if m: t = m.group(1)
    else:
        m = re.match(r'^(.{3,110}?)\s+—\s+(?:\d{1,2}\s*\w+\s*20\d\d|20\d\d-)', t)
        if m: t = m.group(1)
    t = re.split(r'(?<=[.:;])\s', t)[0].rstrip(':;.')
    return (t[:88] + '…') if len(t) > 90 else t

def split_units(text):
    units = []
    for para in re.split(r'\n\s*\n', text):
        lines = para.strip('\n').split('\n')
        if not para.strip(): continue
        cur = []
        for ln in lines:
            if ln.startswith('#') or ln.startswith('- '):
                if cur: units.append('\n'.join(cur)); cur = []
                units.append(ln)
            else:
                cur.append(ln)
        if cur: units.append('\n'.join(cur))
    return units

def build_log(rel):
    text = open(os.path.join(DST, rel), encoding="utf-8").read()
    entries = []
    for u in split_units(text):
        head = u.lstrip('#- ').strip()
        ds = find_dates(head[:200])
        day = ds[0][1].strftime("%Y-%m-%d") if ds else None
        if not day:
            m = re.search(r'\]\(([^)#]+\.md)\)', u)
            if m and m.group(1) in doc_date and not u.startswith('#'):
                day = doc_date[m.group(1)][:10]
        if day or not entries:
            entries.append({"day": day, "units": [u]})
        else:
            entries[-1]["units"].append(u)
    first = next((x["day"] for x in entries if x["day"]), doc_date[rel][:10])
    for x in entries:
        if not x["day"]: x["day"] = first
    return entries

SRC_LOGS = ["README.md", "docs/versions/V11.md"]
docs, store, logs = [], [], []
n = 0
for rel in SRC_LOGS:
    for x in build_log(rel):
        n += 1
        md = "\n\n".join(x["units"])
        title = make_title(x["units"][0])
        if len(x["units"]) == 1 and x["units"][0].startswith('#'):
            continue
        lid = f"log-{n}"
        logs.append({"id": lid, "rel": rel, "title": title or "(başlıksız)", "date": x["day"] + " 23:59", "cat": "log",
                     "svgs": [], "text": re.sub(r"\s+", " ", strip_md(md)).lower(), "src": 0, "_o": n})
        store.append(f'<div id="a-{lid}">{md_to_html(md)}</div>')

for e in entries_data:
    plain = re.sub(r"\s+", " ", re.sub(r"[#*`\[\]()!|]", " ", open(os.path.join(DST, e["rel"]), encoding="utf-8").read())).lower()
    docs.append({"id": e["id"], "rel": e["rel"], "title": e["title"], "date": e["date"],
                 "cat": e["cat"], "svgs": e["svgs"], "text": plain, "src": 1 if e["rel"] in SRC_LOGS else 0, "_o": 0})
    store.append(f'<div id="a-{e["id"]}">{e["html"]}</div>')

if unattached_svgs:
    docs.append({"id": "doc-unattached-svgs", "rel": "(çeşitli)", "title": "Diğer bağımsız SVG çizimleri",
                 "date": "2026-10-01 00:00", "cat": "hardware", "svgs": sorted(unattached_svgs), "text": "", "src": 0, "_o": 0})
    store.append('<div id="a-doc-unattached-svgs"><p>Bu çizimlerin yanında metin belgesi yok.</p></div>')

# newest day first; logs keep their source order inside a day, then documents by modification time
docs = logs + docs
docs.sort(key=lambda d: (d["date"][:10], 1 if d["cat"] == "log" else 0, "" if d["cat"] == "log" else d["date"][11:]), reverse=True)
# keep logs in source order within a day (reverse above flipped them)
from itertools import groupby
res = []
for _, g in groupby(docs, key=lambda d: d["date"][:10]):
    g = list(g)
    lg = sorted([d for d in g if d["cat"] == "log"], key=lambda d: d["_o"])
    res += lg + [d for d in g if d["cat"] != "log"]
docs = res
_log = {"label": "Günlük", "color": "#fb7185", "desc": "README ve V11 kayıtlarından ayrılmış, tarihli geliştirme günlüğü girdileri"}
cats = {"overview": cats["overview"], "log": _log, **{k: v for k, v in cats.items() if k != "overview"}}

total_svg = len(svg_files)
meta = json.dumps({"cats": cats, "docs": docs, "extraSvgs": 0}, ensure_ascii=False).replace("</", "<\\/")
tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
out = (tpl.replace("__NMD__", str(len(md_files))).replace("__NSVG__", str(total_svg))
          .replace("__META__", meta).replace("__ARTICLES__", "".join(store)))
open(os.path.join(DST, "index.html"), "w", encoding="utf-8").write(out)
print("index.html", len(out) // 1024, "KB")
