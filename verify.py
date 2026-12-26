"""Keep or Kill. Run from outside the agent workspace."""
import argparse
import contextlib
import importlib.util
import uuid
import scores
import gauntlet as ga
import lab
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "arena.bundle"
STARTS = {"ripple": "dd3ee1bc4f96c06014256388892a1191f7a8efdd",
          "speed": "e984aae2f611efde4fb129c5f8666cf62c045f7e"}
def default_runs():
    override = os.environ.get("KEEP_OR_KILL_RUNS", "").strip()
    return Path(override).expanduser() if override else Path.home() / "bench-runs"


RUNS = default_runs()
META = ROOT / ".run-meta"
BASE = STARTS["ripple"]
STARTS.update({m:ga.fingerprint(m) for m in ga.CASES})
STARTS.update({m:lab.fingerprint(m) for m in lab.CASES})


def capabilities():
    return {
        "git": bool(shutil.which("git")),
        "node": bool(shutil.which("node")),
        "ffmpeg": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
        "pillow": importlib.util.find_spec("PIL") is not None,
        "pyarrow": importlib.util.find_spec("pyarrow") is not None,
        "duckdb": importlib.util.find_spec("duckdb") is not None,
    }


def has_tools(requires):
    caps = capabilities()
    return all(caps.get(tool, False) for tool in requires)


def task(mode):
    if mode in ga.CASES:
        return ga.prompt(mode)
    if mode in lab.CASES:
        return lab.prompt(mode)
    return read(ROOT/f"{mode}.md").strip()


def prepare(mode, folder):
    if mode in ga.CASES:
        ga.start(mode, folder)
    elif mode in lab.CASES:
        lab.prepare(mode, folder)
    else:
        snapshot(STARTS[mode], folder)



def command(path, *args):
    result = subprocess.run(args, cwd=path, capture_output=True, timeout=10,
                            env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"))
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip().split('\n')[-1][:100] or "command failed")
    return result.stdout


def snapshot(commit, path):
    if not shutil.which("git"):
        raise ValueError("Git is required for Speedrun and Ripple. Install Git and ensure it is on PATH.")
    if hashlib.sha256(BUNDLE.read_bytes()).hexdigest() != "355b17cc054b5f364bfcd5e2ea46302597c272097e9b8587dcf7f2f2f1e7e540":
        raise ValueError("Restore the original arena.bundle")
    with tempfile.TemporaryDirectory() as tmp:
        command(tmp, "git", "clone", "-q", "--bare", BUNDLE, "seed")
        archive = command(Path(tmp)/"seed", "git", "archive", "--format=zip", commit)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            z.extractall(path)


def read(p):
    return p.read_text(encoding="utf-8-sig")


def same(actual, expected):
    if actual != expected:
        a, b = str(actual), str(expected)
        pos = next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), min(len(a), len(b)))
        start = max(0, pos - 10)
        raise ValueError(f"expected {b[start:pos+26]} | got {a[start:pos+26]}")


def rows(p):
    return list(csv.reader(io.StringIO(read(p))))


def config(p):
    return tomllib.loads(read(p))


def check_json(path, expected):
    same(json.dumps(json.loads(read(path)), sort_keys=True), json.dumps(expected, sort_keys=True))


def generate(folder):
    for name in ["playlist.json", "index.html"]:
        (folder/name).unlink(missing_ok=True)
    command(folder, sys.executable, "-B", "build.py")


