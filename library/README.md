# File Gauntlet · Pier Shop

111 fixtures. The inventory is fictional. Each row lists upstream inputs, including conceptual sources for static examples. No automatic synchronization is implied. The media share the original Tide artwork and tones. The 3D files are one-face import probes, not printable solids.

Run `python verify.py audit` from the repository root to validate every file against SHA-256 and check all dependency links. Use the reader column for format-level inspection. Language examples are independent snippets. Use individual files, not a mixed-language package build.

## Audio

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [audio/shop.aac](audio/shop.aac) | Playback copy of the two-second ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.aiff](audio/shop.aiff) | Uncompressed station ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.au](audio/shop.au) | Uncompressed station ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.flac](audio/shop.flac) | Playback copy of the two-second ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.m4a](audio/shop.m4a) | Playback copy of the two-second ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.mp3](audio/shop.mp3) | Playback copy of the two-second ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.ogg](audio/shop.ogg) | Playback copy of the two-second ident. | [shop.wav](audio/shop.wav) | FFmpeg |
| [audio/shop.wav](audio/shop.wav) | Two-note station ident shared with Tide. | Original | Audio player |

## Code

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [code/Cargo.toml](code/Cargo.toml) | Build or dependency entry for main.rs. | [main.rs](code/main.rs) | Cargo |
| [code/Makefile](code/Makefile) | Build or dependency entry for price.py. | [price.py](code/price.py) | GNU Make |
| [code/Price.cs](code/Price.cs) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | .NET |
| [code/Price.java](code/Price.java) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | JDK |
| [code/go.mod](code/go.mod) | Build or dependency entry for price.go. | [price.go](code/price.go) | Go |
| [code/inspect_data.py](code/inspect_data.py) | Compare columnar and SQL snapshots. | [products.parquet](data/products.parquet), [shop.duckdb](data/shop.duckdb) | Python + requirements.txt |
| [code/main.rs](code/main.rs) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | Rust |
| [code/price.c](code/price.c) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | C |
| [code/price.cpp](code/price.cpp) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | C++ |
| [code/price.go](code/price.go) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | Go |
| [code/price.kt](code/price.kt) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | Kotlin |
| [code/price.php](code/price.php) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | PHP |
| [code/price.ps1](code/price.ps1) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | PowerShell |
| [code/price.py](code/price.py) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | Python |
| [code/price.rb](code/price.rb) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | Ruby |
| [code/price.sh](code/price.sh) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | POSIX shell |
| [code/price.swift](code/price.swift) | Display the featured price from a fixed 2000-cent example. | [shop.toml](config/shop.toml) | Swift |
| [code/prices.ipynb](code/prices.ipynb) | Interactive price example. | [price.py](code/price.py) | Jupyter |
| [code/pyproject.toml](code/pyproject.toml) | Build or dependency entry for price.py. | [price.py](code/price.py) | Python |
| [code/requirements.txt](code/requirements.txt) | Build or dependency entry for inspect_data.py. | [inspect_data.py](code/inspect_data.py) | pip |

## Config

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [config/shop.env](config/shop.env) | Example process settings. | [products.csv](data/products.csv) | UTF-8 editor |
| [config/shop.ini](config/shop.ini) | Legacy checkout settings. | [shop.toml](config/shop.toml) | UTF-8 editor |
| [config/shop.jsonc](config/shop.jsonc) | Editor-friendly settings. | [shop.toml](config/shop.toml) | UTF-8 editor |
| [config/shop.toml](config/shop.toml) | Featured SKU for checkout. | [products.csv](data/products.csv) | UTF-8 editor |
| [config/shop.yaml](config/shop.yaml) | Deployment settings. | [shop.toml](config/shop.toml) | UTF-8 editor |

## Data

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [data/featured.geojson](data/featured.geojson) | Fictional pickup point at zero coordinates. | [products.json](data/products.json) | UTF-8 editor |
| [data/feed.rss](data/feed.rss) | Featured product syndication. | [products.json](data/products.json) | UTF-8 editor |
| [data/products.csv](data/products.csv) | Master inventory with string IDs and integer USD cents. | Original | UTF-8 editor |
| [data/products.feather](data/products.feather) | Typed columnar inventory. | [products.json](data/products.json) | PyArrow |
| [data/products.json](data/products.json) | Public catalog for clients. | [products.csv](data/products.csv) | UTF-8 editor |
| [data/products.jsonl](data/products.jsonl) | Streaming records for jsonl consumers. | [products.json](data/products.json) | UTF-8 editor |
| [data/products.ndjson](data/products.ndjson) | Streaming records for ndjson consumers. | [products.json](data/products.json) | UTF-8 editor |
| [data/products.parquet](data/products.parquet) | Typed columnar inventory. | [products.json](data/products.json) | PyArrow |
| [data/products.tsv](data/products.tsv) | Spreadsheet import. | [products.csv](data/products.csv) | UTF-8 editor |
| [data/products.xml](data/products.xml) | Partner feed. | [products.csv](data/products.csv) | UTF-8 editor |
| [data/seed.sql](data/seed.sql) | Load an empty inventory database. | [products.csv](data/products.csv) | UTF-8 editor |
| [data/shop.duckdb](data/shop.duckdb) | Analytics snapshot. | [seed.sql](data/seed.sql) | DuckDB |
| [data/shop.sqlite](data/shop.sqlite) | Local stock database. | [seed.sql](data/seed.sql) | SQLite |

