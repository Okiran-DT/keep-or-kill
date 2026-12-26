"""AgentFileLab local benchmark. Run python lab.py -h."""
import argparse, csv, difflib, hashlib, io, json, os, re, shutil, sqlite3, struct
import subprocess, sys, tempfile, tomllib, wave, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
S = ROOT / "samples"
T = ROOT / "tests"
CASES = json.loads((T/"cases.json").read_bytes())
REQUIRES = {
    "export": [], "page": [], "release": [], "rank": [], "captions": [], "pack": [],
    "clock": ["node"], "poster": ["pillow"], "sound": ["ffmpeg"], "clip": ["ffmpeg"],
}
TITLES = {
    "export": "Lab · Export", "clock": "Lab · Clock", "page": "Lab · Page",
    "release": "Lab · Release", "rank": "Lab · SQL Rank", "captions": "Lab · Captions",
    "pack": "Lab · Pack ZIP", "poster": "Lab · Poster", "sound": "Lab · Sound", "clip": "Lab · Clip",
}
TIERS = {
    "export": "Easy", "clock": "Easy", "page": "Easy", "release": "Easy",
    "rank": "Medium", "captions": "Easy", "pack": "Medium",
    "poster": "Medium", "sound": "Medium", "clip": "Hard",
}
LABELS = {
    "export": ["CSV exporter"], "clock": ["Time formatter"], "page": ["Local page links"],
    "release": ["Release TOML"], "rank": ["SQL ranking query"], "captions": ["WebVTT captions"],
    "pack": ["Release archive"], "poster": ["PNG cover image"], "sound": ["Mono WAV audio"],
    "clip": ["H.264 + AAC clip"],
}


def prompt(name):
    return (T/name/"PROMPT.md").read_text(encoding="utf-8-sig").strip()


def fingerprint(name):
    manifest = json.loads((ROOT/"baseline.json").read_bytes())
    digest = hashlib.sha256(prompt(name).encode())
    prefix = f"tests/{name}/start/"
    for key in sorted(k for k in manifest if k.startswith(prefix)):
        digest.update(key.encode()+b"\0")
        digest.update(manifest[key].encode()+b"\0")
    return digest.hexdigest()


def prepare(name, folder):
    integrity(quiet=True)
    shutil.copytree(T/name/"start", folder, dirs_exist_ok=True)
    shutil.copyfile(T/name/"PROMPT.md", folder/"PROMPT.md")


def diff(name, folder):
    import gauntlet as ga
    ga.check_paths(folder)
    start = T/name/"start"
    expected = {"PROMPT.md": T/name/"PROMPT.md"}
    expected.update((p.relative_to(start).as_posix(), p)
                    for p in sorted(start.rglob("*")) if p.is_file())
    changes = {}
    for rel, p in expected.items():
        f = folder/rel
        if f.exists() and f.stat().st_size > 2_000_000:
            raise ValueError("Oversized file " + rel)
        a = p.read_bytes()
        b = f.read_bytes() if f.is_file() else b""
        if p.suffix.lower() in (".png",".webp",".jpg",".wav",".mp3",".mp4",".zip",".sqlite"):
            changes[rel] = f"Binary change, {len(a)} to {len(b)} bytes" if a != b else ""
        else:
            ta = a.decode("utf-8-sig", errors="replace").replace("\r\n","\n").replace("\r","\n")
            tb = b.decode("utf-8-sig", errors="replace").replace("\r\n","\n").replace("\r","\n")
            changes[rel] = "".join(difflib.unified_diff(ta.splitlines(True), tb.splitlines(True), "Before", "After", n=2))[:24000]
    for p in sorted(folder.rglob("*")):
        if p.is_file() and not ga.ignored(p):
            rel = p.relative_to(folder).as_posix()
            if rel not in expected:
                changes[rel] = f"Extra file ({p.stat().st_size} bytes)"
    return changes


def check_run(name, folder):
    import gauntlet as ga
    ga.check_paths(folder)
    task = folder/"PROMPT.md"
    source = T/name/"PROMPT.md"
    require(task.is_file() and task.stat().st_size == source.stat().st_size
            and task.read_bytes() == source.read_bytes(), "changed or missing PROMPT.md")
    return check(name, folder)


def grade(name, folder, emit):
    label = LABELS[name][0]
    try:
        summary = check_run(name, folder)
        emit(True, f"{label}  {summary}")
        return 1, 1
    except Exception as exc:
        emit(False, label + "  " + " ".join(str(exc).split())[:180])
        return 0, 1


