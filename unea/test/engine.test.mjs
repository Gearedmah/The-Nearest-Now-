import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const E = createRequire(import.meta.url)('../engine/engine.js');
const story = () => JSON.parse(readFileSync(new URL('../stories/demo.json', import.meta.url)));
const LISTEN = 0, DEAL = 1, HAUL = 2, LENS = 3, WAIT = 4, SISTER = 5, INLAND = 6;

test('marks are real SHA-256, at every padding length', () => {
  for (let n = 0; n < 200; n++) {
    const s = 'é' + 'a'.repeat(n);
    assert.equal(E.sha256(s), createHash('sha256').update(s).digest('hex'));
  }
});

test('the demo story passes its check', () => assert.deepEqual(E.checkStory(story()), []));

test('nothing grows by waiting; it grows by use, and each point is harder', () => {
  const g = new E.Game(story());
  for (let i = 0; i < 30; i++) g.choose(WAIT);
  assert.deepEqual(g.view().stats, { strength: 2, mental: 3, endurance: 3 });
  const at = [];
  for (let i = 1; i <= 10; i++) { const was = g.view().stats.mental; g.choose(LISTEN); if (g.view().stats.mental > was) at.push(i); }
  assert.deepEqual(at, [2, 5, 10]); // 2 uses, then 3, then 5
});

test('only the one who acts grows', () => {
  const g = new E.Game(story());
  g.choose(SISTER); g.choose(LISTEN); g.choose(LISTEN);
  assert.equal(g.state.people.sister.stats.mental, 3);
  assert.equal(g.state.people.keeper.stats.mental, 3);
  assert.equal(g.state.people.keeper.used.mental, 0);
});

test('weight stops you, and strength earned in the same act counts', () => {
  const g = new E.Game(story()); // strength 2 carries 10; fish 1
  g.choose(HAUL); g.choose(HAUL); // 9 of 15: strength is now 3
  assert.equal(g.view().stats.strength, 3);
  g.choose(HAUL);
  assert.equal(g.view().weight, 13);
  assert.match(g.view().choices.find((c) => c.i === HAUL).why, /heavy/);
  assert.throws(() => g.choose(HAUL), /heavy/);
  assert.match(g.view().choices.find((c) => c.i === LENS).why, /not strong enough/);
});

test('a refused choice writes nothing', () => {
  const g = new E.Game(story()), n = g.events.length;
  assert.throws(() => g.choose(LENS)); assert.throws(() => g.choose(99));
  assert.equal(g.events.length, n);
});

test('a neglected deal crosses its line once, at the right hour, and finds you elsewhere', () => {
  const g = new E.Game(story());
  g.choose(DEAL); g.choose(INLAND);
  const world = g.events.filter((e) => e.kind === 'world');
  assert.equal(world.length, 1);
  assert.deepEqual(world[0].when, { era: 1, day: 2, hour: 16 }); // hour 6 + 30, in 20-hour days
  assert.equal(world[0].where, 'over the marsh');
  assert.equal(g.view().scene, 'gulls');
  assert.deepEqual(g.view().when, { era: 1, day: 3, hour: 11 });
  g.choose(0);
  assert.equal(g.view().scene, 'inland');
  assert.equal(g.state.counters.hunger, 5);
});

test('ignoring them still lets you go on', () => {
  const g = new E.Game(story());
  g.choose(DEAL); g.choose(INLAND); g.choose(1);
  assert.equal(g.view().scene, 'inland');
});

test('without a deal, nothing is counted', () => {
  const g = new E.Game(story());
  g.choose(INLAND);
  assert.equal(g.view().scene, 'inland');
  assert.equal(g.state.counters.hunger, 0);
});

test('many short waits and one long one land on the same hour', () => {
  const a = new E.Game(story()), b = new E.Game(story());
  a.choose(DEAL); for (let i = 0; i < 29; i++) a.choose(LISTEN);
  b.choose(DEAL); b.choose(WAIT);
  assert.equal(a.events.some((e) => e.kind === 'world'), false);
  a.choose(LISTEN); b.choose(WAIT);
  const hour = (g) => g.events.find((e) => e.kind === 'world').when;
  assert.deepEqual(hour(a), hour(b));
});