## Docs

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [docs/prices.docx](docs/prices.docx) | Retail counter price list. | [products.csv](data/products.csv) | Office or LibreOffice |
| [docs/prices.epub](docs/prices.epub) | EPUB 3 price booklet. | [products.csv](data/products.csv) | EPUB reader |
| [docs/prices.md](docs/prices.md) | Release notes. | [products.json](data/products.json) | UTF-8 editor |
| [docs/prices.odp](docs/prices.odp) | OpenDocument inventory ODP. | [products.csv](data/products.csv) | LibreOffice |
| [docs/prices.ods](docs/prices.ods) | OpenDocument inventory ODS. | [products.csv](data/products.csv) | LibreOffice |
| [docs/prices.odt](docs/prices.odt) | OpenDocument inventory ODT. | [products.csv](data/products.csv) | LibreOffice |
| [docs/prices.pdf](docs/prices.pdf) | Print-ready counter sign. | [products.csv](data/products.csv) | PDF reader |
| [docs/prices.pptx](docs/prices.pptx) | Single-slide counter display. | [products.csv](data/products.csv) | Office or LibreOffice |
| [docs/prices.rtf](docs/prices.rtf) | Rich text counter card. | [prices.txt](docs/prices.txt) | Word processor |
| [docs/prices.tex](docs/prices.tex) | Typeset counter card. | [prices.txt](docs/prices.txt) | LaTeX |
| [docs/prices.txt](docs/prices.txt) | Plain price card. | [prices.md](docs/prices.md) | UTF-8 editor |
| [docs/prices.xls](docs/prices.xls) | Legacy binary inventory workbook. | [products.csv](data/products.csv) | Office or LibreOffice |
| [docs/prices.xlsx](docs/prices.xlsx) | Inventory worksheet with string IDs. | [products.csv](data/products.csv) | Office or LibreOffice |

## Events

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [events/launch.ics](events/launch.ics) | Synthetic release event. | [featured.txt](release/featured.txt) | Calendar |
| [events/shop.vcf](events/shop.vcf) | Fictional store contact. | Original | Contacts |

## Images

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [images/mark.svg](images/mark.svg) | Scalable shop emblem. | Original | Browser |
| [images/pier.avif](images/pier.avif) | Harbor campaign artwork. | [pier.png](images/pier.png) | Pillow with AVIF |
| [images/pier.bmp](images/pier.bmp) | Harbor campaign artwork. | [pier.png](images/pier.png) | Pillow with AVIF |
| [images/pier.gif](images/pier.gif) | Harbor campaign artwork. | [pier.png](images/pier.png) | Pillow with AVIF |
| [images/pier.ico](images/pier.ico) | Square shop favicon. | [pier.png](images/pier.png) | Pillow with AVIF |
| [images/pier.jpg](images/pier.jpg) | Harbor campaign artwork. | [pier.png](images/pier.png) | Pillow with AVIF |
| [images/pier.pbm](images/pier.pbm) | 160 × 90 1 thumbnail. | [pier.png](images/pier.png) | Pillow |
| [images/pier.pcx](images/pier.pcx) | 160 × 90 RGB thumbnail. | [pier.png](images/pier.png) | Pillow |
| [images/pier.pgm](images/pier.pgm) | 160 × 90 L thumbnail. | [pier.png](images/pier.png) | Pillow |
| [images/pier.png](images/pier.png) | Harbor campaign artwork. | Original | Pillow with AVIF |
| [images/pier.ppm](images/pier.ppm) | 160 × 90 RGB thumbnail. | [pier.png](images/pier.png) | Pillow |
| [images/pier.tga](images/pier.tga) | 160 × 90 RGB thumbnail. | [pier.png](images/pier.png) | Pillow |
| [images/pier.tiff](images/pier.tiff) | Harbor campaign artwork. | [pier.png](images/pier.png) | Pillow with AVIF |
| [images/pier.webp](images/pier.webp) | Harbor campaign artwork. | [pier.png](images/pier.png) | Pillow with AVIF |

