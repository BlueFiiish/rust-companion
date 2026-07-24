#!/usr/bin/env python3
# Extract the MAIN craft recipe from a rusthelp.com item page (React-streamed HTML).
# Recreated 2026-07-24 (the original lived in a scratch dir and was lost).
#
# The page embeds escaped JSON like:
#   "hasCraftInfo":true,"craftInfo":{..., "minimumWorkbenchLevelRequired":3,
#     "receivesAmount":1, "cost":[{"itemId":"rifle-body",
#       "itemLink":{"id":"rifle-body","displayName":"Rifle Body","url":"/items/rifle-body"},
#       "amount":1}, ...], "techTreeLink":"3-rifle-ak"}, ...
# The MAIN item's cost entries carry a populated itemLink (displayName + url);
# nested craftInfo blocks (usedInCraftingRecipes) have itemLink:null - that is the
# discriminator. A few pages defer cost via streaming refs ($..) and are not
# inline-scrapable; build_recipes.py hardcodes OVERRIDES for those.
#
# Public API (used by build_recipes.py):
#   extract_main_recipe(html) -> {"wb": int, "makes": int, "ings": [
#       {"id": str, "amount": num, "name": str, "slug": str}, ...]}
#   (empty "ings" when no recipe was found)
import json


def _match_object(s, start):
    """Bracket-match a JSON object starting at s[start] == '{'; returns end index (exclusive)."""
    depth = 0
    in_str = False
    esc = False
    i = start
    while i < len(s):
        c = s[i]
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
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    return -1


def extract_main_recipe(html):
    u = html.replace('\\"', '"')  # unescape the streamed JSON quotes
    empty = {"wb": 0, "makes": 1, "ings": []}
    best = None
    pos = 0
    needle = '"craftInfo":{'
    while True:
        hit = u.find(needle, pos)
        if hit < 0:
            break
        obj_start = hit + len(needle) - 1
        obj_end = _match_object(u, obj_start)
        pos = hit + len(needle)
        if obj_end < 0:
            continue
        try:
            info = json.loads(u[obj_start:obj_end])
        except (ValueError, json.JSONDecodeError):
            continue
        cost = info.get("cost")
        if not isinstance(cost, list) or not cost:
            continue
        # main recipe = every cost entry has a populated itemLink
        if not all(isinstance(c, dict) and isinstance(c.get("itemLink"), dict) for c in cost):
            continue
        ings = []
        for c in cost:
            link = c["itemLink"]
            slug = (link.get("url") or "").replace("/items/", "") or c.get("itemId", "")
            ings.append({
                "id": c.get("itemId", slug),
                "amount": c.get("amount", 0),
                "name": link.get("displayName", slug),
                "slug": slug,
            })
        cand = {
            "wb": info.get("minimumWorkbenchLevelRequired", 0) or 0,
            "makes": info.get("receivesAmount", 1) or 1,
            "ings": ings,
        }
        if best is None:
            best = cand
    return best or empty


if __name__ == "__main__":
    import sys
    for path in sys.argv[1:]:
        doc = open(path, encoding="utf-8", errors="ignore").read()
        r = extract_main_recipe(doc)
        print(path, "->", json.dumps(r))
