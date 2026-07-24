# Rust Companion

A fast, offline-capable **Rust** (the survival game) field companion PWA — installable on any phone, no login, no build step, vanilla JS. Live at **https://bluefiiish.github.io/rust-companion/**.

## The six tabs

- **Items** — searchable database of 1,000+ items with icons, descriptions, shortnames, categories, rarity, stack size, pinnable favorites, and per-item craft cost (direct ingredients + recursive raw-material total, with workbench tier).
- **Tech** — the real in-game WB1/WB2/WB3 research trees (exact node layout, costs, prerequisites). Tap-to-research with per-wipe progress saved locally, research/inspect modes, scrap counters, and in-tree search.
- **Raid** — boom & raw sulfur to break any wall / door / deployable, cheapest option highlighted, Bradley methods, sulfur-per-explosive table, and a multi-target **raid planner** (running total of boom, sulfur, charcoal).
- **Recycle** — what every component and material yields, monument (+20%) vs safe-zone (−20%).
- **Farm** — plant-genetics **god-clone helper**: OCR screen-scan of your seeds straight from the Rust window (desktop browser), 3×3 planter crossbreed predictor, god-seed reachability check.
- **Wiki** — the full Fiiiish Island Rust knowledge base (~280 pages) compiled in for offline reading, with folders, full-text search, and working [[wikilinks]].

Offline-first: a service worker precaches the app shell + data JSON and caches item icons as browsed. Data JSON is fetched network-first so wipe-day updates land automatically.

## Run locally

Any static server, e.g.:

```
python -m http.server 8099
```

then open http://127.0.0.1:8099/

## Data rebuild pipeline (tools/)

All generated data lives in `data/` and icons in `img/items/`. Sources: rusthelp.com pages + the SzyMig item JSON + the Fiiiish Island vault.

| Step | Tool | Input | Output |
|------|------|-------|--------|
| Items | `build_items.py <scratch>` | `<scratch>/itemlist.html` (from rusthelp.com/tools/admin/item-list) + `<scratch>/szymig.json` (category/rarity enrichment) | `data/items.json`, `<scratch>/image_ids.txt` |
| Icons | `download_images.ps1 -IdsFile <scratch>/image_ids.txt -OutDir img/items` | image ids | `img/items/*.webp`. **Gotcha:** the rusthelp CDN is hotlink-protected — the script must send a `Referer: https://rusthelp.com/` header or every download 403s. |
| Tech tree | `build_techtree.py <scratch>` | `<scratch>/tt.html` (from rusthelp.com/tools/techtree) | `data/tech.json` + `<scratch>/tt_missing_icons.txt` |
| Craft pages | `download_craftpages.ps1 -SlugsFile <slugs.txt> -OutDir <scratch>/craftpages` | one slug per line (derive from items.json) | `<scratch>/craftpages/*.html` (resumable — good pages are skipped on re-run) |
| Recipes | `build_recipes.py <scratch>` | `<scratch>/craftpages/` (parsed by `tools/extract_recipe.py`; a few streaming-deferred pages are hardcoded as OVERRIDES) | `data/recipes.json` |
| Wiki | `build_wiki.py` | the vault's `projects/rust/**/*.md` | `data/wiki.json` |
| App icons | `make_icons.py` | `icons/icon.svg` | `icons/*.png` (only needed if the logo changes) |

Raid (`data/raid.json`) and recycle (`data/recycle.json`) numbers are hand-curated from the Fiiiish Island vault (cross-checked vs rusthelp) — edit them directly.

## One-command workflows

- **Monthly force-wipe refresh** (first Thursday of the month): `powershell -NoProfile -ExecutionPolicy Bypass -File tools/wipe-refresh.ps1` — re-downloads all sources, reruns the whole pipeline above in order with guards, then deploys. `-SkipDeploy` to rebuild without pushing.
- **Deploy**: `powershell -NoProfile -ExecutionPolicy Bypass -File tools/deploy.ps1` — finds/clones the public repo (BlueFiiish/rust-companion), mirrors this folder in, stamps the service-worker `VERSION` with a content hash (`rc-<hash8>`) so clients update, and commits/pushes with retries. Idempotent: no changes = no commit.

## Credits

Item data & icons via [rusthelp.com](https://rusthelp.com); item list cross-referenced with the [SzyMig Rust item JSON](https://github.com/SzyMig/Rust-item-list-JSON). Raid / recycle / genetics numbers and the wiki from the Fiiiish Island vault. A personal, non-commercial fan project. Not affiliated with Facepunch Studios.