test('waking keeps what was lived, marks it dreamt, and undoes only its effects', () => {
  const g = new E.Game(story());
  g.choose(LISTEN);
  const rest = g.rest(), before = JSON.stringify(g.state), old = g.events;
  g.choose(DEAL); g.choose(INLAND);
  const lived = g.events;
  g.wake(rest);
  assert.equal(JSON.stringify(g.state), before);
  assert.deepEqual(g.events.slice(0, lived.length), lived, 'no past event changed');
  assert.deepEqual(old, lived.slice(0, old.length));
  assert.equal(g.journal().find((j) => /deal/.test(j.what)).dreamt, true);
  assert.equal(g.view().choices.find((c) => c.i === DEAL).dreamt, true);
  assert.equal(g.view().choices.find((c) => c.i === HAUL).dreamt, false);
  assert.equal(E.checkLedger(story(), g.events), null);
});

test('you can wake twice at one rest, and never at a rest that was itself dreamt', () => {
  const g = new E.Game(story());
  const a = g.rest(); g.choose(HAUL); const b = g.rest(); g.choose(HAUL);
  g.wake(a); assert.throws(() => g.wake(b));
  g.choose(LISTEN); g.wake(a);
  assert.equal(g.journal().every((j) => j.dreamt), true);
  assert.equal(g.view().stats.strength, 2);
});

test('a single life has no rests and no waking', () => {
  const g = new E.Game(story(), { single: true });
  assert.throws(() => g.rest()); assert.throws(() => g.wake(0));
});

test('the world is exactly what the ledger says, and loading brings it back', () => {
  const g = new E.Game(story());
  [DEAL, LISTEN, HAUL, WAIT].forEach((i) => g.choose(i));
  const r = g.rest(); g.choose(LISTEN); g.wake(r); g.choose(HAUL);
  const back = new E.Game(story(), { events: JSON.parse(JSON.stringify(g.events)) });
  assert.deepEqual(back.state, g.state);
  assert.deepEqual(back.view(), g.view());
});

test('an edited, cut or reordered ledger is refused; so is another story\'s', () => {
  const g = new E.Game(story()); g.choose(LISTEN); g.choose(HAUL);
  const load = (f) => { const e = g.events; f(e); return () => new E.Game(story(), { events: e }); };
  assert.throws(load((e) => { e[2].what = 'I did not.'; }), /changed after/);
  assert.throws(load((e) => { e.splice(3, 1); }), /out of place/);
  assert.throws(load((e) => { [e[2], e[3]] = [e[3], e[2]]; }), /out of place/);
  const other = story(); other.title = 'x';
  assert.throws(() => new E.Game(other, { events: g.events }), /another version/);
});

test('handing out events does not let anyone change them', () => {
  const g = new E.Game(story()); g.events[0].single = true;
  assert.equal(g.single, false);
});

test('speech is noise until it is learned', () => {
  const g = new E.Game(story());
  assert.match(g.view().text[0], /kraa/);
  g.choose(LISTEN);
  assert.match(g.view().text[0], /hungry/);
});

