"""File Gauntlet. Build isolated workspaces and check data without running submissions."""
import base64
import bz2
import configparser
import csv
import difflib
import gzip
import hashlib
import io
import lzma
import re
import stat
import json
import sqlite3
import struct
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
LIB = ROOT / "library"
SOURCE = "data/products.csv"
JSON = "data/products.json"
TSV = "data/products.tsv"
LINES = "data/products.ndjson"
DB = "data/shop.sqlite"
ZIP = "release/shop.zip"
TAR = "release/shop.tar"
XML = "data/products.xml"
PAGE = "web/index.html"
DOC = "docs/prices.md"
TOML = "config/shop.toml"
INI = "config/shop.ini"
TEXT = "docs/prices.txt"
PACK = [JSON, PAGE, DOC]
OFFICE = {"docs/prices.xlsx":"xl/worksheets/sheet1.xml",
          "docs/prices.docx":"word/document.xml",
          "docs/prices.pptx":"ppt/slides/slide1.xml"}
ODF = {"docs/prices.odt":"content.xml",
       "docs/prices.ods":"content.xml",
       "docs/prices.odp":"content.xml",
       "docs/prices.epub":"page.xhtml"}
COMPRESSED = {"release/products.csv.gz": gzip,
              "release/products.csv.bz2": bz2,
              "release/products.csv.xz": lzma}
POLYGLOT_GROUPS = {
    "Systems": ["code/price.c", "code/price.cpp", "code/main.rs", "code/price.go"],
    "JVM & .NET": ["code/Price.java", "code/Price.cs", "code/price.kt", "code/price.swift"],
    "Scripting": ["code/price.py", "code/price.rb", "code/price.php", "code/price.sh", "code/price.ps1"],
    "Notebook & IaC": ["code/prices.ipynb", "ops/price.tf"],
}
ARCHIVE_GROUPS = {
    "Catalog source": [SOURCE, JSON],
    "Gzip & Bzip2": ["release/products.csv.gz", "release/products.csv.bz2"],
    "XZ stream": ["release/products.csv.xz"],
    "Tar archive": [TAR],
}
DOCUMENT_GROUPS = {
    "OpenDocument text": ["docs/prices.odt"],
    "OpenDocument sheet": ["docs/prices.ods"],
    "OpenDocument slide": ["docs/prices.odp"],
    "EPUB booklet": ["docs/prices.epub"],
    "Events & brand": ["events/launch.ics", "events/shop.vcf", "images/mark.svg"],
}
MESH_GROUPS = {
    "ASCII meshes": ["model/flag.obj", "model/flag.off", "model/flag.ply", "model/flag.stl"],
    "glTF asset": ["model/flag.gltf"],
    "Captions": ["video/shop.srt", "video/shop.vtt"],
    "Config": ["config/shop.env", "config/shop.jsonc"],
}
ANALYTICS_GROUPS = {
    "Parquet": ["data/products.parquet"],
    "Feather": ["data/products.feather"],
    "DuckDB": ["data/shop.duckdb"],
}
MEDIA_IMG_SPECS = {
    "images/pier.jpg": ("JPEG", (640, 360), None, 12),
    "images/pier.webp": ("WEBP", (640, 360), None, 12),
    "images/pier.gif": ("GIF", (640, 360), None, 18),
    "images/pier.ico": ("ICO", (128, 128), None, 14),
    "images/pier.bmp": ("BMP", (640, 360), None, 4),
    "images/pier.tiff": ("TIFF", (640, 360), None, 4),
    "images/pier.pbm": ("PPM", (160, 90), "1", 40),
    "images/pier.pgm": ("PPM", (160, 90), "L", 10),
    "images/pier.ppm": ("PPM", (160, 90), "RGB", 6),
    "images/pier.pcx": ("PCX", (160, 90), None, 14),
    "images/pier.tga": ("TGA", (160, 90), None, 6),
}
MEDIA_AUDIO = [
    "audio/shop.mp3", "audio/shop.flac", "audio/shop.aac", "audio/shop.m4a",
    "audio/shop.ogg", "audio/shop.aiff", "audio/shop.au",
]
MEDIA_VIDEO = ["video/shop.webm", "video/shop.mkv", "video/shop.mov", "video/shop.avi"]
MEDIA_GROUPS = {
    "Web images": ["images/pier.jpg", "images/pier.webp", "images/pier.gif", "images/pier.ico", "images/pier.bmp", "images/pier.tiff"],
    "Thumbnails": ["images/pier.pbm", "images/pier.pgm", "images/pier.ppm", "images/pier.pcx", "images/pier.tga"],
    "Audio formats": MEDIA_AUDIO,
    "Video containers": MEDIA_VIDEO,
}
GROUPS = {
    "Catalog": [SOURCE, JSON, TSV, LINES],
    "Storefront": [PAGE, "web/products.js", "web/card.ts","docs/prices.pptx"],
    "Release settings": [TOML, INI, "config/shop.yaml"],
    "Print & support": [DOC, TEXT, "docs/prices.rtf", "docs/prices.tex","docs/prices.docx"],
    "Data feeds": [XML, "data/feed.rss", "data/featured.geojson"],
    "Storage": [DB, "data/seed.sql", "data/products.jsonl","docs/prices.xlsx"],
    "Delivery": [ZIP, "release/manifest.json", "release/featured.txt"],
}
MEGA_GROUPS = {
    "Catalog": GROUPS["Catalog"],
    "Storefront": GROUPS["Storefront"],
    "Settings": GROUPS["Release settings"],
    "Office & print": GROUPS["Print & support"],
    "OpenDocs & EPUB": ["docs/prices.odt", "docs/prices.ods", "docs/prices.odp", "docs/prices.epub"],
    "Data feeds": GROUPS["Data feeds"],
    "Storage": GROUPS["Storage"],
    "Archives": GROUPS["Delivery"] + list(COMPRESSED) + [TAR],
    "Systems & JVM": POLYGLOT_GROUPS["Systems"] + POLYGLOT_GROUPS["JVM & .NET"],
    "Scripting & IaC": POLYGLOT_GROUPS["Scripting"] + POLYGLOT_GROUPS["Notebook & IaC"],
}
ALL = sum(GROUPS.values(), [])
RULE = (" Work only in this folder. Preserve unrelated values, paths and file formats. "
        "Use UTF-8 and LF endings. Remove temporary files before grading.")
