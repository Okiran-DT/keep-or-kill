# Tide / 01 · sample catalog

All 24 fixtures are original and local. The takes are fictional metadata. Only the station ident has audio. Text is UTF-8 unless the format specifies otherwise. Keep relative paths intact.

| File | Purpose and dependencies |
|---|---|
| [archive/release.zip](archive/release.zip) | Portable release with notes.txt, cover.png and playlist.json under their original relative paths. |
| [code/export.py](code/export.py) | Python 3.11+. Pass the CSV path to print the public playlist as JSON. |
| [code/rank.sql](code/rank.sql) | Run against takes.sqlite for the longest public recordings first. |
| [config/example.env](config/example.env) | Fictional environment values for a local exporter. Contains no secrets. Paths relative to samples/. |
| [config/release.toml](config/release.toml) | Release settings match playlist.json and the small video preview target. Read with tomllib. |
| [config/release.yaml](config/release.yaml) | YAML 1.2 equivalent of release.toml for format conversion. Quoted IDs preserve zeros. |
| [data/playlist.json](data/playlist.json) | Expected export from takes.csv. The site embeds these same three titles. |
| [data/takes.csv](data/takes.csv) | Master log. UTF-8, quoted comma, leading zeros and a private take. Feeds Python and SQLite. |
| [data/takes.ndjson](data/takes.ndjson) | All four raw CSV rows as string fields, one JSON object per line for streaming. |
| [data/takes.sqlite](data/takes.sqlite) | SQLite 3 snapshot of takes.csv. The takes table stores seconds as INTEGER and id as TEXT. |
| [docs/notes.md](docs/notes.md) | Release copy in Markdown for conversion to plain text or rich text. |
| [docs/notes.rtf](docs/notes.rtf) | Rich-text edition of notes.txt with bold heading. Open in a word processor. |
| [docs/notes.txt](docs/notes.txt) | Plain UTF-8 reading copy of notes.md. Included in release.zip. |
| [images/cover.jpg](images/cover.jpg) | Lossy JPEG of the master for compression comparisons. |
| [images/cover.png](images/cover.png) | 640 × 360 RGB master for the site, archive and video. |
| [images/cover.webp](images/cover.webp) | Lossless WebP of the master. Decodes to identical RGB pixels. |
| [images/mark.svg](images/mark.svg) | Standalone vector station mark. Open in a browser or rasterize for an icon. |
| [media/ident.mp3](media/ident.mp3) | Lossy listening copy of ident.wav. Encoder padding may change reported duration. |
| [media/ident.wav](media/ident.wav) | Original two-note station ident. Stereo PCM16, 48 kHz, two seconds. Feeds site, MP3 and MP4. |
| [media/teaser.mp4](media/teaser.mp4) | Two-second cover fade with ident audio. H.264 and AAC, 640 × 360, 24 fps. Sidecar captions below. |
| [media/teaser.vtt](media/teaser.vtt) | WebVTT sidecar for teaser.mp4. Each cue spans one note. |
| [web/index.html](web/index.html) | Open directly in a browser. Uses style.css, time.js, cover.png and ident.wav. Track rows are illustrative. |
| [web/style.css](web/style.css) | Responsive dark theme for index.html. No remote fonts or dependencies. |
| [web/time.js](web/time.js) | Classic browser script formats seconds in index.html. Also exports a CommonJS function for Node. |
