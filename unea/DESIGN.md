# Unea text engine: short design (21 Dec 2026)

**Asked for:** a small text version of the Unea game's opening, playable without
Unreal, that shows whether the rules are fun. Sean's account said yes in a live
session on 21 Dec: engine here, story text kept private.

**Approaches weighed**

| Way | Trade-off |
|---|---|
| Browser page, engine in plain JavaScript (**picked**) | opens on any phone or computer with no install; one file to pass around |
| Python in a terminal | matches the rest of this repo, but needs Python and a command line to play |
| Straight to Unreal | the real target, but costs months before the rules can be felt |

**The rules, and where each lives**

1. **Time.** The ledger is the only truth. State is never stored; it is worked
   out by replaying the ledger. Nothing in it is edited or removed.
2. **Observer.** What is far away runs as one number per hour. When it crosses a
   line, exactly one event is written, at the hour it crossed.
3. **Growth.** Strength, mental and endurance rise only when used. The tested
   triad (`ute/`) keeps its size fixed, kicks included, so growth is a rule of
   its own here and is not presented as a result of that model.
4. **Ladder.** Depth 0 people have no memory, depth 1 people remember. Depth 2
   (a seat for an AI or a person) can be declared, but nothing sits there yet.
5. **Content.** A story is one open JSON file. The engine holds no story.

**Saves.** Waking at an earlier rest adds a `wake` event. What was lived after
that rest stays in the ledger, marked as dreamt, and stops counting. "Single
life" mode has no rests and no waking.

**My calls, easy to change:** ordinary physics; day length set by the story;
the first point of growth takes 2 uses and each later one 1.5 times as many
(the source's own number is unclear); carrying limit = strength × a story number.

**Not here on purpose:** Millbrook (someone else's sealed work), combat rules,
UTE gravity, anything from the unpublished books or notebook.

**It fails if** story text reaches this repo, if a past event can change, or if
anyone grows by waiting.