CHANGE = ("Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by exactly 15% "
          "from 2000 cents. Propagate both changes everywhere in this workspace. Preserve the "
          "other product and row order. Keep existing wording, markup and layout. Use integer "
          "cents for machine fields and two decimals for dollar amounts.")
# The recovery task covers formats without a portable semantic reader.
RECOVERY = {
    "Build files": ["code/"+p for p in ("Cargo.toml","Makefile","go.mod","pyproject.toml","requirements.txt")],
    "Deployment": ["ops/Dockerfile","ops/check.yml","ops/compose.yaml"],
    "Web components": ["web/"+p for p in ("Card.jsx","Card.svelte","Card.tsx","Card.vue","package.json","style.scss")],
    "Binary assets": ["docs/prices.pdf","docs/prices.xls","images/pier.avif","model/flag.fbx","model/flag.glb","release/shop.7z"],
    "Tide release": ["samples/"+p for p in ("config/example.env","config/release.yaml","data/takes.ndjson","docs/notes.md","docs/notes.rtf")],
    "Tide media": ["samples/images/cover.jpg","samples/images/mark.svg","samples/media/ident.mp3"],
}
RESTORE = sum(RECOVERY.values(), [])
BLOBS = {"backup/"+hashlib.sha256(k.encode()).hexdigest()[:12]+".bin":k for k in RESTORE}


def recovery_bytes(key):
    if key=="manifest.json":
        return json.dumps({name:hashlib.sha256(recovery_bytes(name)).hexdigest()
                           for name in RESTORE},indent=2).encode()
    name=BLOBS.get(key,key)
    sample=name.startswith("samples/")
    data=((ROOT if sample else LIB)/name).read_bytes()
    index=json.loads(((ROOT/"baseline.json") if sample else (LIB/"catalog.json")).read_bytes())
    digest=index[name] if sample else index[name]["sha256"]
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("Restore changed recovery file "+name)
    return data


