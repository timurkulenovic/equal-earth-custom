# Equal Earth – Countries of the World

The map is generated from `input/input-map.jpg` (Equal Earth projection) by `code/stats_panels.py`, which adds stat cards around the map.

[![Output map](output/output-map-small.jpg)](output/output-map.jpg)

Click the image for the full-size version (`output/output-map.jpg`).

## Folders

- `input/` – source map
- `output/` – rendered map (`output-map.jpg`) and its README preview (`output-map-small.jpg`)
- `tables/` – `tables.json` (all data and sources), `TABLES.md` (every table as Markdown), `cards.html` (every card as HTML)
- `code/` – `stats_panels.py`, the script that builds everything

## Run

```bash
cd code && python3 stats_panels.py
```