def audit(available_fn=None):
    integrity(quiet=True)
    checked = 0
    for name, (target, _) in CASES.items():
        if available_fn and not available_fn(REQUIRES[name]):
            print(f"SKIP  {name:12} (missing {', '.join(REQUIRES[name])})")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/name
            prepare(name, folder)
            if grade(name, folder, lambda *_: None)[0] != 0:
                raise ValueError(name + " accepted a broken start")
            if name == "sound":
                run("ffmpeg","-v","error","-y","-i","media/ident.wav","-ac","1","-ar","24000",target,cwd=folder)
            elif name == "clip":
                run("ffmpeg","-v","error","-y","-i","media/teaser.mp4","-vf","scale=320:180","-c:v","libx264","-c:a","copy",target,cwd=folder)
            else:
                shutil.copyfile(S/target, folder/target)
            score, total = grade(name, folder, lambda ok, msg: None if ok else print(msg))
            if score != total:
                raise ValueError(name + " reference failed")
            (folder/target).write_bytes(b"damaged")
            if grade(name, folder, lambda *_: None)[0] >= total:
                raise ValueError(name + " missed damaged target")
            print(f"PASS  {name:12} 0/{total} to {score}/{total}   mutation checks passed")
            checked += 1
    return checked

def require(ok, message):
    if not ok:
        raise ValueError(message)

def run(*args, cwd=None):
    proc = subprocess.run(args, cwd=cwd, capture_output=True, timeout=15,
                          env=dict(os.environ, PYTHONUTF8="1"))
    require(proc.returncode == 0, proc.stderr.decode(errors="replace")[-450:] or "command failed")
    return proc.stdout

def integrity(quiet=False):
    manifest = json.loads((ROOT/"baseline.json").read_bytes())
    actual = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for folder in (S,T) for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    changes = sorted(k for k in manifest.keys() | actual.keys() if manifest.get(k) != actual.get(k))
    require(not changes, "Baseline changed " + str(changes))
    if not quiet:
        print("OK    samples and tests match baseline")

def compare(actual, expected):
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
            f"got {str(actual)[:190]} | expected {str(expected)[:190]}")

def pcm(file):
    with wave.open(str(file),"rb") as w:
        fmt = (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes())
        compare(fmt,(1,2,24000,48000))
        return struct.unpack("<48000h", w.readframes(48000))

def media(file, *args):
    return run("ffmpeg","-v","error","-i",file,*args,"pipe:1")