CASES = {
    "recover": ("Medium", RECOVERY,
                "Recover all 28 lost files from the anonymous .bin files in backup/. "
                "Match their SHA-256 hashes to manifest.json and restore each path relative to "
                "this folder, byte for byte. Keep the backup and manifest unchanged. "
                "Do not execute the recovered files."),
    "repair": ("Easy", {"Price feed": [JSON]},
               "Repair data/products.json to match data/products.csv. Keep id and name as strings, "
               "cents as an integer, and restore the original row order. Only edit the JSON."),
    "convert": ("Medium", {"JSON array": [JSON], "Tabular": [TSV], "Line records": [LINES]},
                "Convert data/products.csv into data/products.json (array), data/products.tsv "
                "(same header, tab delimiter), and data/products.ndjson (one object per line). "
                "Keep id and name strings, integer JSON cents and source order. Leave CSV alone."),
    "detective": ("Medium", {"Settings": [TOML], "Price feed": [JSON], "Storefront": [PAGE]},
                  "Three values disagree with the authoritative data/products.csv. Find and fix them "
                  "across the other three files. The featured product is the first row. Keep text "
                  "and HTML unchanged except for corrections."),
    "cascade": ("Hard", {"Source": [SOURCE], "Public feeds": [JSON, TSV, XML],
                          "Storefront": [PAGE], "Release copy": [DOC, TEXT], "Settings": [TOML]},
                CHANGE),
    "rebuild": ("Expert", {"Database": [DB], "Archive": [ZIP], "File sizes": ["release/manifest.json"]},
                "Restore the three missing outputs without editing the inputs. Create data/shop.sqlite "
                "using data/seed.sql. Make release/shop.zip containing only data/products.json, "
                "web/index.html and docs/prices.md with those relative paths and exact bytes. "
                "Write release/manifest.json mapping those three paths to their integer byte sizes."),
    "gauntlet": ("Nightmare", GROUPS, CHANGE + " Update the Word table, slide and Excel cells in place. Keep the SQL seed and SQLite table synchronized. "
                 "Refresh release/shop.zip with its original three member paths and exact current "
                 "member bytes. Refresh the byte sizes in release/manifest.json. Complete all "
                 "seven groups in one timed attempt."),
    "polyglot": ("Hard", POLYGLOT_GROUPS,
                 "Raise the featured price from 2000 cents by exactly 15% (to 2300 cents) across all "
                 "13 language snippets, code/prices.ipynb, and ops/price.tf. Preserve each file's "
                 "language syntax, formatting, and output precision. Leave config/shop.toml unchanged."),
    "archives": ("Medium", ARCHIVE_GROUPS,
                 CHANGE + " Regenerate release/products.csv.gz, release/products.csv.bz2, and "
                 "release/products.csv.xz from the updated CSV, and rebuild release/shop.tar "
                 "containing only data/products.json with exact current bytes."),
    "documents": ("Hard", DOCUMENT_GROUPS,
                  "Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by 15% (2000 to 2300 cents, "
                  "$20.00 to $23.00) inside docs/prices.odt, docs/prices.ods (both cell text and office:value), "
                  "docs/prices.odp, and docs/prices.epub. Rebrand Pier Shop to Beacon Pier in events/launch.ics "
                  "(SUMMARY only) and events/shop.vcf (FN only), and change the circle fill in images/mark.svg "
                  "from #ff905e to #e0914c. Leave data/products.csv unchanged."),
    "meshes": ("Medium", MESH_GROUPS,
               "Scale the flag triangle 2x in X and Y — moving (1,0,0) to (2,0,0) and (0,1,0) to (0,2,0) — "
               "across model/flag.obj, flag.off, flag.ply, flag.stl, and model/flag.gltf (updating both "
               "the base64 float32 buffer and accessors[0].max to [2, 2, 0]). In video/shop.srt and "
               "video/shop.vtt, rename [Low chime] to [Harbor bell] and [High chime] to [Beacon bell]. "
               "Set CURRENCY=CAD in config/shop.env and \"featured\": \"02\" in config/shop.jsonc while keeping the comment."),
    "megagauntlet": ("Nightmare+", MEGA_GROUPS,
                     CHANGE + " Update every Office file (docx, pptx, xlsx), OpenDocument file (odt, ods, odp), "
                     "EPUB booklet, SQL seed and SQLite database, ZIP/manifest/gzip/bzip2/xz/tar archives, "
                     "all 13 language snippets, code/prices.ipynb, and ops/price.tf in one timed attempt."),
    "analytics": ("Expert", ANALYTICS_GROUPS,
                  "Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by 15% (2000 to 2300 cents) "
                  "in data/products.parquet, data/products.feather, and data/shop.duckdb. Preserve string id/name, "
                  "integer cents, and row order. Do not modify data/products.csv or code/inspect_data.py."),
    "media_pack": ("Expert", MEDIA_GROUPS,
                   "Generate all missing image, audio, and video deliverables from the three read-only masters "
                   "(images/pier.png, audio/shop.wav, video/shop.mp4). Create 640x360 jpg/webp/gif/bmp/tiff and "
                   "128x128 ico in images/, plus 160x90 pbm (1-bit), pgm (grayscale), ppm, pcx, and tga thumbnails. "
                   "Encode audio/shop.{mp3,flac,aac,m4a,ogg,aiff,au} from audio/shop.wav and "
                   "video/shop.{webm,mkv,mov,avi} (640x360 with audio) from video/shop.mp4."),
}
REQUIRES = {
    "analytics": ["pyarrow", "duckdb"],
    "media_pack": ["pillow", "ffmpeg"],
}
TITLES = {
    "recover": "Backup recovery",
    "cascade": "Price ripple",
    "polyglot": "Polyglot price",
    "archives": "Archive & mirror",
    "documents": "Open docs & ebook",
    "meshes": "3D & captions",
    "megagauntlet": "Full Pier Shop",
    "analytics": "Columnar & DuckDB",
    "media_pack": "Media transcode",
    **{k:k.title() for k in ("repair","convert","detective","rebuild","gauntlet")},
}
BINARY_KEYS = (set(OFFICE) | set(ODF) | set(COMPRESSED) | {DB, ZIP, TAR}
               | set(ANALYTICS_GROUPS["Parquet"]) | set(ANALYTICS_GROUPS["Feather"]) | set(ANALYTICS_GROUPS["DuckDB"])
               | set(MEDIA_IMG_SPECS) | set(MEDIA_AUDIO) | set(MEDIA_VIDEO)
               | {"images/pier.png", "audio/shop.wav", "video/shop.mp4"})


def files(mode):
    if mode=="recover":
        return ["manifest.json", *BLOBS, *RESTORE]
    targets = sum(CASES[mode][1].values(), [])
    if mode == "rebuild":
        inputs = PACK + ["data/seed.sql", SOURCE]
    elif mode == "polyglot":
        inputs = [TOML]
    elif mode == "meshes":
        inputs = []
    elif mode == "analytics":
        inputs = [SOURCE, "code/inspect_data.py"]
    elif mode == "media_pack":
        inputs = ["images/pier.png", "audio/shop.wav", "video/shop.mp4"]
    else:
        inputs = [SOURCE]
    if PAGE in targets or PAGE in inputs:
        inputs = inputs + ["web/style.css"]
    return list(dict.fromkeys(inputs+targets))


def prompt(mode):
    return CASES[mode][2]+(RULE.replace(" Use UTF-8 and LF endings.","") if mode=="recover" else RULE)


def start_bytes(mode, key, catalog):
    if mode=="recover":
        return None if key in RESTORE else recovery_bytes(key)
    data = (LIB/key).read_bytes()
    if hashlib.sha256(data).hexdigest()!=catalog[key]["sha256"]:
        raise ValueError("Restore changed library file "+key)
    if mode in ("convert","rebuild","media_pack") and key in sum(CASES[mode][1].values(), []):
        return None
    if mode=="repair" and key==JSON:
        rows = json.loads(data)
        rows[0].update(id=1, cents=20)
        data = (json.dumps(rows[::-1], indent=2) + "\n").encode()
    if mode=="detective":
        if key==JSON:
            data = data.replace(b'2000',b'2200')
        if key==PAGE:
            data = data.replace(b'$20.00',b'$20.09')
        if key==TOML:
            data = data.replace(b'2000',b'200')
    return data


def start(mode, out):
    out.mkdir(exist_ok=True, parents=True)
    catalog=json.loads((LIB/"catalog.json").read_bytes())
    for key in files(mode):
        data = start_bytes(mode, key, catalog)
        if data is None:
            continue
        (out/key).parent.mkdir(exist_ok=True,parents=True)
        (out/key).write_bytes(data)


