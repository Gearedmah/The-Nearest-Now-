# Unea text engine v0.2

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

Added in v0.2:

- **Pictures.** `images` in the story names files in an `images/` folder beside it;
  each needs a description. `build.mjs` packs them into the page.
- **Doses.** `{"dose": [counter, amount, flag]}` lowers a counter, by less every time.
- **Void scenes.** A scene marked `"void": true` is written in the journal as such.
- **Until.** `{"until": 20}` lets time run to the next time it is that hour.
- **Move.** `{"move": [item, from, to]}` moves all of an item.
- **Calendar.** `calendar` counts winters. A line marked `"own": true` is the author's
  own wording, and the page can show which lines those are.
- **Save name.** The browser files a game under the story's title. If you rename a story,
  set `saveAs` to its old title, and list the old version's mark (the `story` value in a save's first event) in
  `accepts`. Only do that when no choice or effect has changed.

- **Editions.** Every change to a story file changes its mark, so saves and the next
  story stop recognising it. When only the wording changes, set `edition` to the old
  version's mark: saved games then work in both directions. Take it out again as soon
  as a choice or effect changes.
- **Going on from an earlier story.** `"continues": {"file", "scene", "drop"}` names the
  story before this one, the scene to open at when a finished game is brought along, and
  any flags to leave behind. The page then offers to take up that game, from this browser
  or from a downloaded file. What was done, carried, learnt and written comes too; dreams
  don't. Without an earlier game the story starts at its usual first scene.
  In a chain of three or more, each journal line keeps the title of the story that wrote
  it; `"before"` names the story for lines saved before that was recorded.

## What it doesn't do

- The marks catch an edited, missing or reordered event. They don't catch events
  cut off the end, or a ledger rewritten with every mark worked out again.
- Growth by use is a game rule. It is not a result of the triad model in `ute/`,
  whose size stays fixed.
- Changing a story file makes older saved games refuse to load, unless you use
  `accepts` or `edition`.
- Depth 2 is a label so far: no AI or person can take that seat yet.

## Making a book together

`table/` is a blank kit for building a book with one storyteller and several AIs,
then turning it into one of these games. Start with `table/README.md`.

## Writing a story

One JSON file: `people`, `items`, `counters` (the far-off numbers), `interrupts`
(scenes that break in) and `scenes` with their choices. Copy the demo. `build.mjs`
lists every mistake it finds, including choices that could leave a player stuck.
