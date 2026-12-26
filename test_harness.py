"""Harness regressions. All submissions and score logs live in temporary directories."""
import hashlib
import io
import json
import os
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
                                (v, "META", self.root/"meta"),
                                (scores, "BOARD", self.root/"board.csv"),
                                (dashboard, "RESULTS", {})]:
            ctx = patch.object(obj,key,value)
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_every_fixture_used(self):
        pier=set(json.loads((ga.LIB/"catalog.json").read_bytes()))
        covered={k for mode in ga.CASES for k in ga.files(mode)}
        self.assertEqual(len(pier),111)
        self.assertFalse(pier-covered)
        tide={p.relative_to(v.ROOT).as_posix() for p in v.lab.S.rglob("*")
              if p.is_file() and p.name!="README.md" and "__pycache__" not in p.parts}
        self.assertEqual(len(tide),24)
        for name in v.lab.CASES:
            start=v.lab.T/name/"start"
            covered.update("samples/"+p.relative_to(start).as_posix() for p in start.rglob("*") if p.is_file())
        self.assertFalse(tide-covered)

    def test_restore_by_hash(self):
        folder=v.new_run("recover")
        blobs={hashlib.sha256(p.read_bytes()).hexdigest():p for p in (folder/"backup").glob("*.bin")}
        manifest=json.loads((folder/"manifest.json").read_bytes())
        self.assertEqual(len(manifest),28)
        for path,digest in manifest.items():
            dest=folder/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(blobs[digest],dest)
        self.assertEqual(v.evaluate(folder.name)["verdict"],"KEEP")
        dest.write_bytes(b"broken")
        self.assertEqual(v.evaluate(folder.name)["score"],5)
        (folder/"manifest.json").write_bytes(b"{}")
        self.assertEqual(v.evaluate(folder.name)["score"],0)

    def test_missing_git(self):
        with patch.object(shutil,"which",return_value=None):
            with self.assertRaisesRegex(ValueError,"Git"):
                v.new_run("speed")
            self.assertFalse(v.RUNS.exists())

    def test_media_reference_lifetime(self):
        ga.start("media_pack", self.root)
        for key in ga.MEDIA_VIDEO:
            shutil.copyfile(ga.LIB/key, self.root/key)
        probe = subprocess.CompletedProcess([], 0, json.dumps({
            "format": {"format_name": "mov,avi,webm,matroska", "tags": {"major_brand": "qt"}},
            "streams": [{"codec_type": "video", "width": 640, "height": 360},
                        {"codec_type": "audio"}]}))
        with patch.object(ga.subprocess, "run", return_value=probe), \
             patch.object(ga, "_audio_profile", return_value=([800], .1, .2)) as audio, \
             patch.object(ga, "_ffmpeg_decode", return_value=b"frame") as video:
            for _ in range(2):
                self.assertEqual(ga.grade("media_pack", self.root, lambda *_: None), (1, 4))
                for decoder,master in [(audio,"audio/shop.wav"), (video,"video/shop.mp4")]:
                    paths = [c.args[0] for c in decoder.call_args_list]
                    self.assertCountEqual(paths, [ga.LIB/master] + [self.root/k for k in ga.MEDIA_VIDEO])
                    decoder.reset_mock()

    @unittest.skipUnless(v.has_tools(["ffmpeg"]), "Needs FFmpeg")
    def test_renamed_media(self):
        for original,ext in [("audio/shop.wav","mp3"),("video/shop.mp4","mov"),("video/shop.mp4","m4a")]:
            dest=self.root/("shop."+ext)
            shutil.copyfile(ga.LIB/original,dest)
            with self.assertRaises(ValueError):
                ga.verify_media(str(Path(original).with_suffix("."+ext).as_posix()),dest)

    @unittest.skipUnless(v.has_tools(["pyarrow","duckdb"]), "Needs analytics tools")
    def test_analytics_types_and_order(self):
        import pyarrow as pa
        import duckdb
        with self.assertRaisesRegex(ValueError,"integer"):
            ga.typed_rows(pa.table({"id":["01"],"name":["Beacon Mug"],"cents":[2300.0]}))
        db=self.root/"shop.duckdb"
        with duckdb.connect(str(db)) as conn:
            conn.execute("CREATE TABLE products AS SELECT * FROM (VALUES ('02','Jetty, Pin',750),('01','Beacon Mug',2300)) t(id,name,cents)")
        with self.assertRaises(ValueError):
            ga.verify_analytics("data/shop.duckdb",db)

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
            with self.subTest(storage=kind):
                self.assertEqual(ga.office_values(key,out.getvalue()), {
                    "A1":"id", "B1":"name", "C1":"cents",
                    "A2":"01", "B2":"Beacon Mug", "C2":2300,
                    "A3":"02", "B3":"Jetty, Pin", "C3":750,
                })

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
        (v.RUNS/"repair-999").symlink_to(folder,target_is_directory=True)
        with self.assertRaises(ValueError):
            dashboard.api(dict(action="path",run="repair-999"))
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
        _winapi.CreateJunction(str(folder),str(v.RUNS/"repair-999"))
        with self.assertRaises(ValueError):
            dashboard.api(dict(action="path",run="repair-999"))
        ga.check_paths(alias/folder.name)
        self.assertFalse(any(ga.diff("repair",alias/folder.name).values()))
        _winapi.CreateJunction(str(self.root),str(folder/"redirect"))
        self.assertIn("redirect",v.evaluate(folder.name)["checks"][0]["detail"])

    def test_start_provenance(self):
        folder=v.new_run("repair")
        self.assertFalse(folder.with_suffix(".json").exists())
        path=v.meta_path(v.RUNS,folder.name)
        meta=json.loads(path.read_bytes())
        meta["revision"]="old"
        path.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError,"fresh run"):
            v.evaluate(folder.name)

    def test_workspace_isolation(self):
        for bad in (v.ROOT, v.ROOT/"runs", v.ROOT.parent):
            with patch.object(v, "RUNS", bad):
                with self.assertRaisesRegex(ValueError, "outside the repository"):
                    v.new_run("repair")
        folder=v.new_run("repair")
        self.assertFalse(any(v.RUNS.glob("*.json")))
        sidecar=v.meta_path(v.RUNS,folder.name)
        self.assertTrue(sidecar.is_file())
        first_key=v.evaluate(folder.name)["run_key"]
        # Switching to another RUNS root with the same run ID must not overwrite metadata.
        other_runs=self.root/"runs-b"
        with patch.object(v, "RUNS", other_runs):
            other=v.new_run("repair")
            self.assertEqual(other.name, folder.name)
            second_key=v.evaluate(other.name)["run_key"]
            self.assertNotEqual(first_key, second_key)
        self.assertEqual(v.evaluate(folder.name)["run_key"], first_key)
        # Legacy fallback when metadata sits beside the run folder instead of META.
        legacy = folder.with_suffix(".json")
        shutil.move(sidecar, legacy)
        self.assertEqual(v.evaluate(folder.name)["run_key"], json.loads(legacy.read_bytes())["run_key"])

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
        repo=self.root/"repo"
        ext_runs=v.RUNS
        repo.mkdir()
        for name in ("verify.py","scores.py","gauntlet.py","lab.py","baseline.json","speed.md","ripple.md"):
            shutil.copy(v.ROOT/name,repo)
        shutil.copytree(ga.LIB,repo/"library")
        shutil.copytree(v.ROOT/"tests",repo/"tests")
        shutil.copytree(v.ROOT/"samples",repo/"samples")
        # Use fresh processes for workspace isolation and the full grade/save lifecycle.
        def process(*args,code=0,runs_dir=ext_runs):
            env=dict(os.environ, KEEP_OR_KILL_RUNS=str(runs_dir))
            proc=subprocess.run([sys.executable,"verify.py",*args,"--json"],cwd=repo,env=env,capture_output=True)
            self.assertEqual(proc.returncode,code,proc.stderr+proc.stdout)
            return json.loads(proc.stdout)

        # Exercise the real CLI parser and JSON output without importing the grader again.
        def cli(*args,code=0):
            out=io.StringIO()
            with (patch.object(sys,"argv",["verify.py",*args,"--json"]),
                  patch.object(sys,"stdout",out),
                  patch.object(v,"META",repo/".run-meta"),
                  patch.object(scores,"BOARD",repo/"leaderboard.csv")):
                status=v.main()
            self.assertEqual(status,code,out.getvalue())
            return json.loads(out.getvalue())

        listing=cli("list")
        self.assertEqual(listing["challenges"],v.catalog())
        self.assertIn("megagauntlet",listing["challenges"])
        self.assertIn("export",listing["challenges"])
        self.assertIn("choose a challenge",cli("new",code=2)["error"])
        self.assertIn("outside the repository",process("new","repair",code=2,runs_dir=repo/"runs")["error"])
        created=process("new","repair")
        run=created["run"]
        ws=Path(created["workspace"])
        self.assertEqual(ws.resolve(),(ext_runs/run).resolve())
        self.assertFalse(ws.resolve().is_relative_to(repo.resolve()))
        self.assertIn("logging requires",cli(run,"--model","QA",code=2)["error"])
        self.assertEqual(process(run,code=1)["verdict"],"KILL")
        rejected=cli(run,"--model","=bad","--seconds","4","--fixes","0",code=2)
        self.assertIn("without a leading",rejected["error"])
        self.assertFalse((repo/"leaderboard.csv").exists())
        shutil.copy(ga.LIB/ga.JSON,ws/ga.JSON)
        data=process(run,"--model","QA","--seconds","8","--fixes","0","--tool","Test","--plan","Free")
        self.assertTrue(data["checks"][0]["passed"])
        self.assertEqual(data["saved"]["Plan"],"Free")
        self.assertTrue((repo/"leaderboard.csv").is_file())

    def test_gltf_exporter_metadata_and_geometry(self):
        key="model/flag.gltf"
        path=self.root/key
        path.parent.mkdir()
        doc=json.loads(ga.target("meshes",key))
        doc["asset"]["generator"]="Example exporter"
        doc["bufferViews"][0].update(target=34962,byteOffset=0,byteStride=12)
        doc["accessors"][0].update(name="Position",min=[0.000001,0,0],max=[2.000001,2,0])
        parsed=ga.parse_mesh(key,json.dumps(doc))
        self.assertEqual(set(parsed),{"verts","min","max","count"})
        self.assertEqual((parsed["min"],parsed["max"],parsed["count"]),([0,0,0],[2,2,0],3))
        doc["meshes"][0]["primitives"][0]["mode"]=4
        path.write_text(json.dumps(doc))
        self.assertTrue(ga.verify_file("meshes",key,self.root))
        for section,change in [
            ("accessors",{"max":[1,1,0]}),("accessors",{"componentType":5123}),
            ("buffers",{"uri":json.loads((ga.LIB/key).read_bytes())["buffers"][0]["uri"]}),
            ("bufferViews",{"byteOffset":4}),("nodes",{"scale":[2,2,1]}),
            ("meshes",{"primitives":[{"attributes":{"POSITION":1}}]})
        ]:
            altered=json.loads(json.dumps(doc))
            altered[section][0].update(change)
            path.write_text(json.dumps(altered))
            with self.subTest(change=change), self.assertRaises(ValueError):
                ga.verify_file("meshes",key,self.root)

    def test_new_gauntlet_and_lab_integration(self):
        # Semantic mesh float precision + JSONC comment requirement
        self.assertEqual(
            ga.parse("model/flag.obj", b"o Flag\nv 0.0 0.0 0.0\nv 2.0000 0 0\nv 0 2.0 0\nf 1 2 3\n"),
            ga.parse("model/flag.obj", ga.target("meshes", "model/flag.obj")),
        )
        with self.assertRaisesRegex(ValueError, "comment"):
            ga.parse("config/shop.jsonc", b'{"featured":"02"}')
        # Lab task integrated into verify.py + dashboard diff
        folder = v.new_run("export")
        self.assertEqual(v.evaluate(folder.name)["verdict"], "KILL")
        self.assertFalse(any(dashboard.api(dict(action="diff", run=folder.name)).values()))
        shutil.copyfile(v.ROOT/"samples/code/export.py", folder/"code/export.py")
        self.assertTrue(dashboard.api(dict(action="diff", run=folder.name))["code/export.py"])
        self.assertEqual(v.evaluate(folder.name)["verdict"], "KEEP")
        # Revision is independent of runtime optional tool availability
        with patch.object(v, "capabilities", return_value={k: False for k in v.capabilities()}):
            self.assertEqual(v.revision(), v.REVISION)
            cat = v.catalog()
            self.assertFalse(cat["analytics"]["available"])
            self.assertEqual(cat["analytics"]["missing_tools"], ["pyarrow", "duckdb"])

    def test_lab_prompt_integrity(self):
        folder=v.new_run("captions")
        target=v.lab.CASES["captions"][0]
        shutil.copyfile(v.lab.S/target,folder/target)
        prompt=folder/"PROMPT.md"
        (folder/"notes.txt").write_text("manual review")
        self.assertEqual(v.evaluate(folder.name)["verdict"],"KEEP")
        for change in ("edited","deleted"):
            with self.subTest(change=change):
                if change=="edited":
                    prompt.write_text("different instructions")
                else:
                    prompt.unlink()
                diff=dashboard.api(dict(action="diff",run=folder.name))
                self.assertIn("-# captions",diff["PROMPT.md"])
                self.assertEqual(v.evaluate(folder.name)["verdict"],"KILL")

    def test_decoder_error(self):
        for error,message in [(b"  ","ffmpeg failed"),(b"first\nlast","last")]:
            with patch.object(subprocess,"run",return_value=subprocess.CompletedProcess([],1,stderr=error)):
                with self.assertRaisesRegex(ValueError,"^"+message+"$"):
                    ga._ffmpeg_decode(self.root/"invalid")

    def test_selected_run_lookup(self):
        folder = v.new_run("repair")
        (v.RUNS/"Repair-998").mkdir()
        (v.RUNS/"unknown-123").mkdir()
        (v.RUNS/"repair-997").touch()
        with patch.object(dashboard, "runs", side_effect=AssertionError("Listed all runs")):
            self.assertEqual(dashboard.api(dict(action="path", run=folder.name)), str(folder))
            for name in (None, "../runs/"+folder.name, folder.name.upper(), "repair-998",
                         "unknown-123", "repair-997", "repair-996", folder.name+"/."):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    dashboard.api(dict(action="path", run=name))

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
                body=response.read()
                self.assertNotIn(b"__TOKEN__",body)
                if url=="/style.css":
                    self.assertNotIn(b"__ANTON__",body)
                    self.assertNotIn(b"__SPACE__",body)
                    self.assertEqual(body.count(b"data:font/ttf;base64,"),2)
        init_data=api("init")
        self.assertEqual(init_data["challenges"],v.catalog())
        self.assertEqual(init_data["briefs"].keys(),v.catalog().keys())
        for mode,brief in init_data["briefs"].items():
            self.assertEqual(len(brief["checks"]),len(init_data["challenges"][mode]["labels"]),mode)
            self.assertTrue(all(brief.values()),mode)
        self.assertIn(ga.JSON,api("catalog"))
        saved_name=saved_result=None
        for mode,entry in init_data["challenges"].items():
            if not entry["available"]:
                if mode != "speed" and mode != "ripple":
                    name=api("new",mode=mode)
                    with self.assertRaises(urllib.error.HTTPError) as exc:
                        api("verify",run=name)
                    with exc.exception:
                        self.assertEqual(exc.exception.code,400)
                continue
            name=api("new",mode=mode)
            self.assertFalse(any(api("diff",run=name).values()))
            result=api("verify",run=name)
            self.assertEqual(result["score"],0)
            self.assertEqual([c["label"] for c in result["checks"]],entry["labels"])
            saved_name,saved_result=name,result
        for mode in ("speed","ripple"):
            if init_data["challenges"][mode]["available"]:
                name=api("new",mode=mode)
                (v.RUNS/name/"playlist.json").unlink()
                self.assertIn("-[",api("diff",run=name)["playlist.json"])
        payload=dict(run=saved_name,ticket=saved_result["ticket"],model="QA",fixes=0,seconds=2)
        api("save",**payload)
        self.assertEqual(api("board")[0]["Run"],saved_name)
        with self.assertRaises(urllib.error.HTTPError) as exc:
            api("save",**payload)
        with exc.exception:
            self.assertEqual(exc.exception.code,400)
