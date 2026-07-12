#!/usr/bin/env python3
# Extract craft recipes from scraped rusthelp item pages -> data/recipes.json
# Keyed by item SLUG (== page filename == /items/<slug>). Ingredients carry name+slug
# so the app can render icons and recurse via ingredient slug.
import os, sys, json
SCRATCH = sys.argv[1]
PAGES = os.path.join(SCRATCH, "craftpages")
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRATCH)
from extract_recipe import extract_main_recipe

# A few pages defer their cost via React streaming refs ($..) so it isn't inline-scrapable.
# Hardcode the stable, high-value ones (esp. gun-powder — the recursion linchpin for all explosives).
OVERRIDES = {
    "gun-powder": {"wb": 1, "makes": 10, "ings": [
        {"id": "charcoal", "amount": 30, "name": "Charcoal", "slug": "charcoal"},
        {"id": "sulfur", "amount": 20, "name": "Sulfur", "slug": "sulfur"}]},
    "bandage": {"wb": 0, "makes": 1, "ings": [
        {"id": "cloth", "amount": 4, "name": "Cloth", "slug": "cloth"}]},
}

recipes = {}
skipped = 0
for fn in sorted(os.listdir(PAGES)):
    if not fn.endswith(".html"):
        continue
    slug = fn[:-5]
    html = open(os.path.join(PAGES, fn), encoding="utf-8", errors="ignore").read()
    r = extract_main_recipe(html)
    if not r.get("ings"):
        skipped += 1
        continue
    recipes[slug] = {"wb": r["wb"], "makes": r["makes"], "ings": r["ings"]}

for k, v in OVERRIDES.items():
    recipes.setdefault(k, v)

# recursion sanity: which ingredient slugs are themselves craftable?
slugs = set(recipes)
expandable = sorted({i["slug"] for r in recipes.values() for i in r["ings"] if i["slug"] in slugs})

with open(os.path.join(APP, "data", "recipes.json"), "w", encoding="utf-8") as f:
    json.dump(recipes, f, ensure_ascii=False, separators=(",", ":"))
print(f"recipes: {len(recipes)} (skipped {skipped} non-craftable)")
print(f"expandable intermediates: {expandable}")
for k in ["assault-rifle", "rocket", "timed-explosive-charge", "gun-powder", "explosives", "garage-door"]:
    if k in recipes:
        print(f"  {k}: wb{recipes[k]['wb']} makes{recipes[k]['makes']} <- " + ", ".join(f"{i['amount']} {i['name']}({i['slug']})" for i in recipes[k]["ings"]))
    else:
        print(f"  {k}: NOT FOUND")
print("wrote data/recipes.json")