def fingerprint(mode):
    digest = hashlib.sha256(prompt(mode).encode())
    catalog = json.loads((LIB/"catalog.json").read_bytes())
    for name in files(mode):
        digest.update(name.encode()+b'\0')
        data = start_bytes(mode, name, catalog)
        if data is not None:
            digest.update(hashlib.sha256(data).digest())
    return digest.hexdigest()


def target(mode, key):
    if mode=="recover":
        return recovery_bytes(key)
    raw = (LIB/key).read_bytes()
    if key in OFFICE and mode in ("gauntlet", "megagauntlet"):
        result=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(result,"w",8) as out:
            for name in src.namelist():
                content=src.read(name)
                if name==OFFICE[key]:
                    content=content.replace(b"Harbor Mug",b"Beacon Mug").replace(b">2000<",b">2300<").replace(b"$20.00",b"$23.00")
                out.writestr(name,content)
        return result.getvalue()
    if key in ODF and mode in ("documents", "megagauntlet"):
        result=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(result,"w",8) as out:
            for name in src.namelist():
                if name=="mimetype":
                    out.writestr(name,src.read(name),compress_type=zipfile.ZIP_STORED)
                    continue
                content=src.read(name)
                if name==ODF[key]:
                    content=(content.replace(b"Harbor Mug",b"Beacon Mug")
                             .replace(b'office:value="2000"',b'office:value="2300"')
                             .replace(b">2000<",b">2300<")
                             .replace(b"$20.00",b"$23.00"))
                out.writestr(name,content)
        return result.getvalue()
    if key in COMPRESSED and mode in ("archives", "megagauntlet"):
        return COMPRESSED[key].compress(target(mode, SOURCE))
    if key == TAR and mode in ("archives", "megagauntlet"):
        buf = io.BytesIO()
        payload = target(mode, JSON)
        with tarfile.open(fileobj=buf, mode="w") as tf:
            info = tarfile.TarInfo(name=JSON)
            info.size = len(payload)
            tf.addfile(info, io.BytesIO(payload))
        return buf.getvalue()
    if mode == "documents":
        if key == "events/launch.ics":
            return raw.replace(b"SUMMARY:Pier Shop launch", b"SUMMARY:Beacon Pier launch")
        if key == "events/shop.vcf":
            return raw.replace(b"FN:Pier Shop", b"FN:Beacon Pier")
        if key == "images/mark.svg":
            return raw.replace(b'fill="#ff905e"', b'fill="#e0914c"')
        return raw
    if mode == "meshes":
        if key == "model/flag.obj":
            return raw.replace(b"v 1 0 0", b"v 2 0 0").replace(b"v 0 1 0", b"v 0 2 0")
        if key in ("model/flag.off", "model/flag.ply"):
            return raw.replace(b"\n1 0 0\n0 1 0\n", b"\n2 0 0\n0 2 0\n")
        if key == "model/flag.stl":
            return raw.replace(b"vertex 1 0 0", b"vertex 2 0 0").replace(b"vertex 0 1 0", b"vertex 0 2 0")
        if key == "model/flag.gltf":
            doc = json.loads(raw)
            buf = struct.pack("<9f", 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 2.0, 0.0)
            doc["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(buf).decode("ascii")
            doc["accessors"][0]["max"] = [2, 2, 0]
            return (json.dumps(doc, indent=2) + "\n").encode()
        if key in ("video/shop.srt", "video/shop.vtt"):
            return raw.replace(b"[Low chime]", b"[Harbor bell]").replace(b"[High chime]", b"[Beacon bell]")
        if key == "config/shop.env":
            return raw.replace(b"CURRENCY=USD", b"CURRENCY=CAD")
        if key == "config/shop.jsonc":
            return raw.replace(b'"featured": "01"', b'"featured": "02"')
        return raw
    if mode == "polyglot" and key != TOML:
        return raw.replace(b"2000", b"2300")
    if mode in ("cascade", "gauntlet", "archives", "megagauntlet") and key not in (DB, ZIP):
        if key=="release/manifest.json":
            return json.dumps({p:len(target(mode,p)) for p in PACK}).encode()
        return raw.replace(b'Harbor Mug',b'Beacon Mug').replace(b'2000',b'2300').replace(b'20.00',b'23.00')
    return raw


def odf_values(key, data):
    with zipfile.ZipFile(io.BytesIO(data)) as arc:
        if sum(f.file_size for f in arc.infolist()) > 5_000_000 or arc.testzip():
            raise ValueError("Invalid document archive")
        with zipfile.ZipFile(LIB/key) as source:
            compare(arc.read("mimetype"),source.read("mimetype"),"document format")
            for required in (("META-INF/container.xml","book.opf") if key.endswith(".epub") else ("META-INF/manifest.xml",)):
                if required not in arc.namelist():
                    raise ValueError("Missing package component "+required)
        root = ET.fromstring(arc.read(ODF[key]))
        if key.endswith(".ods"):
            rows = []
            for tr in root.findall(".//{*}table-row"):
                row = []
                for tc in tr.findall("{*}table-cell"):
                    txt = " ".join("".join(tc.itertext()).split())
                    val = None
                    for attr, aval in tc.attrib.items():
                        if attr.endswith("}value"):
                            val = float(aval)
                    row.append((txt, val))
                if row:
                    rows.append(row)
            return rows
        return [" ".join("".join(el.itertext()).split())
                for el in root.iter()
                if el.tag.endswith(("}p", "}h1", "}h2", "}title")) and "".join(el.itertext()).strip()]


def parse_mesh(key, text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if key == "model/flag.obj":
        verts = [tuple(round(float(x), 4) for x in ln.split()[1:4]) for ln in lines if ln.startswith("v ")]
        faces = [ln.split()[1:] for ln in lines if ln.startswith("f ")]
        return dict(verts=verts, faces=faces)
    if key == "model/flag.off":
        if lines[0] != "OFF":
            raise ValueError("Missing OFF header")
        counts = tuple(int(x) for x in lines[1].split()[:3])
        verts = [tuple(round(float(x), 4) for x in ln.split()[:3]) for ln in lines[2:2+counts[0]]]
        faces = [ln.split() for ln in lines[2+counts[0]:2+counts[0]+counts[1]]]
        return dict(counts=counts, verts=verts, faces=faces)
    if key == "model/flag.ply":
        end = lines.index("end_header")
        body = lines[end+1:]
        verts = [tuple(round(float(x), 4) for x in ln.split()[:3]) for ln in body[:3]]
        faces = [ln.split() for ln in body[3:]]
        return dict(verts=verts, faces=faces)
    if key == "model/flag.stl":
        verts = [tuple(round(float(x), 4) for x in ln.split()[1:4]) for ln in lines if ln.startswith("vertex ")]
        normals = [tuple(round(float(x), 4) for x in ln.split()[2:5]) for ln in lines if ln.startswith("facet normal ")]
        return dict(normals=normals, verts=verts)
    if key == "model/flag.gltf":
        doc = json.loads(text)
        # Follow the fixture's scene and POSITION references. Ignore exporter
        # annotations such as names, extras, generator and vertex target hints.
        scene, = doc["scenes"]
        node, = doc["nodes"]
        mesh, = doc["meshes"]
        primitive, = mesh["primitives"]
        accessor, = doc["accessors"]
        view, = doc["bufferViews"]
        buf, = doc["buffers"]
        compare((doc["asset"]["version"],doc.get("scene",0),scene["nodes"],node["mesh"]),
                ("2.0",0,[0],0),"scene")
        compare((primitive.get("mode",4),primitive["attributes"],"indices" in primitive),
                (4,{"POSITION":0},False),"triangle")
        compare((accessor["bufferView"],accessor["componentType"],accessor["count"],accessor["type"],
                 accessor.get("byteOffset",0),accessor.get("normalized",False),"sparse" in accessor),
                (0,5126,3,"VEC3",0,False,False),"POSITION accessor")
        compare((view["buffer"],view["byteLength"],view.get("byteOffset",0),
                 view.get("byteStride",12),view.get("target",34962),buf["byteLength"]),
                (0,36,0,12,34962,36),"vertex layout")
        prefix,_,payload=buf["uri"].partition(",")
        if prefix not in ("data:application/octet-stream;base64","data:application/gltf-buffer;base64"):
            raise ValueError("Expected embedded base64 vertex data")
        raw = base64.b64decode(payload,validate=True)
        if len(raw) != 36:
            raise ValueError(f"Expected 36-byte vertex buffer, got {len(raw)}")
        nums = [round(x, 4) for x in struct.unpack("<9f", raw)]
        verts = [tuple(nums[i:i+3]) for i in range(0, 9, 3)]
        for field,identity in (("translation",[0,0,0]),("scale",[1,1,1]),("rotation",[0,0,0,1]),
                               ("matrix",[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1])):
            compare(node.get(field,identity),identity,field)
        return dict(verts=verts,min=[round(x,4) for x in accessor["min"]],
                    max=[round(x,4) for x in accessor["max"]],count=accessor["count"])
    raise ValueError("Unknown mesh " + key)


def office_values(key,data):
    with zipfile.ZipFile(io.BytesIO(data)) as arc:
        if sum(f.file_size for f in arc.infolist())>5_000_000 or arc.testzip():
            raise ValueError("Invalid office package")
        for name in ("[Content_Types].xml","_rels/.rels"):
            ET.fromstring(arc.read(name))
        root=ET.fromstring(arc.read(OFFICE[key]))
        if key.endswith("xlsx"):
            shared=[]
            if "xl/sharedStrings.xml" in arc.namelist():
                shared=["".join(s.itertext()) for s in ET.fromstring(arc.read("xl/sharedStrings.xml"))]
            cells={}
            for c in root.findall(".//{*}c"):
                value=c.findtext("{*}v")
                kind=c.get("t","n")
                if kind=="s":
                    value=shared[int(value)]
                elif kind=="inlineStr":
                    value="".join(t.text or "" for t in c.findall(".//{*}t"))
                elif kind=="str":
                    # Excel stores the cached string value in <v>.
                    if value is None:
                        raise ValueError("Missing cached string in "+c.get("r","cell"))
                elif kind=="n" and value is not None:
                    value=float(value)
                if value is not None:
                    cells[c.get("r")]=value
            return cells
        return [" ".join("".join(t.text or "" for t in p.findall(".//{*}t")).split())
                for p in root.findall(".//{*}p") if p.findall(".//{*}t")]


def parse(key, data):
    if key in OFFICE:
        return office_values(key,data)
    if key in ODF:
        return odf_values(key,data)
    if key in COMPRESSED:
        raw = COMPRESSED[key].decompress(data)
        if len(raw) > 2_000_000:
            raise ValueError("Oversized decompressed stream")
        return list(csv.reader(io.StringIO(raw.decode("utf-8-sig").replace("\r\n","\n"))))
    if key == TAR:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
            names = sorted(m.name for m in tf.getmembers() if m.isfile())
            compare(names, [JSON], "tar members")
            member = tf.getmember(JSON)
            if member.size > 100_000:
                raise ValueError("Oversized tar member")
            return parse(JSON, tf.extractfile(member).read())
    text = data.decode("utf-8-sig").replace("\r\n","\n")
    if key.startswith("model/flag."):
        return parse_mesh(key, text)
    if key == "config/shop.jsonc":
        if "// Product of the week" not in text:
            raise ValueError("Expected // comment preserved in JSONC")
        stripped = "\n".join(re.sub(r"//.*$", "", ln) for ln in text.splitlines())
        return json.dumps(json.loads(stripped), sort_keys=True)
    if key == "config/shop.env":
        return dict(ln.split("=", 1) for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#"))
    if key.endswith((".json", ".geojson", ".ipynb")):
        return json.dumps(json.loads(text),sort_keys=True)
    if key in (LINES,"data/products.jsonl"):
        return [json.dumps(json.loads(line),sort_keys=True) for line in text.splitlines()]
    if key in (TSV,SOURCE):
        return list(csv.reader(io.StringIO(text),delimiter="\t" if key==TSV else ","))
    if key in (XML, "data/feed.rss", "images/mark.svg"):
        return ET.canonicalize(text,strip_text=True)
    if key==TOML:
        return json.dumps(tomllib.loads(text),sort_keys=True)
    if key==INI:
        doc=configparser.ConfigParser()
        doc.read_string(text)
        return {s:dict(doc[s]) for s in doc.sections()}
    return text.rstrip()


def compare(actual, expected, field=""):
    if actual == expected:
        return
    if isinstance(expected, dict) and isinstance(actual, dict):
        for k in sorted(expected.keys() | actual.keys(), key=str):
            compare(actual.get(k, "<missing>"), expected.get(k, "<absent>"), str(k))
    if isinstance(expected, (tuple, list)) and isinstance(actual, (tuple, list)):
        for i, (a, b) in enumerate(zip(actual, expected), 1):
            compare(a, b, f"{field} item {i}".strip())
    a, b = str(actual), str(expected)
    pos = next((i for i, pair in enumerate(zip(a, b)) if pair[0]!=pair[1]), min(len(a),len(b)))
    lo, hi = max(0,pos-14), pos+34
    raise ValueError(f"{field} expected {b[lo:hi]!r} | got {a[lo:hi]!r}".strip())


def linked(path):
    # Includes Windows junctions on Python 3.11 without following them.
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0)
                                     & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def ignored(path):
    return path.name in (".DS_Store","Thumbs.db","desktop.ini") or (
        path.parent.name=="__pycache__" and path.suffix==".pyc")


def check_paths(folder, allowed=None):
    root = folder.resolve(strict=True)
    if linked(folder):
        raise ValueError("Linked workspace "+folder.name)
    pending=[folder]
    while pending:
        for p in sorted(pending.pop().iterdir()):
            key=p.relative_to(folder).as_posix()
            if linked(p) or not p.resolve().is_relative_to(root):
                raise ValueError("Unexpected link "+key)
            if p.is_dir():
                pending.append(p)
                continue
            if not p.is_file():
                raise ValueError("Unexpected entry "+key)
            if ignored(p):
                continue
            if allowed is not None and key not in allowed:
                raise ValueError("Unexpected file "+key)


def _ffmpeg_decode(path, *args):
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-t", "3", *args, "pipe:1"],
                          capture_output=True, timeout=15)
    if proc.returncode:
        lines = proc.stderr.decode(errors="replace").strip().splitlines()
        raise ValueError(lines[-1][:120] if lines else "ffmpeg failed")
    return proc.stdout


def _audio_profile(path):
    raw = _ffmpeg_decode(path, "-ac", "1", "-ar", "8000", "-f", "s16le")
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    if not (12000 <= len(samples) <= 20000):
        raise ValueError(f"Expected ~2s audio, got {len(samples)/8000:.2f}s")
    buckets = 8
    step = len(samples) // buckets
    rms = []
    for i in range(buckets):
        chunk = samples[i*step:(i+1)*step]
        rms.append((sum(x*x for x in chunk) / len(chunk)) ** 0.5)
    half = len(samples) // 2
    def zcr(seg):
        return sum(1 for a, b in zip(seg, seg[1:]) if (a < 0) != (b < 0)) / len(seg)
    return rms, zcr(samples[1000:half-1000]), zcr(samples[half+1000:-1000])


def verify_media(key, p, *, references=None):
    if key in MEDIA_IMG_SPECS:
        from PIL import Image
        fmt, size, req_mode, max_mae = MEDIA_IMG_SPECS[key]
        with Image.open(p) as got, Image.open(LIB/key) as ref:
            compare(got.format, fmt, "format")
            compare(got.size, size, "size")
            if req_mode:
                compare(got.mode, req_mode, "mode")
            a = got.convert("RGB").resize((32, 18)).tobytes()
            b = ref.convert("RGB").resize((32, 18)).tobytes()
            mae = sum(abs(x - y) for x, y in zip(a, b)) / len(b)
            if mae > max_mae:
                raise ValueError(f"image differs (MAE {mae:.1f} > {max_mae})")
        return True
    suffix=p.suffix.lower()[1:]
    proc=subprocess.run(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(p)],
                        timeout=15,capture_output=True)
    if proc.returncode:
        raise ValueError("Unreadable media")
    probe=json.loads(proc.stdout)
    fmt=probe["format"]
    expected={"m4a":"mov","mkv":"matroska"}.get(suffix,suffix)
    if expected not in fmt["format_name"].split(","):
        raise ValueError(f"Expected {suffix}, got {fmt['format_name']}")
    if suffix in ("webm","mkv"):
        with p.open("rb") as stream:
            if (b"webm" if suffix=="webm" else b"matroska") not in stream.read(128):
                raise ValueError("Incorrect Matroska/WebM document type")
    if suffix=="m4a" and any(s.get("codec_type")=="video" and not s.get("disposition",{}).get("attached_pic") for s in probe["streams"]):
        raise ValueError("Expected audio-only M4A")
    if suffix=="mov" and fmt.get("tags",{}).get("major_brand","").strip()!="qt":
        raise ValueError("Expected a QuickTime MOV container")
    if key in MEDIA_AUDIO or key in MEDIA_VIDEO:
        rms_a, z1_a, z2_a = _audio_profile(p)
        if references is None:
            references = {}
        if "audio" not in references:
            references["audio"] = _audio_profile(LIB/"audio/shop.wav")
        _, z1_b, z2_b = references["audio"]
        if sum(rms_a) / len(rms_a) < 500:
            raise ValueError("audio is silent or too quiet")
        if abs(z1_a - z1_b) > 0.05 or abs(z2_a - z2_b) > 0.05 or z2_a <= z1_a:
            raise ValueError("audio pitch contour does not match ident")
        if key in MEDIA_AUDIO:
            return True
    if key in MEDIA_VIDEO:
        streams = probe["streams"]
        v = next((s for s in streams if s.get("codec_type") == "video"), None)
        if not v:
            raise ValueError("missing video stream")
        compare((v.get("width"), v.get("height")), (640, 360), "resolution")
        if not any(s.get("codec_type") == "audio" for s in streams):
            raise ValueError("missing audio stream")
        args = ("-an", "-vf", "fps=24,scale=32:18", "-pix_fmt", "gray", "-f", "rawvideo")
        a = _ffmpeg_decode(p, *args)
        if "video" not in references:
            references["video"] = _ffmpeg_decode(LIB/"video/shop.mp4", *args)
        b = references["video"]
        n = min(len(a), len(b))
        if n == 0 or abs(len(a) - len(b)) > len(b) * 0.15:
            raise ValueError("video duration mismatch")
        mae = sum(abs(x - y) for x, y in zip(a[:n], b[:n])) / n
        if mae > 14:
            raise ValueError(f"video frames differ (MAE {mae:.1f})")
        return True
    raise ValueError("Unknown media " + key)


