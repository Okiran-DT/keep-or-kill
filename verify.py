"""Keep or Kill. Run from outside the agent workspace."""
import argparse
import gauntlet as ga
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
RUNS = ROOT / "runs"
BASE = STARTS["ripple"]
STARTS.update({m:ga.fingerprint(m) for m in ga.CASES})


def task(mode):
    return ga.prompt(mode) if mode in ga.CASES else read(ROOT/f"{mode}.md").strip()


def prepare(mode, folder):
    if mode in ga.CASES:
        ga.start(mode, folder)
    else:
        snapshot(STARTS[mode], folder)



def command(path, *args):
    result = subprocess.run(args, cwd=path, capture_output=True, timeout=10,
                            env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"))
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip().split('\n')[-1][:100] or "command failed")
    return result.stdout


def snapshot(commit, path):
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
    schema = read(folder/"release.toml")
    if "takes.csv" not in schema:
        raise ValueError("missing takes.csv source")
    (folder/"release.toml").write_text(schema.replace("takes.csv", "night.csv"), encoding="utf-8")
    value = 59999 if key == "duration_ms" else 59
    data = f'id,title,{key},public\n07,"A & B, <East>",{value},yes\n02,Secret,0,no\n'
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


def ensure_board():
    board = ROOT / "leaderboard.csv"
    if not board.exists():
        shutil.copyfile(ROOT / "leaderboard.example.csv", board)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("item", help="list, audit, new or a run ID like speed-001")
    parser.add_argument("mode", nargs="?", choices=STARTS)
    parser.add_argument("--model")
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--fixes", type=int)
    args = parser.parse_args()
    if args.item=="audit":
        ga.audit()
        return 0
    if args.item=="list":
        for mode in STARTS:
            tier,groups,_=ga.CASES.get(mode,("Medium" if mode=="speed" else "Hard",range(3 if mode=="speed" else 7),""))
            unit = "check" if len(groups)==1 else "checks"
            print(f"{mode:12} {tier:12} {len(groups)} {unit}")
        return 0
    if args.item == "new":
        if not args.mode:
            parser.error("choose a challenge from python verify.py list")
        RUNS.mkdir(exist_ok=True)
        i = 1
        while (RUNS/f"{args.mode}-{i:03}").exists():
            i += 1
        folder = RUNS/f"{args.mode}-{i:03}"
        prepare(args.mode,folder)
        print("Workspace  runs/" + folder.name)
        print(task(args.mode))
        print("python verify.py " + folder.name)
        return 0
    if not re.fullmatch(r"[a-z]+-[0-9]+", args.item) or args.mode or args.item.split("-")[0] not in STARTS:
        parser.error("use new speed, new ripple or a run ID")
    mode = args.item.split("-")[0]
    folder = RUNS/args.item
    if not folder.is_dir():
        parser.error("unknown run")
    print(f"KEEP OR KILL / {args.item} / {STARTS[mode][:10]}")
    if mode in ga.CASES:
        score,total=ga.grade(mode,folder,report)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            seed = Path(tmp)
            snapshot(BASE, seed)
            score, total = grade(mode, folder, seed)
    verdict = "KEEP" if score == total else "KILL"
    report(score == total, f"{score}/{total} checks passed  |  {verdict}", True)
    if any(x is not None for x in (args.model, args.seconds, args.fixes)):
        if not args.model or args.seconds is None or not 0 <= args.seconds < float("inf") or args.fixes is None or args.fixes < 0:
            parser.error("logging requires --model NAME --seconds N --fixes N with nonnegative numbers")
        ensure_board()
        with (ROOT/"leaderboard.csv").open("a", newline="", encoding="utf-8") as stream:
            csv.writer(stream).writerow([args.model, args.seconds, f"{score}/{total}", args.fixes,
                                        verdict, args.item, STARTS[mode]])
    return int(score != total)


if __name__ == "__main__":
    sys.exit(main())