test('depth 0 people cannot be given a memory', () => {
  const s = story(); s.scenes.pier.choices[0].do.push({ tell: ['post', 'secret'] });
  assert.match(E.checkStory(s).join(), /cannot remember/);
  assert.throws(() => new E.Game(s), /can't run/);
});

test('the story check names dead ends, typos, traps and time running back', () => {
  const s = story();
  s.scenes.pier.choices[0].goto = 'nowhere';
  s.scenes.pier.choices[4].do = [{ hours: -1 }];
  s.scenes.pier.choices[2].do.push({ teleport: 1 });
  s.scenes.inland = { text: 'x' };
  s.scenes.gulls.choices.forEach((c) => { c.if = { flag: 'never' }; });
  const all = E.checkStory(s).join('\n');
  for (const r of [/no scene "nowhere"/, /only runs forward/, /unknown rule/, /not an end/, /stuck/]) assert.match(all, r);
});

test('a dose helps less every time, and lines below it can fire again', () => {
  const s = story(); s.counters.hunger.min = 0;
  s.scenes.pier.choices[0].do = [{ dose: ['hunger', 20, 'doses'] }];
  const g = new E.Game(s);
  g.choose(DEAL); g.choose(HAUL); g.choose(WAIT); g.choose(WAIT); // 40, past the line at 30
  const st = JSON.parse(JSON.stringify(g.state)); assert.ok(st.counters.hunger >= 30);
  const drops = []; const h = new E.Game(s);
  for (const n of [0, 1, 2]) { h.state.counters.hunger = 100; h.choose(LISTEN); drops.push(100 - h.state.counters.hunger); assert.equal(h.state.flags.doses, n + 1); }
  assert.ok(drops[0] === 20 && drops[1] < 20 && drops[2] < drops[1]);
  const k = new E.Game(s); k.state.counters.hunger = 35; k.state.fired['hunger:0'] = true; k.choose(LISTEN);
  assert.equal(k.state.fired['hunger:0'], undefined);
});

test('acts in a void scene are written down as such', () => {
  const s = story(); s.scenes.pier.void = true;
  const g = new E.Game(s); g.choose(LISTEN);
  assert.equal(g.journal()[0].void, true); assert.equal(g.view().void, true);
  const w = new E.Game(story()); w.choose(LISTEN); assert.equal(w.journal()[0].void, false);
});

test('a calendar counts winters', () => {
  const s = story(); s.calendar = { winter: 686, daysPerWinter: 2 };
  const g = new E.Game(s); assert.deepEqual(g.view().when, { era: 1, winter: 686, day: 1, hour: 6 });
  g.choose(WAIT); g.choose(WAIT); assert.equal(g.view().when.winter, 687); assert.equal(g.view().when.day, 1);
});

test('pictures must exist and be described; own words are marked', () => {
  const s = story(); s.images = { a: { file: 'a.jpg' }, b: { file: '../b.jpg', alt: 'b' } }; s.scenes.pier.image = 'c';
  const all = E.checkStory(s).join('\n');
  for (const r of [/image a: needs "alt"/, /image b: needs a plain/, /no image "c"/]) assert.match(all, r);
  const o = story(); o.scenes.pier.text = [{ text: 'His.', own: true }, 'Mine.'];
  assert.deepEqual(new E.Game(o).view().own, [true, false]);
});

test('moving an item moves all of it, and respects what a person can carry', () => {
  const s = story();
  s.scenes.pier.choices[0].do = [{ move: ['fish', 'keeper', 'post'] }];
  const g = new E.Game(s); g.choose(LISTEN);
  assert.equal(g.state.people.post.items.fish, 1); assert.equal(g.state.people.keeper.items.fish, 0);
  s.people.post.items = { oil: 9 }; s.scenes.pier.choices[0].do = [{ move: ['oil', 'post', 'keeper'] }];
  assert.equal(new E.Game(s).view().choices[0].ok, false);
});

test('being given something weightless never counts as a dead end; paying or hauling does', () => {
  const s = story(); s.items.coin = { name: 'coin', weight: 0 };
  const only = (fx) => { s.scenes.gulls.choices = [{ text: 'x', goto: '@return', do: [fx] }]; return E.checkStory(s).join(); };
  assert.equal(only({ item: ['coin', 2] }), '');
  assert.match(only({ item: ['coin', -2] }), /stuck/); assert.match(only({ item: ['oil', 1] }), /stuck/);
});

test('"until" waits for the next time it is that hour', () => {
  const s = story(); s.scenes.pier.choices[4].do = [{ until: 18 }]; s.scenes.pier.choices[0].do = [{ hours: 40 }, { until: 18 }];
  const g = new E.Game(s);
  g.choose(WAIT); assert.deepEqual([g.view().when.day, g.view().when.hour], [1, 18]);
  g.choose(WAIT); assert.deepEqual([g.view().when.day, g.view().when.hour], [2, 18]);
  g.choose(LISTEN); assert.deepEqual([g.view().when.day, g.view().when.hour], [4, 18]);
  s.scenes.pier.choices[4].do = [{ until: 20 }]; assert.match(E.checkStory(s).join(), /hour of the day/);
});

test('a story can open saves from the older versions it names, and no others', () => {
  const old = story(), g = new E.Game(old); g.choose(WAIT);
  const next = story(); next.title = 'Renamed';
  assert.throws(() => new E.Game(next, { events: g.events }), /another version/);
  next.accepts = [g.events[0].story];
  const h = new E.Game(next, { events: g.events }); assert.equal(h.view().scene, g.view().scene);
  h.choose(WAIT); assert.doesNotThrow(() => new E.Game(next, { events: h.events }));
  const bad = JSON.parse(JSON.stringify(g.events)); bad[1].what = 'changed';
  assert.throws(() => new E.Game(next, { events: bad }), /changed after/);
});

test('an edition lets wording change without cutting off saved games, both ways', () => {
  const old = story(); const g = new E.Game(old); g.choose(WAIT); const id = g.events[0].story;
  const next = JSON.parse(JSON.stringify(old)); next.edition = id; next.scenes[Object.keys(next.scenes)[0]].text = ['Said better.'];
  assert.deepEqual(E.checkStory(next), []);
  assert.doesNotThrow(() => new E.Game(next, { events: g.events }));
  const h = new E.Game(next); h.choose(WAIT); assert.equal(h.events[0].story, id);
  assert.doesNotThrow(() => new E.Game(old, { events: h.events }));
  next.edition = 'latest'; assert.match(E.checkStory(next).join(), /edition/);
});

// ---- carrying a finished story into the next one -------------------------
const first = () => { const s = story(); s.scenes.pier.choices[4].goto = 'done'; s.scenes.done = { text: ['Done.'], end: true };
  s.scenes.pier.choices[4].do = [{ set: ['brave', true] }, { use: ['strength', 2] }, { item: ['fish', 1] }, { hours: 1 }]; s.scenes.pier.choices[4].log = 'I waited.'; return s; };
const second = () => { const s = story(); s.title = 'Two'; s.start.day = 9; s.scenes.back = { text: ['Back.'], choices: [{ text: 'Go on', goto: 'pier', do: [] }] };
  s.continues = { file: 'one.json', scene: 'back', drop: ['dull'] }; return s; };

test('a finished story carries its person into the next one, and the ledger says so', () => {
  const one = new E.Game(first()); one.choose(WAIT); const was = one.state;
  const g = new E.Game(second(), { earlier: { story: first(), events: one.events } });
  assert.equal(g.view().scene, 'back'); assert.equal(g.view().when.day, 9); assert.equal(g.state.flags.brave, true);
  assert.deepEqual(g.view().stats, was.people.keeper.stats); assert.equal(g.state.people.keeper.items.fish, was.people.keeper.items.fish);
  assert.deepEqual(g.journal().map((j) => [j.what, j.earlier]).at(-1), ['I waited.', true]);
  const again = new E.Game(second(), { events: g.events }); assert.deepEqual(again.state, g.state);
  const seq = g.rest(); g.choose(g.view().choices[0].i); g.wake(seq); assert.equal(g.state.flags.brave, true); // waking keeps what was carried
  const bad = g.events; bad[0].carried.flags.brave = false; assert.throws(() => new E.Game(second(), { events: bad }), /changed after/);
});

test('only an ended, unbroken save of the right story is carried', () => {
  const g = new E.Game(first());
  assert.throws(() => new E.Game(second(), { earlier: { story: first(), events: g.events } }), /isn't finished/);
  g.choose(WAIT); const bad = g.events; bad[1].scene = 'gulls';
  assert.throws(() => new E.Game(second(), { earlier: { story: first(), events: bad } }), /changed after/);
  assert.throws(() => new E.Game(second(), { earlier: { story: story(), events: g.events } }), /another version/);
  assert.throws(() => new E.Game(story(), { earlier: { story: first(), events: g.events } }), /doesn't continue/);
});

test('dreams, dropped flags and things the next story has no name for stay behind', () => {
  const a = first(); a.items.kite = { name: 'kite', weight: 0 }; a.people.keeper.items.kite = 1;
  a.scenes.pier.choices[4].do.push({ set: ['dull', 1] }); a.scenes.pier.choices[0].log = 'I listened.';
  const one = new E.Game(a); const seq = one.rest(); one.choose(LISTEN); one.wake(seq); one.choose(WAIT);
  const g = new E.Game(second(), { earlier: { story: a, events: one.events } });
  assert.equal('kite' in g.state.people.keeper.items, false); assert.equal('dull' in g.state.flags, false);
  assert.equal(g.journal().some((j) => j.what === 'I listened.'), false);
});

test('a story that continues must name a file and a real scene', () => {
  const s = second(); s.continues = { file: '../one.json', scene: 'nowhere' };
  assert.match(E.checkStory(s).join(), /plain file name.*no scene "nowhere"/);
});

test('through three stories, every carried page still says which one it came from', () => {
  const third = () => { const s = second(); s.title = 'Three'; s.continues = { ...s.continues, file: 'two.json' }; return s; };
  const a = first(); a.title = 'One'; const b = second(); b.title = 'Two'; b.scenes.back.choices.forEach((c) => { c.goto = 'done'; c.log = 'I went on.'; });
  b.scenes.done = { title: 'Done', text: ['It was over.'], end: true };
  const one = new E.Game(a); one.choose(WAIT);
  const two = new E.Game(b, { earlier: { story: a, events: one.events } }); two.choose(two.view().choices[0].i);
  const parts = (g) => [...new Set(g.journal().map((j) => j.part))];
  assert.deepEqual(parts(new E.Game(third(), { earlier: { story: b, events: two.events } })), ['One', 'Two']);
  // a save from before pages were labelled: the story may name the first one itself
  const old = two.events.map((e) => ({ ...e })); old[0].carried.journal.forEach((j) => delete j.part);
  let prev = '0'.repeat(16); old.forEach((e) => { e.prev = prev; e.mark = E.markOf(e); prev = e.mark; });
  const t = third(); t.continues.before = 'The First';
  assert.deepEqual(parts(new E.Game(t, { earlier: { story: b, events: old } })), ['The First', 'Two']);
});