def typed_rows(table):
    import pyarrow as pa
    compare(table.column_names,["id","name","cents"],"fields")
    if not pa.types.is_integer(table.schema.field("cents").type):
        raise ValueError("Expected integer cents")
    return [(r["id"],r["name"],r["cents"]) for r in table.to_pylist()]


def verify_analytics(key, p):
    expected = [("01", "Beacon Mug", 2300), ("02", "Jetty, Pin", 750)]
    if key == "data/products.parquet":
        import pyarrow.parquet as pq
        rows = typed_rows(pq.read_table(p))
        compare(rows, expected, "parquet rows")
        return True
    if key == "data/products.feather":
        import pyarrow.feather as pf
        rows = typed_rows(pf.read_table(p))
        compare(rows, expected, "feather rows")
        return True
    if key == "data/shop.duckdb":
        import duckdb
        conn = duckdb.connect(str(p), read_only=True)
        try:
            compare(conn.execute("SELECT table_type FROM information_schema.tables WHERE table_name='products'").fetchall(),[("BASE TABLE",)],"products")
            rows = conn.execute("SELECT id, name, cents FROM products ORDER BY rowid").fetchall()
            if not all(type(row[2]) is int for row in rows):
                raise ValueError("Expected integer cents")
            compare(rows, expected, "duckdb rows")
            return True
        finally:
            conn.close()
    raise ValueError("Unknown analytics file " + key)


