import csv, json, sys
from pathlib import Path

def playlist(path):
    with open(path, encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        return [dict(id=r["id"], title=r["title"], seconds=int(r["seconds"]))
                for r in rows if r["public"] == "yes"]

if __name__ == "__main__":
    print(json.dumps(playlist(Path(sys.argv[1])), ensure_ascii=False))
