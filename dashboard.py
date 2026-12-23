"""Loopback-only control room for verify.py."""
import csv
import difflib
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import verify as v

TOKEN = secrets.token_hex(24)
LOCK = threading.Lock()
BOARD = v.ROOT / "leaderboard.csv"
RESULTS = {}
ASSETS = {"/": ("index.html","text/html"), "/app.js": ("app.js","text/javascript"),
          "/style.css": ("style.css","text/css")}


def runs():
    if not v.RUNS.exists():
        return []
    return sorted([p.name for p in v.RUNS.iterdir() if p.is_dir() and
                   re.fullmatch(r"[a-z]+-[0-9]+",p.name) and p.name.split("-")[0] in v.STARTS], reverse=True)


def api(data):
    action = data["action"]
    if action == "catalog":
        return json.loads((v.ga.LIB/"catalog.json").read_bytes())
    if action == "init":
        return dict(runs=runs(), prompts={m:v.task(m) for m in v.STARTS})
    if action == "board":
        v.ensure_board()
        with BOARD.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.reader(stream))[1:][::-1]
    if action == "new":
        mode = data["mode"]
        commit = v.STARTS[mode]
        v.RUNS.mkdir(exist_ok=True)
        i = 1
        while True:
            folder = v.RUNS/f"{mode}-{i:03}"
            try:
                folder.mkdir()
                break
            except FileExistsError:
                i += 1
        v.prepare(mode,folder)
        return folder.name
    name = data["run"]
    if name not in runs():
        raise ValueError("Choose a run first.")
    folder = v.RUNS/name
    mode = name.split("-")[0]
    if folder.resolve().parent != v.RUNS.resolve() or folder.is_symlink():
        raise ValueError("Invalid workspace")
    if action == "open":
        os.startfile(str(folder))
        return True
    if action == "path":
        return str(folder)
    if action == "save":
        result = RESULTS.get(name)
        if not result or data["ticket"] != result["ticket"]:
            raise ValueError("Verify this run again before saving.")
        model = data["model"].strip()
        if not model or len(model)>48 or model[0] in "=+-@" or not model.isprintable():
            raise ValueError("Enter a model name beginning with a letter or number.")
        fixes = int(data["fixes"])
        seconds = float(data["seconds"])
        if fixes < 0 or not 0 <= seconds < float("inf"):
            raise ValueError("Check timer and fix count.")
        score = sum(row[0] for row in result["checks"])
        total = len(result["checks"])
        v.ensure_board()
        with BOARD.open("a", newline="", encoding="utf-8") as stream:
            csv.writer(stream).writerow([model,round(seconds,2),f"{score}/{total}",fixes,
                "KEEP" if score==total else "KILL",name,v.STARTS[mode]])
        del RESULTS[name]
        return True
    if mode in v.ga.CASES:
        if action=="diff":
            return v.ga.diff(mode,folder)
        if action=="verify":
            checks=[]
            v.ga.grade(mode,folder,lambda ok,line:checks.append([ok,line]))
            RESULTS[name]=dict(ticket=secrets.token_hex(16),checks=checks)
            return RESULTS[name]
        raise ValueError("Unknown action")
    with tempfile.TemporaryDirectory() as tmp:
        seed = Path(tmp)
        v.snapshot(v.BASE if action=="verify" else v.STARTS[mode],seed)
        for p in seed.iterdir():
            f = folder/p.name
            if f.resolve().parent != folder.resolve() or f.is_symlink() or (f.exists() and f.stat().st_size>1000000):
                raise ValueError("Unexpected workspace file " + p.name)
        if action == "diff":
            changes = {}
            for p in sorted(seed.iterdir()):
                f = folder/p.name
                after = v.read(f) if f.is_file() else ""
                changes[p.name] = "".join(difflib.unified_diff(v.read(p).splitlines(True),
                              after.splitlines(True),"Before","After",n=2))[:24000]
            return changes
        if action == "verify":
            checks = []
            v.grade(mode,folder,seed,lambda ok,line:checks.append([ok,line]))
            RESULTS[name] = dict(ticket=secrets.token_hex(16),checks=checks)
            return RESULTS[name]
    raise ValueError("Unknown action")


class Handler(BaseHTTPRequestHandler):
    def send(self, body, typ="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type",typ+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' blob: data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host")!=self.server.address or self.path not in ASSETS:
            return self.send_error(404)
        file, typ = ASSETS[self.path]
        body = (v.ROOT/"studio"/file).read_bytes().replace(b"__TOKEN__",TOKEN.encode())
        self.send(body,typ)

    def do_POST(self):
        if (self.path != "/api" or self.headers.get("Host")!=self.server.address
                or self.headers.get("Origin")!="http://"+self.server.address
                or self.headers.get("X-Studio")!=TOKEN):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size < 8192:
                raise ValueError("Invalid request")
            data = json.loads(self.rfile.read(size))
            with LOCK:
                out = api(data)
            self.send(json.dumps(out).encode())
        except Exception as exc:
            self.send(json.dumps({"error":str(exc)}).encode(),status=400)

    def log_message(self,*args):
        pass


if __name__=="__main__":
    if not shutil.which("git"):
        sys.exit("Git is required. Install Git for Windows, then reopen Studio.")
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        server.address = "127.0.0.1:"+str(server.server_port)
        url = "http://"+server.address
        print("Keep or Kill Studio   "+url+"\nKeep this window open. Press Ctrl+C to stop.",flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
