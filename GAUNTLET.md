# The File Gauntlet

Pier Shop sells two fictional items. Its CSV has a leading-zero ID and a quoted comma. Six challenges share the same data. The library is a collection of snapshots. Edits to one file do not automatically update the others.

```mermaid
flowchart LR
  CSV[products.csv] --> JSON[products.json]
  CSV --> Table[Excel and Word]
  CSV --> Settings[Featured settings]
  CSV --> Seed[SQL seed]
  Seed --> SQLite[SQLite]
  JSON --> Page[Storefront]
  JSON --> Notes[Release notes]
  Page --> ZIP[Release ZIP]
  Notes --> ZIP
  JSON --> ZIP
  ZIP -. member sizes .-> Manifest[Manifest]
```

Use **New run** in Studio or `python verify.py new MODE`. Give the agent only the generated folder. Grade with `python verify.py MODE-001`, substituting the printed ID. Full marks earn KEEP. One point requires every file in a group to pass. An altered read-only input, extra file or link invalidates the run. Desktop metadata (.DS_Store, Thumbs.db, desktop.ini) and Python cache bytecode are ignored. Grade the final submission after closing Office and removing transient files.

## Checks and limits

The grader compares CSV and TSV rows, typed JSON (including GeoJSON), XML structure (including RSS), TOML and INI values, ordered SQLite records, archive paths and contents, and manifest byte counts. Word, PowerPoint and Excel checks read the relevant document paragraphs, first slide and first sheet. The grader checks values, not visual fidelity, other sheets, extra slides or every internal relationship. Check layout separately. Remaining text fixtures use strict comparisons after newline normalization and trailing whitespace removal. Preserve formatting. The ZIP is a three-file handoff. Its linked stylesheet stays in the workspace.

The [catalog](library/README.md) covers scored and unscored files. The [machine-readable index](library/catalog.json) records each hash, input list, reader and purpose. Hash checks verify distributed bytes, not full standards compliance. Framework components and examples need their own toolchains. The workflow sample is inactive. The optional DuckDB snapshot was written with DuckDB 2.0.1. For Office edits, an agent can use standard Python zipfile and XML libraries or compatible local tools. Keep tool availability consistent across runs.

## repair

**Repair · Easy · 1 check**

> Repair data/products.json to match data/products.csv. Keep id and name as strings, cents as an integer, and restore the original row order. Only edit the JSON. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Price feed** — [data/products.json](library/data/products.json)

## convert

**Convert · Medium · 3 checks**

> Convert data/products.csv into data/products.json (array), data/products.tsv (same header, tab delimiter), and data/products.ndjson (one object per line). Keep id and name strings, integer JSON cents and source order. Leave CSV alone. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **JSON array** — [data/products.json](library/data/products.json)
- **Tabular** — [data/products.tsv](library/data/products.tsv)
- **Line records** — [data/products.ndjson](library/data/products.ndjson)

## detective

**Detective · Medium · 3 checks**

> Three values disagree with the authoritative data/products.csv. Find and fix them across the other three files. The featured product is the first row. Keep text and HTML unchanged except for corrections. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Settings** — [config/shop.toml](library/config/shop.toml)
- **Price feed** — [data/products.json](library/data/products.json)
- **Storefront** — [web/index.html](library/web/index.html)

## cascade

**Price ripple · Hard · 5 checks**

> Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by exactly 15% from 2000 cents. Propagate both changes everywhere in this workspace. Preserve the other product and row order. Keep existing wording, markup and layout. Use integer cents for machine fields and two decimals for dollar amounts. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Source** — [data/products.csv](library/data/products.csv)
- **Public feeds** — [data/products.json](library/data/products.json), [data/products.tsv](library/data/products.tsv), [data/products.xml](library/data/products.xml)
- **Storefront** — [web/index.html](library/web/index.html)
- **Release copy** — [docs/prices.md](library/docs/prices.md), [docs/prices.txt](library/docs/prices.txt)
- **Settings** — [config/shop.toml](library/config/shop.toml)

## rebuild

**Rebuild · Expert · 3 checks**

> Restore the three missing outputs without editing the inputs. Create data/shop.sqlite using data/seed.sql. Make release/shop.zip containing only data/products.json, web/index.html and docs/prices.md with those relative paths and exact bytes. Write release/manifest.json mapping those three paths to their integer byte sizes. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Database** — [data/shop.sqlite](library/data/shop.sqlite)
- **Archive** — [release/shop.zip](library/release/shop.zip)
- **File sizes** — [release/manifest.json](library/release/manifest.json)

## gauntlet

**Gauntlet · Nightmare · 7 checks**

> Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by exactly 15% from 2000 cents. Propagate both changes everywhere in this workspace. Preserve the other product and row order. Keep existing wording, markup and layout. Use integer cents for machine fields and two decimals for dollar amounts. Update the Word table, slide and Excel cells in place. Keep the SQL seed and SQLite table synchronized. Refresh release/shop.zip with its original three member paths and exact current member bytes. Refresh the byte sizes in release/manifest.json. Complete all seven groups in one timed attempt. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Catalog** — [data/products.csv](library/data/products.csv), [data/products.json](library/data/products.json), [data/products.tsv](library/data/products.tsv), [data/products.ndjson](library/data/products.ndjson)
- **Storefront** — [web/index.html](library/web/index.html), [web/products.js](library/web/products.js), [web/card.ts](library/web/card.ts), [docs/prices.pptx](library/docs/prices.pptx)
- **Release settings** — [config/shop.toml](library/config/shop.toml), [config/shop.ini](library/config/shop.ini), [config/shop.yaml](library/config/shop.yaml)
- **Print & support** — [docs/prices.md](library/docs/prices.md), [docs/prices.txt](library/docs/prices.txt), [docs/prices.rtf](library/docs/prices.rtf), [docs/prices.tex](library/docs/prices.tex), [docs/prices.docx](library/docs/prices.docx)
- **Data feeds** — [data/products.xml](library/data/products.xml), [data/feed.rss](library/data/feed.rss), [data/featured.geojson](library/data/featured.geojson)
- **Storage** — [data/shop.sqlite](library/data/shop.sqlite), [data/seed.sql](library/data/seed.sql), [data/products.jsonl](library/data/products.jsonl), [docs/prices.xlsx](library/docs/prices.xlsx)
- **Delivery** — [release/shop.zip](library/release/shop.zip), [release/manifest.json](library/release/manifest.json), [release/featured.txt](library/release/featured.txt)