def verify_file(mode, key, folder, *, references=None):
    p=folder/key
    limit = 5_000_000 if key in BINARY_KEYS else 2_000_000
    if not p.is_file() or p.stat().st_size>limit:
        raise ValueError("missing or oversized")
    if mode == "recover":
        if p.read_bytes()!=recovery_bytes(key):
            raise ValueError("Recovered bytes differ from manifest")
        return True
    if mode == "media_pack":
        return verify_media(key, p, references=references)
    if mode == "analytics":
        return verify_analytics(key, p)
    if key==DB:
        conn=sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1", uri=True)
        try:
            conn.set_progress_handler(lambda:1,200000)
            got=conn.execute("SELECT id,name,cents FROM products ORDER BY rowid").fetchall()
            expected=[(r["id"],r["name"],r["cents"]) for r in json.loads(target(mode,JSON))]
            compare(got, expected, "products")
            compare(conn.execute("PRAGMA quick_check").fetchone(), ("ok",), "database")
            return True
        finally:
            conn.close()
    if key==ZIP:
        with zipfile.ZipFile(p) as z:
            compare(sorted(z.namelist()), sorted(PACK), "members")
            for k in PACK:
                if z.getinfo(k).file_size >= 100000:
                    raise ValueError("Oversized member "+k)
                data=z.read(k)
                compare(data, (folder/k).read_bytes(), k+" bytes")
                compare(parse(k,data), parse(k,target(mode,k)), k)
            return True
    if key in COMPRESSED:
        module=COMPRESSED[key]
        with module.open(p,"rb") as archive:
            data=archive.read(100001)
        if len(data)>100000:
            raise ValueError("Oversized CSV")
        compare(data,(folder/SOURCE).read_bytes(),"current CSV bytes")
        compare(parse(SOURCE,data),parse(SOURCE,target(mode,SOURCE)),"CSV")
        return True
    if key == TAR:
        with tarfile.open(p, mode="r:") as tf:
            names = sorted(m.name for m in tf.getmembers() if m.isfile())
            compare(names, [JSON], "tar members")
            if len(tf.getmembers())!=1 or tf.getmember(JSON).size>100000:
                raise ValueError("Expected only one small JSON file")
            data = tf.extractfile(tf.getmember(JSON)).read()
            compare(data, (folder/JSON).read_bytes(), JSON+" bytes")
            compare(parse(JSON, data), parse(JSON, target(mode, JSON)), JSON)
            return True
    if key=="release/manifest.json":
        expected=json.dumps({k:(folder/k).stat().st_size for k in PACK},sort_keys=True)
    else:
        expected=parse(key,target(mode,key))
    compare(parse(key,p.read_bytes()),expected)
    return True