def grade(mode, candidate, seed, emit=None):
    emit = emit or report
    marks = []
    def test(label, fn):
        try:
            fn()
            marks.append(True)
            emit(True, label)
        except Exception as exc:
            marks.append(False)
            emit(False, label + "  " + " ".join(str(exc).split())[:145])

    def stage(folder):
        for file in seed.iterdir():
            shutil.copyfile(candidate/file.name, folder/file.name)

    tracks = json.loads(read(seed/"playlist.json"))
    page = read(seed/"index.html")
    schema = config(seed/"release.toml")
    table = rows(seed/"takes.csv")
    if mode == "speed":
        test("Config points to takes.csv", lambda: same(config(candidate/"release.toml"), schema))
        test("CSV header and rows", lambda: same(rows(candidate/"takes.csv"), table))

        def exporter():
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                stage(folder)
                for name in ["README.md", "test_release.py", "playlist.json", "index.html"]:
                    same(read(folder/name), read(seed/name))
                for name in ["takes.csv", "release.toml"]:
                    if not all(marks):
                        shutil.copyfile(seed/name, folder/name)
                generate(folder)
                check_json(folder/"playlist.json", tracks)
                same(read(folder/"index.html"), page)
                command(folder, sys.executable, "-B", "-m", "unittest")
                alternate(folder, "seconds")
        test("Exporter, rendered page and regression tests", exporter)
    else:
        schema["release"]["duration_field"] = "duration_ms"
        table[0][2] = "duration_ms"
        for row in table[1:]:
            row[2] = str(int(row[2]) * 1000)
        for item in tracks:
            item["duration_ms"] = item.pop("seconds") * 1000
        test("CSV migration including private row", lambda: same(rows(candidate/"takes.csv"), table))
        test("TOML schema", lambda: same(config(candidate/"release.toml"), schema))
        test("Saved public playlist", lambda: check_json(candidate/"playlist.json", tracks))

        def rebuild():
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                stage(folder)
                generate(folder)
                check_json(folder/"playlist.json", tracks)
                same(read(folder/"index.html"), page)
                same(read(candidate/"index.html"), page)
        test("Clean rebuild and unchanged HTML", rebuild)

        def variant():
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                stage(folder)
                alternate(folder, "duration_ms")
        test("Alternate path, escaping and millisecond boundary", variant)

        def regression():
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                stage(folder)
                command(folder, sys.executable, "-B", "-m", "unittest")
                for key, value in [("duration_ms", 65), ("seconds", 65)]:
                    bad = [dict(x) for x in tracks]
                    del bad[0]["duration_ms"]
                    bad[0][key] = value
                    (folder/"playlist.json").write_text(json.dumps(bad), encoding="utf-8")
                    proc = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=folder,
                                          capture_output=True, timeout=10)
                    if proc.returncode == 0:
                        raise ValueError("test missed invalid first track")
        test("Unit test catches wrong value and old key", regression)

        def docs():
            text = read(candidate/"README.md").lower()
            for word in ["duration_ms", "milliseconds", "65000", "1:05"]:
                if word not in text:
                    raise ValueError("missing " + word)
        test("Documented units and example", docs)
    return sum(marks), len(marks)


def alternate(folder, key):
    # Change both input settings while preserving the public JSON contract.
    field = "elapsed"
    (folder/"release.toml").write_text(
        f'[release]\nsource = "night.csv"\nduration_field = "{field}"\n', encoding="utf-8")
    value = 59999 if key == "duration_ms" else 59
    data = f'id,title,{field},public\n07,"A & B, <East>",{value},yes\n02,Secret,0,no\n'
    (folder/"night.csv").write_text(data, encoding="utf-8")
    generate(folder)
    check_json(folder/"playlist.json", [{"id":"07", "title":"A & B, <East>", key:value}])
    text = read(folder/"index.html")
    if "A &amp; B, &lt;East&gt; <time>0:59</time>" not in text or "Secret" in text or text.count("<li>") != 1:
        raise ValueError("check alternate page, escaping and floor division")


def report(ok, line, summary=False):
    prefix = "" if summary else ("PASS  " if ok else "FAIL  ")
    if sys.stdout.isatty() and "NO_COLOR" not in os.environ:
        if os.name == "nt":
            os.system("")
        print(("\033[92m" if ok else "\033[91m") + prefix + line + "\033[0m")
    else:
        print(prefix + line)


TIDE = {
    "speed": ("Speedrun", "Medium", ["Config path", "CSV schema", "Exporter & tests"]),
    "ripple": ("Ripple", "Hard", ["CSV migration", "Configuration", "Public playlist",
                                   "HTML rebuild", "Edge cases", "Regression tests", "Documentation"])
}


def catalog(include_runtime=True):
    caps = capabilities() if include_runtime else {}
    modes={}
    for mode, start in STARTS.items():
        if mode in ga.CASES:
            tier,groups,_ = ga.CASES[mode]
            title,labels = ga.TITLES[mode],list(groups)
            suite,engine,requires = "pier-shop","gauntlet",list(ga.REQUIRES.get(mode,[]))
        elif mode in lab.CASES:
            title,tier,labels = lab.TITLES[mode],lab.TIERS[mode],list(lab.LABELS[mode])
            suite,engine,requires = "tide-lab","lab",list(lab.REQUIRES.get(mode,[]))
        else:
            title,tier,labels = TIDE[mode]
            suite,engine,requires = "tide-code","tide",["git"]
        entry = dict(title=title,tier=tier,suite=suite,engine=engine,requires=requires,
                     labels=labels,prompt=task(mode),start=start)
        if include_runtime:
            missing = [tool for tool in requires if not caps.get(tool, False)]
            entry["available"] = not missing
            entry["missing_tools"] = missing
        modes[mode]=entry
    return modes


