"""Harness regressions. All submissions and score logs live in temporary directories."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.request
import urllib.error
import zipfile
from xml.etree import ElementTree as ET

import dashboard
import gauntlet as ga
import scores
import verify as v


class Harness(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for obj, key, value in [(v, "RUNS", self.root/"runs"),
                                (scores, "BOARD", self.root/"board.csv"),
                                (dashboard, "RESULTS", {})]:
            ctx = patch.object(obj,key,value)
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_equivalent_data(self):
        for key, data in [
            ("data/featured.geojson", lambda b: json.dumps(json.loads(b), sort_keys=True).encode()),
            ("data/feed.rss", lambda b: b'<?xml version="1.0"?>\n'+b.replace(b"><",b">\n  <")),
            (ga.XML, lambda b: b.replace(b'id="01" cents="2300"',b'cents="2300" id="01"')),
            (ga.JSON, lambda b: json.dumps(json.loads(b), separators=(",",":")).encode()),
            (ga.TSV, lambda b: b.replace(b"\n",b"\r\n")),
            (ga.TOML, lambda b: b"# settings\n"+b)]:
            with self.subTest(key=key):
                p=self.root/key
                p.parent.mkdir(exist_ok=True)
                equivalent=data(ga.target("gauntlet",key))
                p.write_bytes(equivalent)
                self.assertTrue(ga.verify_file("gauntlet",key,self.root))
                p.write_bytes(equivalent.replace(b"2300",b"2000").replace(b"23.00",b"20.00"))
                with self.assertRaisesRegex(ValueError,"expected .*got"):
                    ga.verify_file("gauntlet",key,self.root)

    def test_excel_string_storage(self):
        key="docs/prices.xlsx"
        raw=ga.target("gauntlet",key)
        for kind in ("str","s","inlineStr"):
            out=io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(raw)) as z, zipfile.ZipFile(out,"w") as dest:
                for name in z.namelist():
                    data=z.read(name)
                    if name==ga.OFFICE[key] and kind!="inlineStr":
                        root=ET.fromstring(data)
                        shared=ET.Element("sst")
                        for cell in root.findall(".//{*}c"):
                            if cell.get("t")!="inlineStr":
                                continue
                            value=cell.findtext(".//{*}t")
                            cell.remove(cell.find("{*}is"))
                            cell.set("t",kind)
                            if kind=="s":
                                ET.SubElement(ET.SubElement(shared,"si"),"t").text=value
                                value=str(len(shared)-1)
                            ET.SubElement(cell,cell.tag[:-1]+"v").text=value
                        if kind=="s":
                            dest.writestr("xl/sharedStrings.xml",ET.tostring(shared))
                        data=ET.tostring(root)
                    dest.writestr(name,data)
            self.assertEqual(ga.office_values(key,out.getvalue()),ga.office_values(key,raw))

    def test_repair_and_files(self):
        folder=v.new_run("repair")
        self.assertEqual([x["id"] for x in json.loads((folder/ga.JSON).read_bytes())],["02",1])
        first=v.evaluate(folder.name)
        self.assertIn("expected",first["checks"][0]["detail"])
        shutil.copyfile(ga.LIB/ga.JSON,folder/ga.JSON)
        for name in (".DS_Store","Thumbs.db","desktop.ini","data/__pycache__/cache.pyc"):
            p=folder/name
            p.parent.mkdir(exist_ok=True)
            p.touch()
        self.assertEqual(v.evaluate(folder.name)["verdict"],"KEEP")
        (folder/"accidental.py").touch()
        self.assertIn("accidental.py",ga.diff("repair",folder))
        self.assertIn("accidental.py",v.evaluate(folder.name)["checks"][0]["detail"])
        with self.assertRaisesRegex(ValueError,"^a expected"):
            ga.compare({"b":2,"a":1},{"b":9,"a":9})

    def test_paths(self):
        folder=v.new_run("repair")
        alias=self.root/"alias"
        try:
            alias.symlink_to(v.RUNS,target_is_directory=True)
        except OSError:
            self.skipTest("Cannot create a symlink here")
        ga.check_paths(alias/folder.name)
        self.assertFalse(any(ga.diff("repair",alias/folder.name).values()))
        (folder/"escape").symlink_to(self.root,target_is_directory=True)
        self.assertIn("escape",v.evaluate(folder.name)["checks"][0]["detail"])
        with self.assertRaises(ValueError):
            ga.diff("repair",folder)

    @unittest.skipUnless(sys.platform=="win32","Windows junctions only")
    def test_windows_junction(self):
        import _winapi
        folder=v.new_run("repair")
        alias=self.root/"junction"
        try:
            _winapi.CreateJunction(str(v.RUNS),str(alias))
        except OSError:
            self.skipTest("Cannot create a junction here")
        ga.check_paths(alias/folder.name)
        self.assertFalse(any(ga.diff("repair",alias/folder.name).values()))
        _winapi.CreateJunction(str(self.root),str(folder/"redirect"))
        self.assertIn("redirect",v.evaluate(folder.name)["checks"][0]["detail"])

    def test_start_provenance(self):
        folder=v.new_run("repair")
        path=folder.with_suffix(".json")
        meta=json.loads(path.read_bytes())
        meta["revision"]="old"
        path.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError,"fresh run"):
            v.evaluate(folder.name)

    def test_attempt_history(self):
        folder=v.new_run("repair")
        result=v.evaluate(folder.name)
        common=dict(model="Example",tool="Studio",seconds=23,fixes=0)
        with self.assertRaises(ValueError):
            scores.log(result,**common,corrected=15)
        scores.log(result,**common,corrected=15,reason="Stopped late")
        with self.assertRaises(ValueError):
            scores.log(result,**common)
        shutil.copyfile(ga.LIB/ga.JSON,folder/ga.JSON)
        scores.log(v.evaluate(folder.name),**dict(common,fixes=2))
        first,last=scores.history()
        self.assertEqual(float(first["Measured (s)"]),23)
        self.assertEqual(float(first["Time (s)"]),15)
        self.assertEqual((last["Attempt"],last["First score"],last["Checks Passed"]),("Assisted","0/1","1/1"))
        for name in ["=x","  +x","-x","@x","a\nb"]:
            with self.assertRaises(ValueError):
                scores.log(result,model=name,seconds=1,fixes=1)

    def test_migrate(self):
        raw="Model,Time (s),Checks Passed,Fix Prompts,Verdict,Run,Start Commit\nOld,5,3/3,0,KEEP,speed-001,abc\n"
        scores.BOARD.write_text(raw)
        result=v.evaluate(v.new_run("repair").name)
        scores.log(result,model="New",seconds=20,fixes=1)
        self.assertEqual(scores.BOARD.with_suffix(".legacy.csv").read_text(),raw)
        scores.BOARD.with_suffix(".legacy.csv").unlink()
        scores.log(result,model="New",seconds=21,fixes=2)
        self.assertFalse(scores.BOARD.with_suffix(".legacy.csv").exists())
        old,new,_=scores.history()
        self.assertEqual(old["Revision"],"legacy")
        self.assertEqual(new["First score"],"")

    def test_cli(self):
        for name in ("verify.py","scores.py","gauntlet.py","speed.md","ripple.md"):
            shutil.copy(v.ROOT/name,self.root)
        shutil.copytree(ga.LIB,self.root/"library")
        def cli(*args,code=0):
            proc=subprocess.run([sys.executable,"verify.py",*args,"--json"],cwd=self.root,capture_output=True)
            self.assertEqual(proc.returncode,code,proc.stderr+proc.stdout)
            return json.loads(proc.stdout)
        self.assertEqual(cli("list")["challenges"],v.catalog())
        self.assertIn("error",cli("new",code=2))
        run=cli("new","repair")["run"]
        self.assertIn("error",cli(run,"--model","QA",code=2))
        self.assertEqual(cli(run,code=1)["verdict"],"KILL")
        cli(run,"--model","=bad","--seconds","4","--fixes","0",code=2)
        self.assertFalse((self.root/"leaderboard.csv").exists())
        shutil.copy(ga.LIB/ga.JSON,self.root/"runs"/run/ga.JSON)
        data=cli(run,"--model","QA","--seconds","8","--fixes","0","--tool","Test","--plan","Free")
        self.assertTrue(data["checks"][0]["passed"])
        self.assertEqual(data["saved"]["Plan"],"Free")

    def test_open_folder(self):
        name=v.new_run("repair").name
        for platform,cmd in (("darwin","open"),("linux","xdg-open")):
            with patch.object(sys,"platform",platform),patch.object(subprocess,"run") as call:
                dashboard.api(dict(action="open",run=name))
                self.assertEqual(call.call_args.args[0][0],cmd)
        with patch.object(sys,"platform","win32"),patch.object(dashboard.os,"startfile",create=True) as call:
            dashboard.api(dict(action="open",run=name))
            call.assert_called_once()

    def test_speed_diff_binary_and_extra(self):
        folder=v.new_run("speed")
        (folder/"takes.csv").write_bytes(b"\xff\xfe\x00broken")
        (folder/"helper.py").write_text("x = 1\n",encoding="utf8")
        diff=dashboard.api(dict(action="diff",run=folder.name))
        self.assertTrue(diff["takes.csv"])
        self.assertIn("Extra file",diff["helper.py"])

    def test_http(self):
        server=dashboard.ThreadingHTTPServer(("127.0.0.1",0),dashboard.Handler)
        server.address="127.0.0.1:"+str(server.server_port)
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join,2)
        self.addCleanup(server.shutdown)
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        origin="http://"+server.address
        def api(action,token=dashboard.TOKEN,**kw):
            req=urllib.request.Request(origin+"/api",json.dumps(dict(action=action,**kw)).encode(),
                {"Origin":origin,"X-Studio":token,"Content-Type":"application/json"})
            with opener.open(req,timeout=15) as response:
                return json.load(response)
        with self.assertRaises(urllib.error.HTTPError) as exc:
            api("init",token="invalid")
        with exc.exception:
            self.assertEqual(exc.exception.code,403)
        for url in ("/","/style.css","/app.js"):
            with opener.open(origin+url,timeout=15) as response:
                self.assertNotIn(b"__TOKEN__",response.read())
        self.assertEqual(api("init")["challenges"],v.catalog())
        self.assertIn(ga.JSON,api("catalog"))
        for mode in v.STARTS:
            name=api("new",mode=mode)
            self.assertFalse(any(api("diff",run=name).values()))
            result=api("verify",run=name)
            self.assertEqual(result["score"],0)
            self.assertEqual([c["label"] for c in result["checks"]],v.catalog()[mode]["labels"])
        payload=dict(run=name,ticket=result["ticket"],model="QA",fixes=0,seconds=2)
        api("save",**payload)
        self.assertEqual(api("board")[0]["Run"],name)
        with self.assertRaises(urllib.error.HTTPError) as exc:
            api("save",**payload)
        with exc.exception:
            self.assertEqual(exc.exception.code,400)