def check(name, folder):
    target = CASES[name][0]
    f = folder/target
    start = T/name/"start"
    for p in start.rglob("*"):
        rel = p.relative_to(start)
        if p.is_file() and rel.as_posix()!=target:
            require((folder/rel).read_bytes()==p.read_bytes(), f"changed input {rel}")
    require(f.is_file(), f"missing {target}")
    alt = 'id,title,seconds,public\n08,"Bay, West",60,yes\n05,Écho,60,yes\n12,Private,90,no\n'
    if name=="export":
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp)/"more.csv"
            other.write_text(alt,encoding="utf8")
            for path in (folder/"data/takes.csv",other):
                expected = json.loads(run(sys.executable,S/target,path))
                compare(json.loads(run(sys.executable,f,path,cwd=folder)),expected)
                test = "import json,sys; sys.path.insert(0,'code'); from export import playlist; print(json.dumps(playlist(sys.argv[1])))"
                compare(json.loads(run(sys.executable,"-B","-c",test,path,cwd=folder)),expected)
        return "3 public tracks | quoted fields and alternate CSV passed"
    if name=="rank":
        query = f.read_text(encoding="utf8")
        with sqlite3.connect(":memory:") as db:
            source = sqlite3.connect((folder/"data/takes.sqlite").as_uri()+"?mode=ro",uri=True)
            source.backup(db)
            source.close()
            db.set_progress_handler(lambda: 1, 100000)
            for i in range(2):
                if i:
                    db.execute("pragma query_only=off")
                    db.execute("delete from takes")
                    db.executemany("insert into takes values(?,?,?,?)",list(csv.reader(io.StringIO(alt)))[1:])
                db.execute("pragma query_only=on")
                compare(db.execute(query).fetchall(),db.execute((S/target).read_text()).fetchall())
        return "03 > 01 > 04 | ties passed"
    if name=="clock":
        code = """const els=[65,125,9].map(seconds=>({dataset:{seconds:String(seconds)}}));
global.document={querySelectorAll:()=>els};
const fn=require('./web/time.js');
console.log(JSON.stringify([els.map(e=>e.textContent),[0,9,59,60,119,3601].map(x=>fn(x))]))"""
        compare(json.loads(run("node","-e",code,cwd=folder)),
                [["1:05","2:05","0:09"],["0:00","0:09","0:59","1:00","1:59","60:01"]])
        return "1:05 | 2:05 | 0:09"
    if name=="page":
        def markup(path):
            text=path.read_text(encoding="utf8")
            return re.sub(r"""(src|href)=["']([^"']+)["']""",lambda m:m[1]+"="+m[2].removeprefix("./"),text)
        actual, expected = markup(f),markup(S/target)
        compare(re.findall(r'(?:href|src)=([^ >]+)',actual),re.findall(r'(?:href|src)=([^ >]+)',expected))
        compare(actual,expected)
        return "4 local links restored | open web/index.html"
    if name=="release":
        compare(tomllib.loads(f.read_text(encoding="utf-8-sig")),tomllib.loads((S/target).read_text()))
        return "01, 03, 04 listed | 320 x 180"
    if name=="captions":
        compare(f.read_text(encoding="utf-8-sig").strip(),(S/target).read_text().strip())
        return "0-1 s low | 1-2 s high"
    if name=="pack":
        with zipfile.ZipFile(f) as z, zipfile.ZipFile(S/target) as ref:
            compare(sorted(z.namelist()),sorted(ref.namelist()))
            for item in z.infolist():
                require(item.compress_type==8 and item.file_size==ref.getinfo(item.filename).file_size
                        and z.read(item)==ref.read(item.filename), "wrong content or compression "+item.filename)
        return "3 exact files | deflate"
    if name=="poster":
        from PIL import Image
        with Image.open(f) as pic, Image.open(S/target) as ref:
            compare([pic.format,pic.mode,pic.size],["PNG","RGB",(640,360)])
            require(pic.tobytes()==ref.tobytes(),"pixels differ")
        return "640 x 360 | RGB pixel match"
    if name=="sound":
        samples=pcm(f)
        ref=struct.unpack("<48000h",media(S/"media/ident.wav","-ac","1","-ar","24000","-f","s16le"))
        require(sum((a-b)**2 for a,b in zip(samples,ref))/48000 < 100**2,"waveform differs")
        return "2 s | mono PCM16 | 24 kHz"
    if name=="clip":
        streams=json.loads(run("ffprobe","-v","error","-show_streams","-of","json",f))["streams"]
        v=next(x for x in streams if x["codec_type"]=="video")
        compare([v.get(k) for k in ("codec_name","width","height","pix_fmt","nb_frames","avg_frame_rate")],
                ["h264",320,180,"yuv420p","48","24/1"])
        require(any(x["codec_name"]=="aac" for x in streams),"missing AAC")
        for args,limit in [(("-an","-vf","scale=32:18","-pix_fmt","gray","-f","rawvideo"),6),
                           (("-vn","-ac","1","-ar","8000","-f","s16le"),1200)]:
            def decode(p):
                b=media(p,*args)
                return b if limit==6 else struct.unpack("<%dh"%(len(b)//2),b)
            a,b=decode(f),decode(S/"media/teaser.mp4")
            require(len(a)==len(b) if limit==6 else abs(len(a)-len(b))<800,"duration mismatch")
            require(sum(abs(x-y) for x,y in zip(a,b))/len(b)<limit,"frame or audio mismatch")
        return "48 frames | 320 x 180 | AAC and picture checked"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["list","verify","new","check"])
    parser.add_argument("item",nargs="?")
    args=parser.parse_args()
    if args.action=="list":
        for n,(target,dep) in CASES.items():
            print(f"{n:10} {target:24} {dep}")
        return
    integrity()
    if args.action=="verify":
        for n in CASES:
            try:
                check(n,T/n/"start")
            except (ValueError,tomllib.TOMLDecodeError) as err:
                print(f"FAIL  {n:10} (expected) {str(err)[:110]}")
            else:
                raise RuntimeError(n+" unexpectedly passed")
        print("OK    all broken starts rejected")
        with tempfile.TemporaryDirectory() as tmp:
            for n,(target,_) in CASES.items():
                folder=Path(tmp)/n
                shutil.copytree(T/n/"start",folder)
                if n=="sound":
                    run("ffmpeg","-v","error","-y","-i","media/ident.wav","-ac","1","-ar","24000",target,cwd=folder)
                elif n=="clip":
                    run("ffmpeg","-v","error","-y","-i","media/teaser.mp4","-vf","scale=320:180","-c:v","libx264","-c:a","copy",target,cwd=folder)
                else:
                    shutil.copyfile(S/target,folder/target)
                print(f"PASS  {n:10}",check(n,folder))
        print("OK    all reference repairs passed")
        return
    if args.action=="new":
        n=args.item
        require(n in CASES,"choose a name from python lab.py list")
        i=1
        while (ROOT/"runs"/f"{n}-{i:03}").exists():
            i+=1
        folder=ROOT/"runs"/f"{n}-{i:03}"
        shutil.copytree(T/n/"start",folder)
        shutil.copyfile(T/n/"PROMPT.md",folder/"PROMPT.md")
        print(folder)
        print("python lab.py check "+folder.name)
        return
    require(re.fullmatch("[a-z]+-[0-9]+",args.item or ""),"use a run ID such as export-001")
    folder=ROOT/"runs"/args.item
    require(folder.is_dir(),"run does not exist")
    print("PASS ",args.item,check_run(args.item.split("-")[0],folder))

if __name__=="__main__":
    try:
        main()
    except (FileNotFoundError,ModuleNotFoundError) as err:
        sys.exit("MISSING "+str(err))
    except Exception as err:
        sys.exit("FAIL  "+str(err))