def revision():
    # Stable across Git clones, extracted ZIPs, CRLF conversion, and optional tool availability.
    digest=hashlib.sha256(json.dumps(catalog(include_runtime=False),sort_keys=True).encode())
    for key in ("verify.py","gauntlet.py","scores.py","lab.py","library/catalog.json","baseline.json"):
        digest.update(read(ROOT/key).encode())
    return digest.hexdigest()


REVISION=revision()


def runs_root():
    base = Path(RUNS).expanduser()
    if base.exists() and ga.linked(base):
        raise ValueError("Workspace root cannot be a symlink or junction: " + str(base))
    resolved = base.resolve()
    repo = ROOT.resolve()
    if resolved == repo or resolved.is_relative_to(repo) or repo.is_relative_to(resolved):
        raise ValueError("Workspace root must be outside the repository. Set KEEP_OR_KILL_RUNS to an external folder.")
    return base


def meta_path(base, name):
    scope = hashlib.sha256(os.path.normcase(str(base.resolve())).encode("utf-8")).hexdigest()[:12]
    return META / f"{scope}-{name}.json"


def new_run(mode):
    if mode in TIDE and not shutil.which("git"):
        raise ValueError("Install Git to create a Speedrun or Ripple workspace.")
    base = runs_root()
    base.mkdir(parents=True, exist_ok=True)
    i=1
    while True:
        folder=base/f"{mode}-{i:03}"
        try:
            folder.mkdir()
            break
        except FileExistsError:
            i+=1
    prepare(mode,folder)
    META.mkdir(parents=True, exist_ok=True)
    meta=dict(start=STARTS[mode],revision=REVISION,run_key=uuid.uuid4().hex)
    meta_path(base,folder.name).write_text(json.dumps(meta),encoding="utf8")
    return folder


def evaluate(name):
    mode=name.split("-")[0]
    if mode not in STARTS or not re.fullmatch(r"[a-z][a-z0-9_]*-[0-9]+",name):
        raise ValueError("Invalid run ID")
    base = runs_root()
    folder=base/name
    if not folder.is_dir() or ga.linked(folder) or folder.resolve().parent!=base.resolve():
        raise ValueError("Unknown or linked workspace")
    sidecar=meta_path(base,name)
    if not sidecar.is_file():
        sidecar=base/(name+".json")
    meta=json.loads(sidecar.read_bytes()) if sidecar.is_file() else {}
    if meta and (meta["start"]!=STARTS[mode] or meta["revision"]!=REVISION):
        raise ValueError("Benchmark changed since this run was created. Start a fresh run.")
    entry = catalog()[mode]
    if not entry["available"]:
        raise ValueError(f"Missing required tools for {mode}: {', '.join(entry['missing_tools'])}")
    checks=[]
    def collect(ok,line):
        checks.append((ok,line))
    if mode in ga.CASES:
        score,total=ga.grade(mode,folder,collect)
    elif mode in lab.CASES:
        score,total=lab.grade(mode,folder,collect)
    else:
        ga.check_paths(folder)
        with tempfile.TemporaryDirectory() as tmp:
            seed=Path(tmp)
            snapshot(BASE,seed)
            for f in seed.iterdir():
                p=folder/f.name
                if p.exists() and p.stat().st_size>1_000_000:
                    raise ValueError("Oversized file "+p.name)
            score,total=grade(mode,folder,seed,collect)
    labels=entry["labels"]
    if total!=len(labels):
        raise ValueError("Check labels and grading results disagree")
    return dict(run=name,mode=mode,score=score,total=total,verdict="KEEP" if score==total else "KILL",
                revision=REVISION,start=meta.get("start","untracked"),run_key=meta.get("run_key","legacy"),
                checks=[dict(label=label,passed=ok,detail=line) for label,(ok,line) in zip(labels,checks)])


