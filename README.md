# Rust Companion

A fast, offline-capable **Rust** (the survival game) field companion — installable on your phone.

- **Items** — searchable database of 1,000+ items with icons, descriptions, shortnames, categories.
- **Raid** — how much boom & raw sulfur to break any wall / door / deployable, cheapest option highlighted, plus Bradley.
- **Recycle** — what every component yields (monument vs safe-zone).
- **Farm** — plant-genetics **god-clone helper**: type your candidate genes, predict the crossbreed, lock in a god seed.
- **Guides** — explosives craft chains, fishing, electricity.

Current to the **Common Ground** update (July 2026).

## Run locally
Any static server, e.g.:
```
python -m http.server 8099
```
then open http://127.0.0.1:8099/

## Rebuild the item data
```
python tools/build_items.py <scratch-with-itemlist.html+szymig.json>
powershell -File tools/download_images.ps1 -IdsFile <scratch>/image_ids.txt -OutDir img/items
python tools/make_icons.py
```

## Credits
Item data & icons via [rusthelp.com](https://rusthelp.com); item list cross-referenced with the [SzyMig Rust item JSON](https://github.com/SzyMig/Rust-item-list-JSON). Raid / recycle / genetics numbers from the Fiiiish Island vault (cross-checked vs rusthelp). A personal, non-commercial fan project. Not affiliated with Facepunch Studios.
