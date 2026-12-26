"""Loopback-only control room for verify.py."""
import base64
import scores
import subprocess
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

RESULTS = {}
ASSETS = {"/": ("index.html","text/html"), "/app.js": ("app.js","text/javascript"),
          "/style.css": ("style.css","text/css")}


def valid_run_name(name):
    return (isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_]*-[0-9]+", name)
            and name.partition("-")[0] in v.STARTS)


def runs():
    base = v.runs_root()
    if not base.exists():
        return []
    return sorted((p.name for p in base.iterdir() if valid_run_name(p.name) and p.is_dir()), reverse=True)


def api(data):
    action = data["action"]
    if action == "catalog":
        return json.loads((v.ga.LIB/"catalog.json").read_bytes())
    if action == "init":
        return dict(runs=runs(), challenges=v.catalog(),
                    briefs=json.loads((v.ROOT/"studio/briefs.json").read_bytes()), capabilities=v.capabilities(), revision=v.REVISION)
    if action=="board":
        return scores.history()[::-1]
    if action=="new":
        if data["mode"] not in v.STARTS:
            raise ValueError("Unknown challenge")
        return v.new_run(data["mode"]).name
    name = data["run"]
    if not valid_run_name(name):
        raise ValueError("Choose a run first.")
    base = v.runs_root()
    folder = base/name
    mode = name.split("-")[0]
    if not folder.is_dir():
        raise ValueError("Choose a run first.")
    if v.ga.linked(folder):
        raise ValueError("Invalid workspace")
    resolved = folder.resolve(strict=True)
    if resolved.parent != base.resolve() or resolved.name != name:
        raise ValueError("Invalid workspace")
    # POSIX realpath can preserve the requested spelling on case-insensitive volumes.
    if os.name != "nt" and (base/name.upper()).exists():
        with os.scandir(base) as entries:
            if not any(entry.name == name for entry in entries):
                raise ValueError("Invalid workspace")
    if action == "open":
        if sys.platform=="win32":
            os.startfile(str(folder))
        else:
            command="open" if sys.platform=="darwin" else "xdg-open"
            subprocess.run([command,str(folder)],check=True,timeout=10)
        return True
    if action == "path":
        return str(folder)
    if action == "save":
        result = RESULTS.get(name)
        if not result or data["ticket"] != result["ticket"]:
            raise ValueError("Verify this run again before saving.")
        fields=("model","seconds","fixes","day","tool","plan","notes","corrected","reason")
        row=scores.log(result,**{k:data[k] for k in fields if k in data})
        del RESULTS[name]
        return row
    if action=="verify":
        RESULTS.pop(name,None)
        result=v.evaluate(name)
        result["ticket"]=secrets.token_hex(16)
        RESULTS[name]=result
        return result
    if action!="diff":
        raise ValueError("Unknown action")
    if mode in v.ga.CASES:
        return v.ga.diff(mode,folder)
    if mode in v.lab.CASES:
        return v.lab.diff(mode,folder)
    v.ga.check_paths(folder)
    with tempfile.TemporaryDirectory() as tmp:
        seed = Path(tmp)
        v.snapshot(v.STARTS[mode],seed)
        expected = set()
        for p in seed.iterdir():
            expected.add(p.name)
            f = folder/p.name
            if not os.path.lexists(f):
                continue  # Missing files appear as deletions in the diff below.
            if v.ga.linked(f) or not f.is_file() or f.resolve().parent != folder.resolve() or f.stat().st_size>1000000:
                raise ValueError("Unexpected workspace file " + p.name)
        changes = {}
        for p in sorted(seed.iterdir()):
            f = folder/p.name
            after = f.read_bytes().decode("utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n") if f.is_file() else ""
            changes[p.name] = "".join(difflib.unified_diff(v.read(p).splitlines(True),
                          after.splitlines(True),"Before","After",n=2))[:24000]
        for p in sorted(folder.rglob("*")):
            if p.is_file() and not v.ga.ignored(p):
                key = p.relative_to(folder).as_posix()
                if key not in expected:
                    changes[key] = f"Extra file ({p.stat().st_size} bytes) — not staged during verification"
        return changes
class Handler(BaseHTTPRequestHandler):
    def send(self, body, typ="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type",typ+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; font-src 'self' data:; img-src 'self' blob: data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host")!=self.server.address or self.path not in ASSETS:
            return self.send_error(404)
        file, typ = ASSETS[self.path]
        body = (v.ROOT/"studio"/file).read_bytes().replace(b"__TOKEN__",TOKEN.encode())
        if file=="style.css":
            for marker,font in [(b"__ANTON__","anton.ttf"),(b"__SPACE__","spacegrotesk.ttf")]:
                body=body.replace(marker,base64.b64encode((v.ROOT/"studio"/font).read_bytes()))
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
        print("Note: Git was not found on PATH. File Gauntlet works without Git; install Git to run Speedrun and Ripple.",flush=True)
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
