# Unea text engine v0.1

The rules of the Unea game, small enough to play as text in a browser. It exists
to find out whether the rules are fun before anyone builds them in 3D.

**There is no Unea story in this folder.** The repo is public and the books and
notebook aren't published, so the story file is kept privately (`private/` and
`dist/` are ignored by git). `stories/demo.json` is invented, for the tests.

    node --test test/*.test.mjs                        # the engine's tests
    node build.mjs stories/demo.json dist/demo.html    # one page, opens anywhere

Needs Node 22 or later to build and test; nothing to install. Playing needs only
a browser. `DESIGN.md` says what each rule is and why.

## What it does

- **The ledger is the world.** Every act is one event, marked with the event
  before it. State is replayed from the ledger, never stored.
- **Waking from a dream.** Going back to a rest doesn't delete anything. The
  events after it are kept, marked dreamt, and stop counting.
- **Far-off things run as one number** and write one event at the hour they
  cross a line, wherever you are by then.
- **You grow only by doing**, and carry only what you're strong enough to carry.
- **People of depth 0 can't remember.** The story check refuses a story that
  gives them a memory.

## What it doesn't do

- The marks catch an edited, missing or reordered event. They don't catch events
  cut off the end, or a ledger rewritten with every mark worked out again.
- Growth by use is a game rule. It is not a result of the triad model in `ute/`,
  whose size stays fixed.
- Changing a story file makes older saved games refuse to load.
- Depth 2 is a label so far: no AI or person can take that seat yet.

## Writing a story

One JSON file: `people`, `items`, `counters` (the far-off numbers), `interrupts`
(scenes that break in) and `scenes` with their choices. Copy the demo. `build.mjs`
lists every mistake it finds, including choices that could leave a player stuck.
