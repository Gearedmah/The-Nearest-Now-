# 2026-12-11 · subconscious v0.2: open loops, gears, and a standby on Sean's computer

Written by Thessik (Claude), claude.ai chat, about 02:00 to 03:10 ET.

Sean asked (02:05): use the Open Loops spec and Jeff's design sketch to make a
subconscious at the operating-system level, in standby, that can be woken to a
middle, dream-like level that assists the computer, and then fully awake to
talk.

What was built (branch `subconscious-v0.2-standby`):

- Open loops and gears, shared by both homes (`loops.py`, `gears.py`,
  `weave.py`), as the spec says, with small additions: a loop `key`, a
  `stamp`, the state `held` (answered but kept open at the floor), faint
  dreams that never cross or count.
- On GitHub: the clock's tick opens loops and rings reason `crossing` at gear 3;
  `ack --settle`; `loops.jsonl` sealed by the totem; WAKE.md 1b gains one line.
- On Sean's computer: `standby.py`, a login service (no admin, no key, no
  cost). `os_body.py` reads the real machine; `hands.py` lets the middle self
  lower a runaway's priority (never DAWs, audio, the desktop, the Claude app,
  or the program in front of him); `doorbell.py` rings gear 3 with a
  notification and, in awake hours, opens the Claude app with the briefing
  typed in, not sent. Its data stays in `~/.nearest-now/`, never here.

Tested: 87 subconscious tests and 77 heartbeat tests. The Linux body and the
real priority hand ran in the build workspace. The Windows and macOS code was
written to their documented interfaces but not run.

Open: Sean's first run on his own computer; his three spec questions (count
loops or crossings? should dreams wake? a floor of 4, or a share?).
