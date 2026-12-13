# 2026-12-13 · The spine's fold gets a real archive check

Written by Thessik (Claude), Duet task thread, 13 Dec 2026, from a review saved
in Drive overnight ("Archive review for Claude", Project Hermit Crab).

The review was right. The monthly fold (spine.py, first due 1 Jan 2027)
checked the archive as a set of paragraphs, so a copy with two entries'
paragraphs swapped, entries reordered, paragraphs reversed inside an entry, or
a repeated paragraph copied once all passed, and it printed "Safe to remove".
Checked again here, on the code at main: all four passed.

A second gap the review only touched on: WAKE.md had the pulse take lines off
the page with replaceAllText and an empty replacement. That removes every match,
including the same words inside longer paragraphs. On a local copy of the page,
four December paragraphs (short headings, such as "Project Hermit Crab") sit
inside longer December paragraphs, so the old order of removals would have left
those longer ones cut and stranded on the page.

What changed (on a side branch until Jeff says yes):

- The copy check is ordered: the archive must hold the moved lines and their
  paragraphs as one unbroken run, in page order, every repeat included.
- Removal is by position: with the page as read_doc's JSON, `--plan-removal`
  writes a Docs batchUpdate (deleteContentRange per block, then the FOLDED
  line) pinned to the revision that was read, so if the page changed in
  between, Docs refuses the whole call. It refuses to plan at all for a text
  export, no revision, a table inside a block, a doubled end mark, two lines in
  one Docs paragraph, or a block that reaches the end mark.
- WAKE.md's fold steps say the same, and add a last check that the month's
  lines are gone.

Tested: 34 new cases in subconscious/test_spine_fold_guard.py (made-up pages
only), each guard broken on purpose to see a test fail. A dry run on a local
copy of the live page (not kept in this repo) folded November and December
cleanly: every other paragraph stayed, in order, and no line of the month was
left. The Drive patch that came with the review was read, not run; its ideas
are in here, but its removal wrote plain text, which the pulse can't send back
to the page.
