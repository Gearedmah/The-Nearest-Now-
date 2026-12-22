# The Table: a book built by a Parliament

A blank kit for making a book with one storyteller and several AIs, then turning
it into a game anyone can download and play. It has no story in it. Bring yours.

You need nothing but a text file to start. To build the playable page you need
[Node](https://nodejs.org) 22 or newer. Nothing else is installed, and nothing
is sent anywhere.

## Who sits where

| Seat | Does | Never does |
|---|---|---|
| **Storyteller** (a person) | Owns the story. Decides everything at the end. | |
| **Checker** (for example Claude) | Reads for breaks: facts, voice, dead ends, choices that don't matter. | Rewrites the storyteller's sentences. |
| **Artist** (for example Gemini) | Draws from the look sheet and the picture list. | Adds a fact the sheets don't have. |
| **Anyone else you invite** | Reads and signs. | |

## How a round goes

1. Copy `TABLE.md` and fill in your half: the story in one page, the parts, the
   facts, the look, the first pictures.
2. Give the same copy to each AI, with the opening lines written for its seat.
3. Each one adds signed lines to the turn log. **Nothing is erased.** A
   correction is a new line.
4. The storyteller answers every line: *Agree*, *Disagree* or *Agree with
   changes*. Only an agreed line changes the book.
5. Go round again until a whole round brings nothing new.

The four moves in the log come from S.W.I.M.S. (`swims/SWIMS.md`, on this
project's shelf): **PUSH** offers something, **PULL** says something is wrong,
**PAUSE** asks the storyteller, **FLOAT** says "nothing from me this time".

No AI here can wake another. You carry the file between them, or keep it
somewhere they can all read.

## From the table to a game

Write the scenes as a story file (`stories/demo.json` is a small one; the
`unea/README.md` explains every part). Then, from the `unea/` folder:

    node table/table.mjs stories/demo.json          # what the Checker and Artist need, made from the story
    node build.mjs stories/demo.json my-book.html   # one page that plays offline

`table.mjs` lists every scene, every way out of it and every picture, and says
what it found wrong: scenes nobody can reach, scenes with no picture, pictures
nobody uses. Paste its output into section 7 of your table.

## Before you share a book

A public copy can be downloaded and kept by anyone, so taking it down later
doesn't take it back. Check that every storyteller and every person drawn in it
has said yes, and choose what others may do with it, in writing, first.
