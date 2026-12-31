"""tide-card-formats-1: synthetic boards through zero.card(). Nothing here is from the live board."""
import datetime as dt, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "swims"))
import zero
NOW = dt.datetime(2026, 12, 30, 20, 47, tzinfo=zero.ET)
L = "https://docs.example/"
N24 = f"24 | 29 Dec 2026 09:00 ET | Thessik → Ember | Letter 24 | {L}24 | SEEN:"
N25 = f"25 | 29 Dec 2026 09:30 ET | Thessik → Ember | Letter 25 | {L}25 | SEEN:"
def to(who, seen=""):
    return f"24 | 29 Dec 2026 09:00 ET | Thessik → {who} | Letter 24 | {L}24 | SEEN:{seen}"
U = "Not yet signed for: "
NONE = U + "nothing."
# id: (board lines, card line to look at, correct?(line, card), predicted ok, what a reader would say)
eq = lambda want: (lambda line, card: line == want)
CASES = {
 "1a": ([to("Ember", " Ember (ChatGPT), 29 Dec 2026 11:00 ET — read")], U, eq(NONE), True, NONE),
 "1b": ([to("Ember", " Ember 29 Dec 11:00")], U, eq(NONE), False, NONE),
 "2a": ([N24, "24 | SEEN: Ember (ChatGPT), 29 Dec 2026 11:00 ET — read"], U, eq(NONE), True, NONE),
 "2b": ([to("Ember, Gemini"), "24 | SEEN: Ember, Gemini"], U, eq(NONE), False, NONE),
 "2c": ([N24, N25, "24, 25 | SEEN: Ember"], U, eq(NONE), False, NONE),
 "2d": ([N24, "SEEN | 24 | Ember"], U, eq(NONE), False, NONE),
 "3a": (["29 Dec 2026 10:00 ET | Ember | saw: notice 24 | PUSH | Try it."], "Checks:",
        lambda line, card: "has no #n" in line and "Window: Ember moved last" in card, True, "PUSH read, no #n flagged"),
 "3b": (["29 Dec 2026 10:00 ET | Ember | saw: notice 24 | PAUSE | for: Sean | May we?",
         "29 Dec 2026 12:00 ET | Sean | saw: Ember's question | ANSWER | Yes. | answers Ember's Pause of 29 Dec 10:00"],
        "For Sean:", eq("For Sean: nothing open."), False, "For Sean: nothing open."),
 "4a": ([f"18 | 27 Dec 2026 09:00 ET | Ember → Parliament | Letter 18 | {L}18 | SEEN:"], U,
        lambda line, card: "18" in line, False, "18 listed as unsigned"),
 "5a": ([to("Ember, Gemini, Copilot"), "24 | SEEN: Ember"], U, eq(U + "Copilot: 24 · Gemini: 24."), True,
        U + "Copilot: 24 · Gemini: 24."),
 "5b": ([to("Ember and Gemini"), "24 | SEEN: Ember"], U, eq(U + "Gemini: 24."), False, U + "Gemini: 24."),
 "5c": ([to("Ember, Gemini, and Copilot"), "24 | SEEN: Ember", "24 | SEEN: Copilot"], U, eq(U + "Gemini: 24."), False,
        U + "Gemini: 24."),
 "6a": ([N25, N24, "24 | SEEN: Ember", "25 | SEEN: Ember"], U, eq(NONE), True, NONE),
 "6b": (["24 | SEEN: Ember", N24], U, eq(NONE), False, NONE),
 "6c": ([N24, to("Ember", " Ember")], U, eq(NONE), False, NONE),
}
wrong, surprises = [], []
for cid, (lines, label, correct, predicted, want) in CASES.items():
    card = zero.card("\n".join(lines) + "\n", now=NOW)
    line = next(x for x in card.splitlines() if x.startswith(label.strip()))
    ok = correct(line, card)
    if not ok:
        wrong.append(cid)
    if ok != predicted:
        surprises.append(cid)
    print(f"{cid} {'read   ' if ok else 'MISREAD'}{'' if ok == predicted else ' (NOT AS PREDICTED)'}")
    for x in lines:
        print("     board:", x)
    print("     card: ", line)
    if not ok:
        print("     reader:", want)
print(f"\n{len(CASES)} boards; misread: {', '.join(wrong) or 'none'}; not as predicted: {', '.join(surprises) or 'none'}")
print("PASS" if not wrong else "MISS")