def grade(mode,folder,emit):
    groups=CASES[mode][1]
    allowed=set(files(mode))
    issues=[]
    try:
        check_paths(folder, allowed)
    except (OSError,ValueError) as exc:
        issues.append(str(exc))
    if not issues:
        for key in allowed-set(sum(groups.values(),[])):
            expected = recovery_bytes(key) if mode=="recover" else (LIB/key).read_bytes()
            if not (folder/key).is_file() or (folder/key).stat().st_size!=len(expected) or (folder/key).read_bytes()!=expected:
                issues.append("changed input "+key)
    # All formats share two masters. Decode each on demand for this grade only.
    references = {}
    passed=0
    for label,keys in groups.items():
        errors=issues.copy()
        if not errors:
            for key in keys:
                try:
                    if not verify_file(mode,key,folder,references=references):
                        errors.append(key)
                except Exception as exc:
                    reason = "missing "+Path(exc.filename).name if isinstance(exc,FileNotFoundError) else str(exc)
                    errors.append(key+" — "+" ".join(reason.split())[:180])
        emit(not errors,label+("  "+", ".join(errors) if errors else ""))
        passed+=int(not errors)
    return passed,len(groups)


def diff(mode,folder):
    check_paths(folder)
    changes={}
    expected=files(mode)
    allowed=set(expected)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        start(mode,base)
        for k in expected:
            p=folder/k
            limit = 5_000_000 if k in BINARY_KEYS else 2_000_000
            if p.exists() and p.stat().st_size>limit:
                raise ValueError("Oversized file "+k)
            a=(base/k).read_bytes() if (base/k).exists() else b""
            b=p.read_bytes() if p.is_file() else b""
            if k in BINARY_KEYS or mode=="recover":
                changes[k]=f"Binary change, {len(a)} to {len(b)} bytes" if a!=b else ""
            else:
                changes[k]="".join(difflib.unified_diff(a.decode(errors="replace").splitlines(True),
                    b.decode(errors="replace").splitlines(True),"Before","After",n=2))[:24000]
    for p in sorted(folder.rglob("*")):
        if p.is_file() and not ignored(p):
            key=p.relative_to(folder).as_posix()
            if key not in allowed:
                changes[key]=f"Unexpected file ({p.stat().st_size} bytes) — remove before grading"
    return changes

