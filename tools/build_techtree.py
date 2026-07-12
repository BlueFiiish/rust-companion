#!/usr/bin/env python3
# Extract the exact in-game tech tree (WB1/WB2/WB3) from the rusthelp techtree page's
# embedded JSON. Each node: id, name, slug, desc, inputs(prereqs), outputs, x, y, cost, totalCost.
# Output: data/techtree.json  (positions are the real in-game layout coords)
import json, re, os, sys

SCRATCH = sys.argv[1]
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
doc = open(os.path.join(SCRATCH, "tt.html"), encoding="utf-8").read()
u = doc.replace('\\"', '"')  # unescape embedded JSON quotes

# Locate the tech-tree data array: "data":[{"itemId":"workbench1"...
start = u.find('"data":[{"itemId":"workbench1"')
assert start > 0, "workbench1 data array not found"
arr_start = u.index('[', start)

# bracket-match to extract the full JSON array
depth = 0
i = arr_start
in_str = False
esc = False
while i < len(u):
    c = u[i]
    if in_str:
        if esc:
            esc = False
        elif c == '\\':
            esc = True
        elif c == '"':
            in_str = False
    else:
        if c == '"':
            in_str = True
        elif c == '[':
            depth += 1
        elif c == ']':
            depth -= 1
            if depth == 0:
                break
    i += 1
raw = u[arr_start:i + 1]
data = json.loads(raw)
print("workbench blocks:", [b.get("itemId") for b in data])

trees = []
WANT = {"workbench1": (1, "WB1"), "workbench2": (2, "WB2"), "workbench3": (3, "WB3"), "iotable": (4, "IO")}
for block in data:
    wb = block.get("itemId")
    if wb not in WANT:
        continue
    level, label = WANT[wb]
    nodes = []
    for n in block.get("nodes", []):
        link = n.get("itemLink") or {}
        nodes.append({
            "id": n["itemId"],
            "name": link.get("displayName", n["itemId"]),
            "slug": (link.get("url", "") or "").replace("/items/", ""),
            "desc": n.get("translatedDescription", ""),
            "inputs": n.get("inputs", []) or [],
            "outputs": n.get("outputs", []) or [],
            "x": n.get("positionX", 0),
            "y": n.get("positionY", 0),
            "cost": n.get("cost", 0),
            "total": n.get("totalCost", 0),
        })
    xs = [n["x"] for n in nodes]; ys = [n["y"] for n in nodes]
    trees.append({
        "level": level,
        "label": label,
        "name": (block.get("itemLink") or {}).get("displayName", wb),
        "minX": min(xs) if xs else 0, "maxX": max(xs) if xs else 0,
        "minY": min(ys) if ys else 0, "maxY": max(ys) if ys else 0,
        "count": len(nodes),
        "nodes": nodes,
    })
    print(f"  WB{level}: {len(nodes)} nodes, X[{min(xs)}-{max(xs)}] Y[{min(ys)}-{max(ys)}]")

# cross-check icon availability against the mirrored item images
imgdir = os.path.join(APP, "img", "items")
have = set(f[:-5] for f in os.listdir(imgdir) if f.endswith(".webp"))
missing = sorted({n["id"] for t in trees for n in t["nodes"] if n["id"] not in have})
print(f"\ntotal nodes: {sum(t['count'] for t in trees)}")
print(f"nodes missing a local icon ({len(missing)}):", missing[:30])

out = {"_source": "rusthelp.com/tools/techtree embedded data — real in-game node positions, costs, prereqs.", "trees": trees}
with open(os.path.join(APP, "data", "tech.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
# save missing ids so we can fetch their icons
open(os.path.join(SCRATCH, "tt_missing_icons.txt"), "w").write("\n".join(missing))
print("wrote data/tech.json")