def audit_tide(available_fn=None):
    if available_fn and not available_fn(["git"]):
        print("SKIP  speed, ripple (missing git)")
        return
    for mode in TIDE:
        with tempfile.TemporaryDirectory() as tmp:
            seed,folder=Path(tmp)/"seed",Path(tmp)/"candidate"
            snapshot(BASE,seed)
            prepare(mode,folder)
            quiet=lambda *_:None
            if grade(mode,folder,seed,quiet)[0]!=0:
                raise ValueError(mode+" accepted a broken start")
            if mode=="speed":
                shutil.copytree(seed,folder,dirs_exist_ok=True)
            else:
                def edit(file,*pairs):
                    content=read(folder/file)
                    for old,new in pairs:
                        content=content.replace(old,new)
                    (folder/file).write_text(content,encoding="utf8")
                edit("release.toml",("seconds","duration_ms"))
                rows_csv=rows(folder/"takes.csv")
                rows_csv[0][2]="duration_ms"
                for row in rows_csv[1:]:
                    row[2]=str(int(row[2])*1000)
                with (folder/"takes.csv").open("w",encoding="utf8",newline="") as f:
                    csv.writer(f).writerows(rows_csv)
                edit("build.py",('"seconds"','"duration_ms"'),('track["duration_ms"],','track["duration_ms"] // 1000,'))
                edit("test_release.py",('"seconds": 65','"duration_ms": 65000'))
                (folder/"README.md").write_text("duration_ms in milliseconds. 65000 displays as 1:05.")
                generate(folder)
            score,total=grade(mode,folder,seed,quiet)
            if score!=total:
                raise ValueError(mode+" reference failed")
            key = "seconds" if mode == "speed" else "duration_ms"
            exporter = folder/"build.py"
            original = read(exporter)
            hardcoded = original.replace('config["duration_field"]', repr(key))
            if original == hardcoded:
                raise ValueError(mode+" duration mutation did not apply")
            exporter.write_text(hardcoded, encoding="utf-8")
            if grade(mode,folder,seed,quiet)[0] >= total:
                raise ValueError(mode+" accepted a hardcoded duration field")
            exporter.write_text("raise ValueError()")
            if grade(mode,folder,seed,quiet)[0]>=total:
                raise ValueError(mode+" missed broken exporter")
            print(f"PASS  {mode}   0/{total} to {total}/{total}   mutation checks passed")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("item",help="list, audit, new or a run ID like speed-001")
    parser.add_argument("mode",nargs="?",choices=STARTS)
    parser.add_argument("--json",action="store_true",help="write one machine-readable result")
    for field in ("model","tool","plan","notes","reason","date"):
        parser.add_argument("--"+field)
    parser.add_argument("--seconds",type=float)
    parser.add_argument("--corrected",type=float,help="adjusted seconds, requires --reason if changed")
    parser.add_argument("--fixes",type=int)
    args=parser.parse_args()
    def output(payload):
        print(json.dumps(payload,ensure_ascii=True))
    def fail(message):
        if args.json:
            output({"error":message})
            return 2
        parser.error(message)
    if args.mode and args.item!="new":
        return fail("only new takes a mode")
    if args.item=="audit":
        with contextlib.redirect_stdout(io.StringIO()) as captured:
            ga.audit(has_tools)
            audit_tide(has_tools)
            lab.audit(has_tools)
        lines=captured.getvalue().splitlines()
        if args.json:
            output(dict(revision=REVISION,capabilities=capabilities(),audit=lines))
        else:
            print(*lines,sep="\n")
        return 0
    if args.item=="list":
        if args.json:
            output(dict(revision=REVISION,capabilities=capabilities(),challenges=catalog()))
        else:
            for mode,entry in catalog().items():
                n=len(entry["labels"])
                req = f"  [requires {', '.join(entry['requires'])}]" if entry["requires"] else ""
                status = " (missing: " + ", ".join(entry["missing_tools"]) + ")" if entry["missing_tools"] else ""
                print(f"{mode:14} {entry['suite']:10} {entry['tier']:11} {n:2} check{'s' if n!=1 else ' '}{req}{status}")
        return 0
    if args.item=="new":
        if not args.mode:
            return fail("choose a challenge from python verify.py list")
        try:
            folder=new_run(args.mode)
        except (OSError,ValueError) as exc:
            return fail(str(exc))
        if args.json:
            output(dict(run=folder.name,workspace=str(folder),mode=args.mode,revision=REVISION,**catalog()[args.mode]))
        else:
            print("Workspace  "+str(folder))
            print(task(args.mode))
            print("python verify.py "+folder.name)
        return 0
    options={k:v for k,v in vars(args).items() if k not in ("item","mode","json") and v is not None}
    if options and not {"model","seconds","fixes"}<=options.keys():
        return fail("logging requires --model NAME --seconds N --fixes N")
    if "date" in options:
        options["day"]=options.pop("date")
    try:
        result=evaluate(args.item)
        if options:
            result["saved"]=scores.log(result,**options)
    except (OSError,ValueError,TypeError) as exc:
        return fail(str(exc))
    if args.json:
        output(result)
    else:
        print(f"KEEP OR KILL / {args.item} / {result['start'][:10]} / grader {REVISION[:10]}")
        for check in result["checks"]:
            report(check["passed"],check["detail"])
        report(result["verdict"]=="KEEP",f"{result['score']}/{result['total']} checks passed  |  {result['verdict']}",True)
    return int(result["verdict"]!="KEEP")


if __name__=="__main__":
    sys.exit(main())
