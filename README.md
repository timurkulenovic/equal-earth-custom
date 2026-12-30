# Equal Earth – Countries of the World

The map is generated from `input-map.jpg` (Equal Earth projection) by `code/stats_panels.py`, which adds stat cards around the map and redraws the source's own cards.

![Output map](output-map.jpg)

## Files

- `code/stats_panels.py` – builds `output-map.jpg`, `TABLES.md` and `cards.html`
- `tables.json` – all table data and sources
- `input-map.jpg` – source map
- `output-map.jpg` – rendered map with cards
- `TABLES.md` – every table as Markdown
- `cards.html` – every card as HTML

## Run

```bash
cd code && python3 stats_panels.py
```
