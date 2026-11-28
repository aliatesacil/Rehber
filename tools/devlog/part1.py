#!/usr/bin/env python3
import os
import re
import json
import html
import urllib.parse
from datetime import datetime

dst_root = DST

md_files = []
svg_files = []
svg_set = set()
png_set = set()

for dirpath, dirnames, filenames in os.walk(dst_root):
    for f in filenames:
        if f in ("DEVLOG.md", "index.html", "devlog.html", "build_devlog.py"):
            continue
        full_p = os.path.join(dirpath, f)
        rel = os.path.relpath(full_p, dst_root)
        mtime = os.path.getmtime(full_p)
        sz = os.path.getsize(full_p)
        if f.endswith(".md"):
            md_files.append({
                "rel": rel,
                "mtime": mtime,
                "date_str": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M"),
                "size": sz,
                "dir": os.path.dirname(rel)
            })
        elif f.endswith(".png"):
            png_set.add(rel)
        elif f.endswith(".svg"):
            svg_files.append({
                "rel": rel,
                "mtime": mtime,
                "date_str": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M"),
                "size": sz,
                "dir": os.path.dirname(rel)
            })
            svg_set.add(rel)

# Sort newest first, but keep root README.md at the very top, followed by docs/versions/V11.md..V03.md or by mtime
md_files.sort(key=lambda x: (0 if x["rel"] == "README.md" else 1, -x["mtime"], x["rel"]))
svg_files.sort(key=lambda x: (-x["mtime"], x["rel"]))

# Associate each SVG with the closest parent directory that has a README.md / .md file
md_by_dir = {}
for m in md_files:
    md_by_dir.setdefault(m["dir"], []).append(m["rel"])

svgs_for_md = {m["rel"]: [] for m in md_files}
unattached_svgs = []

for s in svg_files:
    s_dir = s["dir"]
    curr = s_dir
    matched_md = None
    while True:
        if curr in md_by_dir and curr != "":
            # Prefer README.md in that dir if present
            candidates = md_by_dir[curr]
            readme_cand = [c for c in candidates if os.path.basename(c).lower() == "readme.md"]
            matched_md = readme_cand[0] if readme_cand else candidates[0]
            break
        if not curr or curr == ".":
            break
        curr = os.path.dirname(curr)
    if matched_md:
        svgs_for_md[matched_md].append(s["rel"])
    else:
        unattached_svgs.append(s["rel"])

def encode_rel_url(rel_path):
    parts = rel_path.split("/")
    return "/".join(urllib.parse.quote(p) for p in parts)

def resolve_rel_path(base_dir, target):
    if target.startswith(("http://", "https://", "#", "mailto:")):
        return target
    norm = os.path.normpath(os.path.join(base_dir, target)) if base_dir else os.path.normpath(target)
    return norm

def clean_markdown_text(md_text, base_dir):
    # Replace ![alt](target)
    def repl_img(match):
        alt = match.group(1)
        target = match.group(2).strip()
        resolved = resolve_rel_path(base_dir, target)
        if resolved.endswith(".png"):
            svg_cand = resolved[:-4] + ".svg"
            if svg_cand in svg_set:
                return f"![{alt}]({svg_cand})"
            elif resolved in png_set:
                return f"![{alt}]({resolved})"
            else:
                return f"*(Görsel: {alt or os.path.basename(resolved)})*"
        elif resolved.endswith(".svg") and resolved in svg_set:
            return f"![{alt}]({resolved})"
        return f"*(Görsel: {alt or target})*"

    text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', repl_img, md_text)

    # Replace [label](target) - keep only links to .md or .svg or http, turn others (.zip, .kicad_pro, .scad, .json, .hex, .elf, .cpp) into plain text with code tag
    def repl_link(match):
        label = match.group(1)
        target = match.group(2).strip()
        if target.startswith(("http://", "https://")):
            return match.group(0)
        resolved = resolve_rel_path(base_dir, target)
        if resolved.endswith(".png"):
            svg_cand = resolved[:-4] + ".svg"
            if svg_cand in svg_set:
                return f"[{label}]({svg_cand})"
            if resolved in png_set:
                return f"[{label}]({resolved})"
        if resolved.endswith(".svg") and resolved in svg_set:
            return f"[{label}]({resolved})"
        if resolved.endswith(".md"):
            return f"[{label}]({resolved})"
        # Non-text/non-svg binary or CAD artifact: keep the text readable without broken link
        return f"**{label}** (`{os.path.basename(target)}`)"

    text = re.sub(r'(?<!!)\[([^\]]+)\]\(([^)]+)\)', repl_link, text)
    return text