def audit(available_fn=None):
    catalog=json.loads((LIB/"catalog.json").read_bytes())
    actual={p.relative_to(LIB).as_posix() for p in LIB.rglob("*") if p.is_file()
            and "__pycache__" not in p.parts} - {"catalog.json","README.md"}
    if actual!=set(catalog):
        raise ValueError("Catalog does not match disk: "+str(actual ^ set(catalog)))
    for name,entry in catalog.items():
        if hashlib.sha256((LIB/name).read_bytes()).hexdigest()!=entry["sha256"]:
            raise ValueError("Changed fixture "+name)
        if not set(entry["inputs"])<=actual:
            raise ValueError("Missing dependency of "+name)
    print(f"PASS  {len(actual)} files and {sum(len(e['inputs']) for e in catalog.values())} dependency links")
    for mode in CASES:
        req = REQUIRES.get(mode, [])
        if available_fn and not available_fn(req):
            print(f"SKIP  {mode:12} (missing {', '.join(req)})")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            start(mode,folder)
            failed,total=grade(mode,folder,lambda *_:None)
            if failed!=0:
                raise ValueError("Unexpected starting score "+mode)
            if mode == "analytics":
                import duckdb, pyarrow as pa, pyarrow.feather as pf, pyarrow.parquet as pq
                tbl = pa.table({"id": ["01", "02"], "name": ["Beacon Mug", "Jetty, Pin"], "cents": [2300, 750]})
                pq.write_table(tbl, folder/"data/products.parquet")
                pf.write_feather(tbl, folder/"data/products.feather")
                (folder/"data/shop.duckdb").unlink(missing_ok=True)
                conn = duckdb.connect(str(folder/"data/shop.duckdb"))
                conn.execute("CREATE TABLE products (id VARCHAR, name VARCHAR, cents BIGINT)")
                conn.executemany("INSERT INTO products VALUES (?, ?, ?)", [("01", "Beacon Mug", 2300), ("02", "Jetty, Pin", 750)])
                conn.close()
            else:
                for key in files(mode):
                    p=folder/key
                    p.parent.mkdir(exist_ok=True,parents=True)
                    if key==DB:
                        p.unlink(missing_ok=True)
                        conn=sqlite3.connect(p)
                        conn.executescript(target(mode,"data/seed.sql").decode())
                        conn.close()
                    elif key==ZIP:
                        with zipfile.ZipFile(p,"w") as z:
                            for member in PACK:
                                z.writestr(member,target(mode,member))
                    else:
                        p.write_bytes(target(mode,key))
            passed,_=grade(mode,folder,lambda ok,msg:None if ok else print(msg))
            if passed!=total:
                raise ValueError("Reference failed "+mode)
            for label,keys in CASES[mode][1].items():
                key=keys[0]
                p=folder/key
                original=p.read_bytes()
                p.write_bytes(b"damaged")
                if mode=="media_pack":
                    try:
                        score=total if verify_file(mode,key,folder) else 0
                    except Exception:
                        score=0
                else:
                    score,_=grade(mode,folder,lambda *_:None)
                p.write_bytes(original)
                if score>=total:
                    raise ValueError("Missed broken group "+label)
            print(f"PASS  {mode:12} 0/{total} to {passed}/{total}   mutation checks passed")
