#!/usr/bin/env python3
# Compile the vault's projects/rust/*.md pages into data/wiki.json for offline in-app browsing.
# Output: {"pages":[{path,title,folder,tags,body}], "aliases":{name_lower: path}}
import os, re, json

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUST = os.path.dirname(APP)  # projects/rust

# Fix common mojibake from earlier double-encoding (safe targeted replacements).
MOJI = {
    "â€”": "—", "â€“": "–", "â€™": "’",
    "â€œ": "“", "â€": "”", "â€¦": "…",
    "â€¢": "•", "Ã—": "×", "â†’": "→",
    "ï»¿": "", "Â": "",
}
def clean(s):
    for a, b in MOJI.items():
        s = s.replace(a, b)
    return s

def parse_fm(text):
    tags, aliases = [], []
    body = text
    m = re.match(r'^﻿?---\r?\n(.*?)\r?\n---\r?\n?(.*)$', text, re.DOTALL)
    if m:
        fm, body = m.group(1), m.group(2)
        tm = re.search(r'tags:\s*\[([^\]]*)\]', fm)
        if tm:
            tags = [t.strip() for t in tm.group(1).split(',') if t.strip()]
        # aliases: block (list of "..." lines) or inline
        am = re.search(r'aliases:\s*\n((?:\s*-\s*.*\n?)+)', fm)
        if am:
            aliases = [re.sub(r'^["\']|["\']$', '', a.strip().lstrip('-').strip()) for a in am.group(1).strip().split('\n')]
    return tags, aliases, body.strip()

pages = []
alias_map = {}
for root, _, files in os.walk(RUST):
    if os.sep + "app" in root:  # skip the app itself
        continue
    for fn in files:
        if not fn.endswith(".md"):
            continue
        full = os.path.join(root, fn)
        rel = os.path.relpath(full, RUST).replace("\\", "/")
        folder = rel.split("/")[0] if "/" in rel else "root"
        raw = clean(open(full, encoding="utf-8", errors="ignore").read())
        tags, aliases, body = parse_fm(raw)
        h1 = re.search(r'^#\s+(.+)$', body, re.MULTILINE)
        title = clean(h1.group(1).strip()) if h1 else fn[:-3].replace("-", " ").title()
        slug = rel[:-3]  # path without .md, the page key
        pages.append({"path": slug, "title": title, "folder": folder, "tags": tags, "body": body})
        for name in [title] + aliases + [fn[:-3]]:
            alias_map.setdefault(name.lower(), slug)

pages.sort(key=lambda p: (p["folder"], p["title"].lower()))
out = {"pages": pages, "aliases": alias_map}
with open(os.path.join(APP, "data", "wiki.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

from collections import Counter
folders = Counter(p["folder"] for p in pages)
print(f"wiki pages: {len(pages)} | aliases: {len(alias_map)}")
print("folders:", dict(folders))
sz = os.path.getsize(os.path.join(APP, "data", "wiki.json"))
print(f"wiki.json: {sz//1024} KB")