def md_to_html(md_text):
    lines = md_text.splitlines()
    out = []
    in_code = False
    in_ul = False
    in_table = False

    def close_blocks():
        nonlocal in_ul, in_table
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_table:
            out.append("</tbody></table></div>")
            in_table = False

    def format_inline(s):
        # First extract inline images ![alt](url) and links [label](url) and `code`
        tokens = []
        def save_token(html_str):
            idx = len(tokens)
            tokens.append(html_str)
            return f"\x00TOK{idx}\x00"

        # Inline code
        s = re.sub(r'`([^`]+)`', lambda m: save_token(f"<code>{html.escape(m.group(1))}</code>"), s)

        # Inline SVG images
        def img_tok(m):
            alt = html.escape(m.group(1))
            url = m.group(2).strip()
            enc_url = encode_rel_url(url) if not url.startswith(("http://", "https://")) else url
            return save_token(
                f'<figure class="inline-svg-fig">'
                f'<a href="{enc_url}" target="_blank" class="svg-link" data-svg="{html.escape(url)}" data-title="{alt or html.escape(os.path.basename(url))}">'
                f'<img src="{enc_url}" alt="{alt}" loading="lazy" />'
                f'</a>'
                f'<figcaption>{alt or html.escape(os.path.basename(url))}</figcaption>'
                f'</figure>'
            )
        s = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', img_tok, s)

        # Links
        def link_tok(m):
            label = html.escape(m.group(1))
            url = m.group(2).strip()
            if url.startswith(("http://", "https://")):
                return save_token(f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{label}</a>')
            elif url.endswith((".svg",".png")):
                enc_url = encode_rel_url(url)
                return save_token(f'<a href="{enc_url}" class="svg-inline-trigger" data-svg="{html.escape(url)}" data-title="{label}">{label} ({"SVG" if url.endswith(".svg") else "resim"})</a>')
            elif url.endswith(".md"):
                doc_id = "doc-" + re.sub(r'[^a-zA-Z0-9_-]', '-', url)
                return save_token(f'<a href="#{doc_id}" class="doc-jump-link" data-doc="{doc_id}">{label}</a>')
            else:
                return save_token(f'<span>{label}</span>')
        s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link_tok, s)

        s = html.escape(s)
        # Bold and italic
        s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', s)

        # Restore tokens
        for _ in range(4):                      # tokens can nest (a linked image whose alt text held code)
            for idx, tok_html in enumerate(tokens):
                s = s.replace(f"\x00TOK{idx}\x00", tok_html)
            if "\x00" not in s: break
        return re.sub(r"\x00TOK\d+\x00", "", s).replace("\x00", "")

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            close_blocks()
            if not in_code:
                in_code = True
                out.append("<pre><code>")
            else:
                in_code = False
                out.append("</code></pre>")
            i += 1
            continue
        if in_code:
            out.append(html.escape(line))
            i += 1
            continue

        stripped = line.strip()
        if not stripped:
            close_blocks()
            i += 1
            continue

        # Table detection
        if "|" in stripped and stripped.startswith("|") and stripped.endswith("|"):
            if not in_table:
                if in_ul:
                    out.append("</ul>")
                    in_ul = False
                # check if next line is separator
                if i + 1 < len(lines) and re.match(r'^\|[\s\-:|]+\|$', lines[i+1].strip()):
                    headers = [c.strip() for c in stripped.strip("|").split("|")]
                    out.append('<div class="table-wrap"><table><thead><tr>')
                    for h in headers:
                        out.append(f"<th>{format_inline(h)}</th>")
                    out.append("</tr></thead><tbody>")
                    in_table = True
                    i += 2
                    continue
            else:
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                out.append("<tr>")
                for c in cells:
                    out.append(f"<td>{format_inline(c)}</td>")
                out.append("</tr>")
                i += 1
                continue

        if in_table:
            out.append("</tbody></table></div>")
            in_table = False

        # Headings
        m_head = re.match(r'^(#{1,6})\s+(.*)$', stripped)
        if m_head:
            close_blocks()
            level = min(len(m_head.group(1)) + 1, 6)
            out.append(f"<h{level}>{format_inline(m_head.group(2))}</h{level}>")
            i += 1
            continue

        # Unordered list
        m_ul = re.match(r'^[-*]\s+(.*)$', stripped)
        if m_ul:
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{format_inline(m_ul.group(1))}</li>")
            i += 1
            continue

        # Numbered list
        m_ol = re.match(r'^\d+\.\s+(.*)$', stripped)
        if m_ol:
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{format_inline(m_ol.group(1))}</li>")
            i += 1
            continue

        close_blocks()
        out.append(f"<p>{format_inline(stripped)}</p>")
        i += 1

    close_blocks()
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)

