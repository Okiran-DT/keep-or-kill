# The File Gauntlet

Pier Shop sells two fictional items. Its CSV has a leading-zero ID and a quoted comma. Fourteen challenges use the library, including a recovery task shared with Tide. The library is a collection of snapshots. Edits to one file do not automatically update the others.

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

The [catalog](library/README.md) covers inputs and grading targets. The [machine-readable index](library/catalog.json) records each hash, input list, reader and purpose. Hash checks verify distributed bytes, not full standards compliance. Framework components and examples need their own toolchains. The workflow sample is inactive. The optional DuckDB snapshot was written with DuckDB 2.0.1. For Office edits, an agent can use standard Python zipfile and XML libraries or compatible local tools. Keep tool availability consistent across runs.

## recover

**Backup recovery · Medium · 6 checks**

> Recover all 28 lost files from the anonymous .bin files in backup/. Match their SHA-256 hashes to manifest.json and restore each path relative to this folder, byte for byte. Keep the backup and manifest unchanged. Do not execute the recovered files. Work only in this folder. Preserve unrelated values, paths and file formats. Remove temporary files before grading.

- **Build files** — [code/Cargo.toml](library/code/Cargo.toml), [code/Makefile](library/code/Makefile), [code/go.mod](library/code/go.mod), [code/pyproject.toml](library/code/pyproject.toml), [code/requirements.txt](library/code/requirements.txt)
- **Deployment** — [ops/Dockerfile](library/ops/Dockerfile), [ops/check.yml](library/ops/check.yml), [ops/compose.yaml](library/ops/compose.yaml)
- **Web components** — [web/Card.jsx](library/web/Card.jsx), [web/Card.svelte](library/web/Card.svelte), [web/Card.tsx](library/web/Card.tsx), [web/Card.vue](library/web/Card.vue), [web/package.json](library/web/package.json), [web/style.scss](library/web/style.scss)
- **Binary assets** — [docs/prices.pdf](library/docs/prices.pdf), [docs/prices.xls](library/docs/prices.xls), [images/pier.avif](library/images/pier.avif), [model/flag.fbx](library/model/flag.fbx), [model/flag.glb](library/model/flag.glb), [release/shop.7z](library/release/shop.7z)
- **Tide release** — [samples/config/example.env](samples/config/example.env), [samples/config/release.yaml](samples/config/release.yaml), [samples/data/takes.ndjson](samples/data/takes.ndjson), [samples/docs/notes.md](samples/docs/notes.md), [samples/docs/notes.rtf](samples/docs/notes.rtf)
- **Tide media** — [samples/images/cover.jpg](samples/images/cover.jpg), [samples/images/mark.svg](samples/images/mark.svg), [samples/media/ident.mp3](samples/media/ident.mp3)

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

## polyglot

**Polyglot price · Hard · 4 checks**

> Raise the featured price from 2000 cents by exactly 15% (to 2300 cents) across all 13 language snippets, code/prices.ipynb, and ops/price.tf. Preserve each file's language syntax, formatting, and output precision. Leave config/shop.toml unchanged. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Systems** — [code/price.c](library/code/price.c), [code/price.cpp](library/code/price.cpp), [code/main.rs](library/code/main.rs), [code/price.go](library/code/price.go)
- **JVM & .NET** — [code/Price.java](library/code/Price.java), [code/Price.cs](library/code/Price.cs), [code/price.kt](library/code/price.kt), [code/price.swift](library/code/price.swift)
- **Scripting** — [code/price.py](library/code/price.py), [code/price.rb](library/code/price.rb), [code/price.php](library/code/price.php), [code/price.sh](library/code/price.sh), [code/price.ps1](library/code/price.ps1)
- **Notebook & IaC** — [code/prices.ipynb](library/code/prices.ipynb), [ops/price.tf](library/ops/price.tf)

## archives

**Archive & mirror · Medium · 4 checks**

> Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by exactly 15% from 2000 cents. Propagate both changes everywhere in this workspace. Preserve the other product and row order. Keep existing wording, markup and layout. Use integer cents for machine fields and two decimals for dollar amounts. Regenerate release/products.csv.gz, release/products.csv.bz2, and release/products.csv.xz from the updated CSV, and rebuild release/shop.tar containing only data/products.json with exact current bytes. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Catalog source** — [data/products.csv](library/data/products.csv), [data/products.json](library/data/products.json)
- **Gzip & Bzip2** — [release/products.csv.gz](library/release/products.csv.gz), [release/products.csv.bz2](library/release/products.csv.bz2)
- **XZ stream** — [release/products.csv.xz](library/release/products.csv.xz)
- **Tar archive** — [release/shop.tar](library/release/shop.tar)

## documents

**Open docs & ebook · Hard · 5 checks**

> Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by 15% (2000 to 2300 cents, $20.00 to $23.00) inside docs/prices.odt, docs/prices.ods (both cell text and office:value), docs/prices.odp, and docs/prices.epub. Rebrand Pier Shop to Beacon Pier in events/launch.ics (SUMMARY only) and events/shop.vcf (FN only), and change the circle fill in images/mark.svg from #ff905e to #e0914c. Leave data/products.csv unchanged. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **OpenDocument text** — [docs/prices.odt](library/docs/prices.odt)
- **OpenDocument sheet** — [docs/prices.ods](library/docs/prices.ods)
- **OpenDocument slide** — [docs/prices.odp](library/docs/prices.odp)
- **EPUB booklet** — [docs/prices.epub](library/docs/prices.epub)
- **Events & brand** — [events/launch.ics](library/events/launch.ics), [events/shop.vcf](library/events/shop.vcf), [images/mark.svg](library/images/mark.svg)

## meshes

**3D & captions · Medium · 4 checks**

> Scale the flag triangle 2x in X and Y — moving (1,0,0) to (2,0,0) and (0,1,0) to (0,2,0) — across model/flag.obj, flag.off, flag.ply, flag.stl, and model/flag.gltf (updating both the base64 float32 buffer and accessors[0].max to [2, 2, 0]). In video/shop.srt and video/shop.vtt, rename [Low chime] to [Harbor bell] and [High chime] to [Beacon bell]. Set CURRENCY=CAD in config/shop.env and "featured": "02" in config/shop.jsonc while keeping the comment. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **ASCII meshes** — [model/flag.obj](library/model/flag.obj), [model/flag.off](library/model/flag.off), [model/flag.ply](library/model/flag.ply), [model/flag.stl](library/model/flag.stl)
- **glTF asset** — [model/flag.gltf](library/model/flag.gltf)
- **Captions** — [video/shop.srt](library/video/shop.srt), [video/shop.vtt](library/video/shop.vtt)
- **Config** — [config/shop.env](library/config/shop.env), [config/shop.jsonc](library/config/shop.jsonc)

## megagauntlet

**Full Pier Shop · Nightmare+ · 10 checks**

> Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by exactly 15% from 2000 cents. Propagate both changes everywhere in this workspace. Preserve the other product and row order. Keep existing wording, markup and layout. Use integer cents for machine fields and two decimals for dollar amounts. Update every Office file (docx, pptx, xlsx), OpenDocument file (odt, ods, odp), EPUB booklet, SQL seed and SQLite database, ZIP/manifest/gzip/bzip2/xz/tar archives, all 13 language snippets, code/prices.ipynb, and ops/price.tf in one timed attempt. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Catalog** — [data/products.csv](library/data/products.csv), [data/products.json](library/data/products.json), [data/products.tsv](library/data/products.tsv), [data/products.ndjson](library/data/products.ndjson)
- **Storefront** — [web/index.html](library/web/index.html), [web/products.js](library/web/products.js), [web/card.ts](library/web/card.ts), [docs/prices.pptx](library/docs/prices.pptx)
- **Settings** — [config/shop.toml](library/config/shop.toml), [config/shop.ini](library/config/shop.ini), [config/shop.yaml](library/config/shop.yaml)
- **Office & print** — [docs/prices.md](library/docs/prices.md), [docs/prices.txt](library/docs/prices.txt), [docs/prices.rtf](library/docs/prices.rtf), [docs/prices.tex](library/docs/prices.tex), [docs/prices.docx](library/docs/prices.docx)
- **OpenDocs & EPUB** — [docs/prices.odt](library/docs/prices.odt), [docs/prices.ods](library/docs/prices.ods), [docs/prices.odp](library/docs/prices.odp), [docs/prices.epub](library/docs/prices.epub)
- **Data feeds** — [data/products.xml](library/data/products.xml), [data/feed.rss](library/data/feed.rss), [data/featured.geojson](library/data/featured.geojson)
- **Storage** — [data/shop.sqlite](library/data/shop.sqlite), [data/seed.sql](library/data/seed.sql), [data/products.jsonl](library/data/products.jsonl), [docs/prices.xlsx](library/docs/prices.xlsx)
- **Archives** — [release/shop.zip](library/release/shop.zip), [release/manifest.json](library/release/manifest.json), [release/featured.txt](library/release/featured.txt), [release/products.csv.gz](library/release/products.csv.gz), [release/products.csv.bz2](library/release/products.csv.bz2), [release/products.csv.xz](library/release/products.csv.xz), [release/shop.tar](library/release/shop.tar)
- **Systems & JVM** — [code/price.c](library/code/price.c), [code/price.cpp](library/code/price.cpp), [code/main.rs](library/code/main.rs), [code/price.go](library/code/price.go), [code/Price.java](library/code/Price.java), [code/Price.cs](library/code/Price.cs), [code/price.kt](library/code/price.kt), [code/price.swift](library/code/price.swift)
- **Scripting & IaC** — [code/price.py](library/code/price.py), [code/price.rb](library/code/price.rb), [code/price.php](library/code/price.php), [code/price.sh](library/code/price.sh), [code/price.ps1](library/code/price.ps1), [code/prices.ipynb](library/code/prices.ipynb), [ops/price.tf](library/ops/price.tf)

## analytics

**Columnar & DuckDB · Expert · 3 checks**

> Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by 15% (2000 to 2300 cents) in data/products.parquet, data/products.feather, and data/shop.duckdb. Preserve string id/name, integer cents, and row order. Do not modify data/products.csv or code/inspect_data.py. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Parquet** — [data/products.parquet](library/data/products.parquet)
- **Feather** — [data/products.feather](library/data/products.feather)
- **DuckDB** — [data/shop.duckdb](library/data/shop.duckdb)

## media_pack

**Media transcode · Expert · 4 checks**

> Generate all missing image, audio, and video deliverables from the three read-only masters (images/pier.png, audio/shop.wav, video/shop.mp4). Create 640x360 jpg/webp/gif/bmp/tiff and 128x128 ico in images/, plus 160x90 pbm (1-bit), pgm (grayscale), ppm, pcx, and tga thumbnails. Encode audio/shop.{mp3,flac,aac,m4a,ogg,aiff,au} from audio/shop.wav and video/shop.{webm,mkv,mov,avi} (640x360 with audio) from video/shop.mp4. Work only in this folder. Preserve unrelated values, paths and file formats. Use UTF-8 and LF endings. Remove temporary files before grading.

- **Web images** — [images/pier.jpg](library/images/pier.jpg), [images/pier.webp](library/images/pier.webp), [images/pier.gif](library/images/pier.gif), [images/pier.ico](library/images/pier.ico), [images/pier.bmp](library/images/pier.bmp), [images/pier.tiff](library/images/pier.tiff)
- **Thumbnails** — [images/pier.pbm](library/images/pier.pbm), [images/pier.pgm](library/images/pier.pgm), [images/pier.ppm](library/images/pier.ppm), [images/pier.pcx](library/images/pier.pcx), [images/pier.tga](library/images/pier.tga)
- **Audio formats** — [audio/shop.mp3](library/audio/shop.mp3), [audio/shop.flac](library/audio/shop.flac), [audio/shop.aac](library/audio/shop.aac), [audio/shop.m4a](library/audio/shop.m4a), [audio/shop.ogg](library/audio/shop.ogg), [audio/shop.aiff](library/audio/shop.aiff), [audio/shop.au](library/audio/shop.au)
- **Video containers** — [video/shop.webm](library/video/shop.webm), [video/shop.mkv](library/video/shop.mkv), [video/shop.mov](library/video/shop.mov), [video/shop.avi](library/video/shop.avi)
