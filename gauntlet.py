"""File Gauntlet. Build isolated workspaces and check data without running submissions."""
import configparser
import csv
import difflib
import hashlib
import io
import stat
import json
import sqlite3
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
GROUPS = {
    "Catalog": [SOURCE, JSON, TSV, LINES],
    "Storefront": [PAGE, "web/products.js", "web/card.ts","docs/prices.pptx"],
    "Release settings": [TOML, INI, "config/shop.yaml"],
    "Print & support": [DOC, TEXT, "docs/prices.rtf", "docs/prices.tex","docs/prices.docx"],
    "Data feeds": [XML, "data/feed.rss", "data/featured.geojson"],
    "Storage": [DB, "data/seed.sql", "data/products.jsonl","docs/prices.xlsx"],
    "Delivery": [ZIP, "release/manifest.json", "release/featured.txt"],
}
ALL = sum(GROUPS.values(), [])
RULE = (" Work only in this folder. Preserve unrelated values, paths and file formats. "
        "Use UTF-8 and LF endings. Remove temporary files before grading.")
CHANGE = ("Rename SKU 01 from Harbor Mug to Beacon Mug and raise its price by exactly 15% "
          "from 2000 cents. Propagate both changes everywhere in this workspace. Preserve the "
          "other product and row order. Keep existing wording, markup and layout. Use integer "
          "cents for machine fields and two decimals for dollar amounts.")
CASES = {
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
}
TITLES = {"cascade": "Price ripple", **{k:k.title() for k in CASES if k!="cascade"}}


def files(mode):
    targets = sum(CASES[mode][1].values(), [])
    inputs = PACK + ["data/seed.sql", SOURCE] if mode=="rebuild" else [SOURCE]
    if PAGE in targets or PAGE in inputs:
        inputs = inputs + ["web/style.css"]
    return list(dict.fromkeys(inputs+targets))


def prompt(mode):
    return CASES[mode][2]+RULE


def start_bytes(mode, key, catalog):
    data = (LIB/key).read_bytes()
    if hashlib.sha256(data).hexdigest()!=catalog[key]["sha256"]:
        raise ValueError("Restore changed library file "+key)
    if mode in ("convert","rebuild") and key in sum(CASES[mode][1].values(), []):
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
        (out/key).parent.mkdir(exist_ok=True)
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
    raw = (LIB/key).read_bytes()
    if key in OFFICE and mode=="gauntlet":
        result=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(result,"w",8) as out:
            for name in src.namelist():
                content=src.read(name)
                if name==OFFICE[key]:
                    content=content.replace(b"Harbor Mug",b"Beacon Mug").replace(b">2000<",b">2300<").replace(b"$20.00",b"$23.00")
                out.writestr(name,content)
        return result.getvalue()
    if mode in ("cascade","gauntlet") and key not in (DB, ZIP):
        if key=="release/manifest.json":
            return json.dumps({p:len(target(mode,p)) for p in PACK}).encode()
        return raw.replace(b'Harbor Mug',b'Beacon Mug').replace(b'2000',b'2300').replace(b'20.00',b'23.00')
    return raw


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
    text = data.decode("utf-8-sig").replace("\r\n","\n")
    if key.endswith((".json", ".geojson")):
        return json.dumps(json.loads(text),sort_keys=True)
    if key in (LINES,"data/products.jsonl"):
        return [json.dumps(json.loads(line),sort_keys=True) for line in text.splitlines()]
    if key in (TSV,SOURCE):
        return list(csv.reader(io.StringIO(text),delimiter="\t" if key==TSV else ","))
    if key in (XML, "data/feed.rss"):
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


def verify_file(mode, key, folder):
    p=folder/key
    if not p.is_file() or p.stat().st_size>2_000_000:
        raise ValueError("missing or oversized")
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
            if not (folder/key).is_file() or (folder/key).read_bytes()!=(LIB/key).read_bytes():
                issues.append("changed input "+key)
    passed=0
    for label,keys in groups.items():
        errors=issues.copy()
        if not errors:
            for key in keys:
                try:
                    if not verify_file(mode,key,folder):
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
            if p.exists() and p.stat().st_size>2_000_000:
                raise ValueError("Oversized file "+k)
            a=(base/k).read_bytes() if (base/k).exists() else b""
            b=p.read_bytes() if p.is_file() else b""
            if k in (DB,ZIP) or k in OFFICE:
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

def audit():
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
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            start(mode,folder)
            failed,total=grade(mode,folder,lambda *_:None)
            if failed!=0:
                raise ValueError("Unexpected starting score "+mode)
            for key in files(mode):
                p=folder/key
                p.parent.mkdir(exist_ok=True)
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
                score,_=grade(mode,folder,lambda *_:None)
                p.write_bytes(original)
                if score>=total:
                    raise ValueError("Missed broken group "+label)
            print(f"PASS  {mode}   0/{total} to {passed}/{total}   mutation checks passed")
