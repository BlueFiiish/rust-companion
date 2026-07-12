#!/usr/bin/env python3
# Build items.json for the Rust Companion PWA.
# Primary source: rusthelp item-list HTML (curated ~1063 items).
#   Each table row yields: display name, /items slug, real in-game shortname,
#   real in-game description, and the thumbnail image id.
# Enrichment: SzyMig/Rust-item-list-JSON (category, rarity) merged by normalized name.
# Output: data/items.json + (scratch) image_ids.txt for the downloader.
import json, re, os, sys, html

SCRATCH = sys.argv[1] if len(sys.argv) > 1 else "."
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

doc = open(os.path.join(SCRATCH, "itemlist.html"), encoding="utf-8").read()
rows = doc.split("<tr")

name_re = re.compile(r'href="/items/([a-z0-9-]+)"><h3>([^<]*)</h3></a><p[^>]*>([^<]*)</p>')
img_re = re.compile(r'thumbnails%2F([a-z0-9._-]+)\.webp')
short_re = re.compile(r'text-nowrap">([a-z0-9._]+)<button')


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


items = {}
for r in rows:
    nm = name_re.search(r)
    if not nm:
        continue
    slug = nm.group(1)
    if slug in items:
        continue
    name = html.unescape(nm.group(2)).strip()
    desc = html.unescape(nm.group(3)).strip()
    im = img_re.search(r)
    sh = short_re.search(r)
    img_id = im.group(1) if im else slug
    shortname = sh.group(1) if sh else img_id.replace("-", ".")
    items[slug] = {
        "slug": slug,
        "name": name,
        "shortname": shortname,
        "description": desc,
        "image": f"img/items/{img_id}.webp",
        "image_id": img_id,
    }

print(f"parsed {len(items)} items from rusthelp HTML")

# --- enrich with SzyMig category + rarity ---
try:
    szymig = json.load(open(os.path.join(SCRATCH, "szymig.json"), encoding="utf-8"))
except FileNotFoundError:
    szymig = []
sz_by_name = {}
sz_by_short = {}
for x in szymig:
    sz_by_name.setdefault(norm(x.get("Name", "")), x)

merged = 0
for it in items.values():
    sz = sz_by_name.get(norm(it["name"]))
    if sz:
        merged += 1
        it["category"] = sz.get("Category", "Misc")
        it["rarity"] = sz.get("rarity", "None")
        it["itemid"] = sz.get("itemid")
        it["stackable"] = sz.get("stackable", 1)
    else:
        it["category"] = "Misc"
        it["rarity"] = "None"

print(f"enriched category/rarity for {merged}/{len(items)} items")

out = sorted(items.values(), key=lambda x: (x["category"], x["name"].lower()))
os.makedirs(os.path.join(APP, "data"), exist_ok=True)
with open(os.path.join(APP, "data", "items.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

from collections import Counter
cats = Counter(x["category"] for x in out)
print("categories:")
for k, v in cats.most_common():
    print(f"  {v:4} {k}")
no_desc = sum(1 for x in out if not x["description"])
print(f"items without description: {no_desc}")
print(f"wrote data/items.json ({len(out)} items)")

with open(os.path.join(SCRATCH, "image_ids.txt"), "w") as f:
    for it in out:
        f.write(it["image_id"] + "\n")
print("wrote image_ids.txt")