# Categorize entries
def get_category(rel):
    if rel == "README.md":
        return "overview"
    if rel.startswith("docs/"):
        return "docs"
    if rel.startswith("mechanical/"):
        return "mechanical"
    if rel.startswith("firmware/") or rel.startswith("apps/android") or rel.startswith("services/ocr/"):
        return "firmware"
    if rel.startswith("hardware/"):
        return "hardware"
    return "other"

entries_data = []
master_md_lines = [
    "# REHBER — Birleştirilmiş Geliştirme Günlüğü (Devlog: Metinler ve SVG Çizimleri)",
    "",
    f"> Oluşturulma Tarihi: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Toplam Belge: **{len(md_files)}** | Toplam SVG Çizimi: **{len(svg_files)}**",
    "",
    "Bu dosya ve klasör proje metinlerini (`.md`), vektörel çizimleri (`.svg`) ve belgelerin gösterdiği önizleme resimlerini (`.png`) içerir.",
    "",
    "---",
    ""
]

for idx, m in enumerate(md_files):
    rel = m["rel"]
    full_p = os.path.join(dst_root, rel)
    with open(full_p, "r", encoding="utf-8", errors="replace") as f:
        raw_md = f.read()

    cleaned_md = clean_markdown_text(raw_md, m["dir"])

    # Also update the individual .md file in dst_root so it has clean SVG links too
    with open(full_p, "w", encoding="utf-8") as f:
        f.write(cleaned_md)

    # Extract title from first heading or filename
    title_match = re.search(r'^#\s+(.+)$', cleaned_md, flags=re.MULTILINE)
    title = title_match.group(1).strip() if title_match else rel

    attached_svgs = sorted(svgs_for_md.get(rel, []))
    doc_id = "doc-" + re.sub(r'[^a-zA-Z0-9_-]', '-', rel)
    cat = get_category(rel)

    # Append to master DEVLOG.md
    master_md_lines.append(f"## [{idx+1}] {title}")
    master_md_lines.append(f"**Kaynak:** `{rel}` | **Tarih:** `{m['date_str']}` | **Kategori:** `{cat}`")
    master_md_lines.append("")
    master_md_lines.append(cleaned_md)
    master_md_lines.append("")
    if attached_svgs:
        master_md_lines.append(f"### İlgili SVG Çizimleri ({len(attached_svgs)} adet)")
        master_md_lines.append("")
        for s_rel in attached_svgs:
            s_name = os.path.basename(s_rel)
            master_md_lines.append(f"#### {s_name} (`{s_rel}`)")
            master_md_lines.append(f"![{s_name}]({encode_rel_url(s_rel)})")
            master_md_lines.append("")
    master_md_lines.append("---")
    master_md_lines.append("")

    html_body = md_to_html(cleaned_md)
    entries_data.append({
        "id": doc_id,
        "index": idx + 1,
        "rel": rel,
        "title": title,
        "date": m["date_str"],
        "cat": cat,
        "html": html_body,
        "svgs": attached_svgs
    })

if unattached_svgs:
    master_md_lines.append("## Ek SVG Çizimleri (Doğrudan Klasör Eşleşmesi Olmayanlar)")
    master_md_lines.append("")
    for s_rel in sorted(unattached_svgs):
        s_name = os.path.basename(s_rel)
        master_md_lines.append(f"### {s_name} (`{s_rel}`)")
        master_md_lines.append(f"![{s_name}]({encode_rel_url(s_rel)})")
        master_md_lines.append("")

with open(os.path.join(dst_root, "DEVLOG.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(master_md_lines))

print("DEVLOG.md written successfully.")