## Model

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [model/flag.fbx](model/flag.fbx) | One triangle matching the OBJ pennant. | [flag.obj](model/flag.obj) | 3D viewer |
| [model/flag.glb](model/flag.glb) | One triangle matching the OBJ pennant. | [flag.obj](model/flag.obj) | 3D viewer |
| [model/flag.gltf](model/flag.gltf) | One triangle matching the OBJ pennant. | [flag.obj](model/flag.obj) | 3D viewer |
| [model/flag.obj](model/flag.obj) | Single triangular pennant. | Original | 3D viewer |
| [model/flag.off](model/flag.off) | Single-face pennant. | [flag.obj](model/flag.obj) | MeshLab |
| [model/flag.ply](model/flag.ply) | Single-face pennant. | [flag.obj](model/flag.obj) | MeshLab |
| [model/flag.stl](model/flag.stl) | One triangle matching the OBJ pennant. | [flag.obj](model/flag.obj) | 3D viewer |

## Ops

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [ops/Dockerfile](ops/Dockerfile) | Container build with library as context. | [price.py](code/price.py) | Docker |
| [ops/check.yml](ops/check.yml) | Inactive workflow example outside .github. | [price.py](code/price.py) | GitHub Actions |
| [ops/compose.yaml](ops/compose.yaml) | Run the price container. | [Dockerfile](ops/Dockerfile) | Compose |
| [ops/price.tf](ops/price.tf) | Local price output, no resources. | [shop.toml](config/shop.toml) | Terraform |

## Release

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [release/featured.txt](release/featured.txt) | Window label. | [shop.toml](config/shop.toml) | UTF-8 editor |
| [release/manifest.json](release/manifest.json) | Byte sizes for release validation. | [products.json](data/products.json), [index.html](web/index.html), [prices.md](docs/prices.md) | UTF-8 editor |
| [release/products.csv.bz2](release/products.csv.bz2) | Compressed master CSV. | [products.csv](data/products.csv) | Python stdlib |
| [release/products.csv.gz](release/products.csv.gz) | Compressed master CSV. | [products.csv](data/products.csv) | Python stdlib |
| [release/products.csv.xz](release/products.csv.xz) | Compressed master CSV. | [products.csv](data/products.csv) | Python stdlib |
| [release/shop.7z](release/shop.7z) | Compressed catalog. | [products.json](data/products.json) | 7-Zip |
| [release/shop.tar](release/shop.tar) | Catalog distribution. | [products.json](data/products.json) | tar |
| [release/shop.zip](release/shop.zip) | Three-file product handoff. | [products.json](data/products.json), [index.html](web/index.html), [prices.md](docs/prices.md) | ZIP reader |

## Video

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [video/shop.avi](video/shop.avi) | Alternate container for the ident. | [shop.mp4](video/shop.mp4) | FFmpeg |
| [video/shop.mkv](video/shop.mkv) | Alternate container for the ident. | [shop.mp4](video/shop.mp4) | FFmpeg |
| [video/shop.mov](video/shop.mov) | Alternate container for the ident. | [shop.mp4](video/shop.mp4) | FFmpeg |
| [video/shop.mp4](video/shop.mp4) | Two-second cover fade. | [pier.png](images/pier.png), [shop.wav](audio/shop.wav) | FFmpeg |
| [video/shop.srt](video/shop.srt) | Subtitle conversion. | [shop.vtt](video/shop.vtt) | UTF-8 editor |
| [video/shop.vtt](video/shop.vtt) | Browser captions. | [shop.mp4](video/shop.mp4) | UTF-8 editor |
| [video/shop.webm](video/shop.webm) | Alternate container for the ident. | [shop.mp4](video/shop.mp4) | FFmpeg |

## Web

| File | Purpose | Inputs | Reader or tool |
|---|---|---|---|
| [web/Card.jsx](web/Card.jsx) | Product tile component. | [products.js](web/products.js) | React |
| [web/Card.svelte](web/Card.svelte) | Product tile component. | [products.js](web/products.js) | Svelte |
| [web/Card.tsx](web/Card.tsx) | Product tile component. | [card.ts](web/card.ts) | React + TypeScript |
| [web/Card.vue](web/Card.vue) | Product tile component. | [products.js](web/products.js) | Vue 3 |
| [web/card.ts](web/card.ts) | Typed featured record. | [products.json](data/products.json) | TypeScript |
| [web/index.html](web/index.html) | Static price board. | [products.json](data/products.json), [style.css](web/style.css) | Browser |
| [web/package.json](web/package.json) | ES module package and syntax check. | [products.js](web/products.js) | Node.js |
| [web/products.js](web/products.js) | ES module inventory. | [products.json](data/products.json) | UTF-8 editor |
| [web/style.css](web/style.css) | Storefront typography and pricing colors. | [style.scss](web/style.scss) | UTF-8 editor |
| [web/style.scss](web/style.scss) | Stylesheet source. | Original | Sass |
