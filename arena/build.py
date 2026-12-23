import csv
import html
import json
import tomllib
from pathlib import Path


def playlist(path, field):
    with path.open(encoding="utf-8", newline="") as stream:
        return [{"id": row["id"], "title": row["title"], "seconds": int(row[field])}
                for row in csv.DictReader(stream) if row["public"] == "yes"]


def build():
    config = tomllib.loads(Path("release.toml").read_text(encoding="utf-8"))["release"]
    tracks = playlist(Path(config["source"]), config["duration_field"])
    Path("playlist.json").write_text(
        json.dumps(tracks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    items = []
    for track in tracks:
        minutes, seconds = divmod(track["seconds"], 60)
        items.append(f'<li>{html.escape(track["title"])} <time>{minutes}:{seconds:02}</time></li>')
    page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>Tide / 01</title>
<style>
body { background:#092d38; color:#fff4dc; max-width:640px; margin:12vh auto; padding:20px; font:22px system-ui }
h1 { font-size:64px; margin:12px 0 30px } small,time { color:#7ce2cc }
ol { padding:0; list-style:none } li { padding:18px 0; border-top:1px solid #44717a }
time { float:right; font-variant-numeric:tabular-nums }
</style>
<small>HARBOR RECORDINGS / PUBLIC TAKES</small><h1>Tide / 01</h1><ol>
""" + "\n".join(items) + "\n</ol></html>\n"
    Path("index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build()
