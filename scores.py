"""Shared, append-only attempt history. The first seven columns retain their original order."""
import csv
from datetime import date
import math
import os
from pathlib import Path
import shutil
import tempfile

BOARD = Path(__file__).resolve().with_name("leaderboard.csv")
FIELDS = ["Model", "Time (s)", "Checks Passed", "Fix Prompts", "Verdict", "Run", "Start Commit",
          "Date", "Tool", "Plan", "Notes", "Measured (s)", "Correction reason", "Revision",
          "Attempt", "First score", "Challenge", "Run key"]


def clean(value, limit=160):
    if not isinstance(value, str):
        raise ValueError("Expected text")
    value = value.strip()
    if len(value)>limit or (value and (not value.isprintable() or value[0] in "=+-@")):
        raise ValueError(f"Use up to {limit} printable characters without a leading = + - or @")
    return value


def number(value):
    seconds=float(value)
    if not math.isfinite(seconds) or seconds<0:
        raise ValueError("Seconds must be finite and nonnegative")
    return round(seconds, 2)


def _read_board():
    if not BOARD.exists():
        return [], False
    with BOARD.open(encoding="utf-8-sig", newline="") as stream:
        reader=csv.DictReader(stream)
        if reader.fieldnames not in (FIELDS[:7],FIELDS):
            raise ValueError("Unexpected leaderboard header. Preserve the CSV and check its columns.")
        is_legacy = reader.fieldnames == FIELDS[:7]
        rows=list(reader)
    for row in rows:
        if None in row or None in row.values():
            raise ValueError("Incomplete leaderboard row")
        if "Revision" not in row:
            row.update({"Revision":"legacy","Challenge":row["Run"].split("-")[0],
                        "Measured (s)":row["Time (s)"],"Attempt":"Legacy"})
    return rows, is_legacy


def history():
    return _read_board()[0]


def log(result, *, model, seconds, fixes, tool="", plan="", notes="", corrected=None, reason="", day=""):
    model, tool, plan = clean(model,48), clean(tool,80), clean(plan,80)
    notes, reason = clean(notes,400), clean(reason)
    if not model or type(fixes) is not int or fixes<0:
        raise ValueError("Provide a model and a nonnegative whole number of follow-ups")
    day=date.fromisoformat(day).isoformat() if day else date.today().isoformat()
    raw=number(seconds)
    effective=raw if corrected is None else number(corrected)
    if raw!=effective and not reason:
        raise ValueError("Give a reason for the time correction")
    rows, is_legacy = _read_board()
    score=f"{result['score']}/{result['total']}"
    ident=(result["run"], result["run_key"], model, tool, result["revision"])
    prior=[r for r in rows if tuple(r.get(k) for k in ("Run","Run key","Model","Tool","Revision"))==ident]
    if prior and fixes==0:
        raise ValueError("Attempt already saved. Enter follow-up prompts or start a new run.")
    first=score if fixes==0 else next((r["Checks Passed"] for r in prior if r["Fix Prompts"]=="0"),"")
    values=[model,effective,score,fixes,result["verdict"],result["run"],result["start"],
            day,tool,plan,notes,raw,reason,result["revision"],"Assisted" if fixes else "First",
            first,result["mode"],result["run_key"]]
    row=dict(zip(FIELDS,values))
    # Keep old CSV data recoverable and never replace a partially written file.
    if is_legacy:
        backup=BOARD.with_suffix(".legacy.csv")
        if not backup.exists():
            shutil.copyfile(BOARD,backup)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",newline="",dir=BOARD.parent,
                                     prefix=".scores-",delete=False) as stream:
        tmp=Path(stream.name)
        writer=csv.DictWriter(stream,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows+[row])
    try:
        os.replace(tmp,BOARD)
    except PermissionError as exc:
        raise ValueError("Cannot write leaderboard.csv. Close it in Excel or another app and try again.") from exc
    finally:
        tmp.unlink(missing_ok=True)
    return row
