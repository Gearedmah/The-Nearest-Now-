"""mail-titles-1: parse() against a reading of every logged title. Reads only."""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "heartbeat"))
import correspondence as c

exp = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
n = numbered = 0
empty, differ = [], []
for i, line in enumerate(c.MAILBOX.read_text(encoding="utf-8").splitlines(), 1):
    d = json.loads(line)
    if d["event"] != "new":
        continue
    n += 1
    frm, tos = c.parse(d["title"])
    want_frm, want_tos = exp.get(str(i), ["", []])
    is_num = bool(re.search(r"Hermit Crab correspondence \d+", d["title"]))
    numbered += is_num
    if is_num and not frm:
        empty.append(i)
    same = frm == want_frm and set(tos) == set(want_tos)
    if not same:
        differ.append(i)
    print(f"{i:2} {'same  ' if same else 'DIFFER'} {frm or '-'} > {', '.join(tos) or '-'} | {d['title']}")
print(f"\ntitles {n}, numbered {numbered}; numbered but empty: lines {empty}; differ from the reading: lines {differ}")
print("PASS" if not empty and not differ else "MISS")
