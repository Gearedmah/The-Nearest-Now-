/* Unea text engine v0.2. Holds rules, no story. Works in Node and as a plain
 * browser script (global UneaEngine). See ../DESIGN.md for the why. */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make();
  else root.UneaEngine = make();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // ---- marks -------------------------------------------------------------
  const K = [], H0 = [];
  (function () {
    const frac = (x) => ((x - Math.floor(x)) * 4294967296) | 0;
    for (let n = 2; K.length < 64; n++) {
      let prime = true;
      for (let d = 2; d * d <= n; d++) if (n % d === 0) { prime = false; break; }
      if (!prime) continue;
      if (H0.length < 8) H0.push(frac(Math.sqrt(n)));
      K.push(frac(Math.cbrt(n)));
    }
  })();

  function sha256(text) {
    const src = new TextEncoder().encode(text);
    const buf = new Uint8Array(((src.length + 72) >> 6) << 6);
    buf.set(src);
    buf[src.length] = 0x80;
    const dv = new DataView(buf.buffer);
    dv.setUint32(buf.length - 8, Math.floor(src.length / 536870912));
    dv.setUint32(buf.length - 4, (src.length << 3) >>> 0);
    const h = H0.slice(), w = new Int32Array(64);
    const rot = (x, n) => (x >>> n) | (x << (32 - n));
    for (let o = 0; o < buf.length; o += 64) {
      for (let i = 0; i < 16; i++) w[i] = dv.getInt32(o + i * 4);
      for (let i = 16; i < 64; i++) {
        const a = w[i - 15], b = w[i - 2];
        w[i] = (w[i - 16] + (rot(a, 7) ^ rot(a, 18) ^ (a >>> 3)) +
          w[i - 7] + (rot(b, 17) ^ rot(b, 19) ^ (b >>> 10))) | 0;
      }
      let [a, b, c, d, e, f, g, x] = h;
      for (let i = 0; i < 64; i++) {
        const t1 = (x + (rot(e, 6) ^ rot(e, 11) ^ rot(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0;
        const t2 = ((rot(a, 2) ^ rot(a, 13) ^ rot(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
        x = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
      }
      [a, b, c, d, e, f, g, x].forEach((v, i) => { h[i] = (h[i] + v) | 0; });
    }
    return h.map((v) => (v >>> 0).toString(16).padStart(8, '0')).join('');
  }

  /** JSON with sorted keys, so the same event always gives the same mark. */
  function canon(v) {
    if (Array.isArray(v)) return '[' + v.map(canon).join(',') + ']';
    if (v && typeof v === 'object') {
      return '{' + Object.keys(v).filter((k) => v[k] !== undefined).sort()
        .map((k) => JSON.stringify(k) + ':' + canon(v[k])).join(',') + '}';
    }
    return JSON.stringify(v);
  }
  const GENESIS = '0'.repeat(16);
  const markOf = (event) => {
    const { mark, ...rest } = event;
    return sha256(canon(rest)).slice(0, 16);
  };
  const copy = (v) => JSON.parse(JSON.stringify(v));
  const tidy = (n) => Math.round(n * 1e6) / 1e6;

  // ---- checking a story --------------------------------------------------
  const STATS = ['strength', 'mental', 'endurance'];
  const CONDS = ['flag', 'min', 'has', 'stat', 'counter', 'remembers', 'as', 'all', 'any', 'not'];
  const EFFECTS = ['use', 'item', 'set', 'add', 'counter', 'rearm', 'tell', 'as', 'place', 'hours', 'dose', 'move', 'until'];

  /** Every problem found in a story, as plain sentences. Empty means it can run. */
  function checkStory(s) {
    const bad = [];
    const people = s.people || {}, items = s.items || {}, counters = s.counters || {}, scenes = s.scenes || {};
    const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
    const person = (p, at) => { if (p !== undefined && !own(people, p)) bad.push(`${at}: no person "${p}"`); };
    const mind = (p, at) => {
      person(p, at);
      if (own(people, p) && !(people[p].depth >= 1)) bad.push(`${at}: "${p}" is depth 0 and cannot remember`);
    };
    const one = (o, names, at) => {
      const k = Object.keys(o || {});
      if (k.length !== 1 || !names.includes(k[0])) { bad.push(`${at}: unknown rule ${JSON.stringify(o)}`); return null; }
      return k[0];
    };
    const cond = (c, at) => {
      if (!c) return;
      const k = one(c, CONDS, at), v = k && c[k];
      if (k === 'all' || k === 'any') v.forEach((x) => cond(x, at));
      if (k === 'not') cond(v, at);
      if (k === 'has') { if (!own(items, v[0])) bad.push(`${at}: no item "${v[0]}"`); person(v[2], at); }
      if (k === 'stat') { if (!STATS.includes(v[0])) bad.push(`${at}: no stat "${v[0]}"`); person(v[2], at); }
      if (k === 'counter' && !own(counters, v[0])) bad.push(`${at}: no counter "${v[0]}"`);
      if (k === 'remembers') mind(v[0], at);
      if (k === 'as') person(v, at);
    };
    const lines = (t, at) => (Array.isArray(t) ? t : [t]).forEach((x) => {
      if (typeof x === 'string') return;
      if (!x || typeof x.text !== 'string') bad.push(`${at}: a line has no text`);
      else cond(x.if, at);
    });
    const goto = (g, at) => { if (g !== '@return' && !own(scenes, g)) bad.push(`${at}: no scene "${g}"`); };

    if (!(s.hoursPerDay > 0)) bad.push('hoursPerDay must be above 0');
    if (s.calendar && !(s.calendar.daysPerWinter > 0 && s.calendar.winter >= 0)) bad.push('calendar needs daysPerWinter and winter');
    for (const [id, m] of Object.entries(s.images || {})) {
      if (!/^[\w-]+\.(jpg|png|webp|svg)$/.test(m.file || '')) bad.push(`image ${id}: needs a plain file name`);
      if (!m.alt) bad.push(`image ${id}: needs "alt", for players who can't see it`);
    }
    if (s.edition !== undefined && !/^[0-9a-f]{16}$/.test(s.edition)) bad.push('edition must be 16 characters, 0-9 and a-f');
    if (s.continues) {
      if (!/^[\w-]+\.json$/.test(s.continues.file || '')) bad.push('continues.file needs a plain file name');
      goto(s.continues.scene, 'continues');
      if (s.continues.before !== undefined && typeof s.continues.before !== 'string') bad.push('continues.before must be a title');
    }
    if (!s.start || !own(scenes, s.start.scene)) bad.push('start.scene is missing');
    if (!s.start || !own(people, s.start.as)) bad.push('start.as is missing');
    for (const [id, p] of Object.entries(people)) {
      if (![0, 1, 2].includes(p.depth)) bad.push(`person ${id}: depth must be 0, 1 or 2`);
      if (p.stats) STATS.forEach((k) => { if (!(p.stats[k] >= 0)) bad.push(`person ${id}: ${k} is missing`); });
      Object.keys(p.items || {}).forEach((i) => { if (!own(items, i)) bad.push(`person ${id}: no item "${i}"`); });
    }
    for (const [id, c] of Object.entries(counters)) {
      cond(c.while, `counter ${id}`);
      (c.lines || []).forEach((l) => { if (typeof l.what !== 'string' || typeof l.at !== 'number') bad.push(`counter ${id}: a line needs "at" and "what"`); });
    }
    (s.interrupts || []).forEach((n, i) => { cond(n.if, `interrupt ${i}`); if (!n.if) bad.push(`interrupt ${i}: needs an "if"`); goto(n.scene, `interrupt ${i}`); });
    for (const [id, sc] of Object.entries(scenes)) {
      lines(sc.text, `scene ${id}`);
      if (sc.image !== undefined && !own(s.images || {}, sc.image)) bad.push(`scene ${id}: no image "${sc.image}"`);
      if (!sc.end && !(sc.choices || []).length) bad.push(`scene ${id}: no choices and not an end`);
      if ((sc.choices || []).length && !sc.choices.some((c) => !c.if && !c.need && !(c.do || []).some((e) => (e.move && (people[e.move[2]] || {}).stats) || (e.item && (e.item[1] < 0 || (items[e.item[0]] || {}).weight > 0))))) {
        bad.push(`scene ${id}: every choice can be blocked, so a player could get stuck`);
      }
      (sc.choices || []).forEach((c, i) => {
        const at = `scene ${id}, choice ${i}`;
        if (typeof c.text !== 'string') bad.push(`${at}: no text`);
        cond(c.if, at); if (c.need) cond(c.need.if, at); goto(c.goto, at);
        if (c.log !== undefined) lines(c.log, at);
        (c.do || []).forEach((e) => {
          const k = one(e, EFFECTS, at), v = k && e[k];
          if (k === 'use') { if (!STATS.includes(v[0])) bad.push(`${at}: no stat "${v[0]}"`); if (!(v[1] > 0)) bad.push(`${at}: uses must be above 0`); }
          if (k === 'item') { if (!own(items, v[0])) bad.push(`${at}: no item "${v[0]}"`); person(v[2], at); }
          if (k === 'dose' && (!own(counters, v[0]) || !(v[1] > 0) || typeof v[2] !== 'string')) bad.push(`${at}: a dose needs a counter, an amount and a flag`);
          if ((k === 'counter' && !own(counters, v[0])) || (k === 'rearm' && !own(counters, v))) bad.push(`${at}: no counter`);
          if (k === 'move') { if (!own(items, v[0])) bad.push(`${at}: no item "${v[0]}"`); [v[1], v[2]].forEach((p) => (p === undefined ? bad.push(`${at}: move needs an item, from and to`) : person(p, at))); }
          if (k === 'tell') mind(v[0], at);
          if (k === 'as') { person(v, at); if (own(people, v) && !people[v].stats) bad.push(`${at}: "${v}" has no stats, so can't be played`); }
          if (k === 'until' && !(v >= 0 && v < s.hoursPerDay)) bad.push(`${at}: "until" needs an hour of the day`);
          if (k === 'hours' && !(v >= 0)) bad.push(`${at}: time only runs forward`);
        });
      });
    }
    return bad;
  }

  // ---- reading the ledger ------------------------------------------------
  /** seq numbers that were lived in a dream: after a rest that was woken to. */
  function dreamtSet(events) {
    const out = new Set();
    for (const e of events) if (e.kind === 'wake') for (let i = e.to + 1; i < e.seq; i++) out.add(i);
    return out;
  }

  function check(cond, st) {
    if (!cond) return true;
    const k = Object.keys(cond)[0], v = cond[k];
    switch (k) {
      case 'all': return v.every((c) => check(c, st));
      case 'any': return v.some((c) => check(c, st));
      case 'not': return !check(v, st);
      case 'flag': return Array.isArray(v) ? st.flags[v[0]] === v[1] : !!st.flags[v];
      case 'min': return (st.flags[v[0]] || 0) >= v[1];
      case 'has': return ((st.people[v[2] || st.as].items)[v[0]] || 0) >= v[1];
      case 'stat': return st.people[v[2] || st.as].stats[v[0]] >= v[1];
      case 'counter': return st.counters[v[0]] >= v[1];
      case 'remembers': return st.people[v[0]].knows.includes(v[1]);
      case 'as': return st.as === v;
      default: throw new Error('unknown condition ' + k);
    }
  }

  function usesFor(story, gained) {
    const g = story.growth || {};
    return Math.ceil((g.firstUses || 2) * Math.pow(g.harder || 1.5, gained));
  }

  /** One effect on a state. The only place anything ever changes. */
  function apply(story, st, fx) {
    const k = Object.keys(fx)[0], v = fx[k];
    if (k === 'use') {
      const p = st.people[st.as];
      p.used[v[0]] += v[1];
      while (p.used[v[0]] >= usesFor(story, p.gained[v[0]])) {
        p.used[v[0]] -= usesFor(story, p.gained[v[0]]);
        p.gained[v[0]] += 1;
        p.stats[v[0]] += 1;
      }
    } else if (k === 'item') {
      const it = st.people[v[2] || st.as].items;
      it[v[0]] = (it[v[0]] || 0) + v[1];
    } else if (k === 'move') { // all of one item, from one person or place to another
      const a = st.people[v[1]].items, b = st.people[v[2]].items;
      b[v[0]] = (b[v[0]] || 0) + (a[v[0]] || 0); a[v[0]] = 0;
    } else if (k === 'set') st.flags[v[0]] = v[1];
    else if (k === 'add') st.flags[v[0]] = (st.flags[v[0]] || 0) + v[1];
    else if (k === 'counter') st.counters[v[0]] = clamp(story.counters[v[0]], st.counters[v[0]] + v[1]);
    else if (k === 'rearm') rearm(st, v);
    else if (k === 'dose') { // relief that shrinks every time it's used
      const had = st.flags[v[2]] || 0;
      st.counters[v[0]] = clamp(story.counters[v[0]], st.counters[v[0]] - v[1] / (1 + had / 4));
      st.flags[v[2]] = had + 1;
      story.counters[v[0]].lines && story.counters[v[0]].lines.forEach((l, i) => { if (st.counters[v[0]] < l.at) delete st.fired[`${v[0]}:${i}`]; });
    }
    else if (k === 'tell') { if (!st.people[v[0]].knows.includes(v[1])) st.people[v[0]].knows.push(v[1]); }
    else if (k === 'as') st.as = v;
    else if (k === 'place') st.place = v;
  }
  const rearm = (st, id) => Object.keys(st.fired).forEach((f) => { if (f.startsWith(id + ':')) delete st.fired[f]; });
  function clamp(c, n) {
    if (c.min !== undefined) n = Math.max(c.min, n);
    if (c.max !== undefined) n = Math.min(c.max, n);
    return tidy(n);
  }

  function weight(story, st, who) {
    return Object.entries(st.people[who].items).reduce((n, [i, c]) => n + (story.items[i].weight || 0) * c, 0);
  }
  const capacity = (story, st, who) => st.people[who].stats ? st.people[who].stats.strength * (story.carryPerStrength || 5) : Infinity;

  function firstState(story, carried) {
    const people = {};
    for (const [id, p] of Object.entries(story.people)) {
      people[id] = {
        stats: p.stats ? copy(p.stats) : null, items: copy(p.items || {}), knows: [],
        used: { strength: 0, mental: 0, endurance: 0 }, gained: { strength: 0, mental: 0, endurance: 0 },
      };
    }
    const counters = {};
    for (const [id, c] of Object.entries(story.counters || {})) counters[id] = c.start || 0;
    const st = { hours: (story.start.day - 1) * story.hoursPerDay + story.start.hour, place: story.start.place, as: story.start.as,
      scene: null, ret: null, inInterrupt: null, flags: {}, people, counters, fired: {} };
    if (carried) {
      st.flags = copy(carried.flags); Object.assign(st.counters, carried.counters);
      for (const [id, p] of Object.entries(carried.people)) Object.assign(people[id], copy(p));
    }
    return st;
  }

  /** What a finished story hands to the one after it: people both stories know,
   *  what they carry and remember, flags, shared counters, and the journal. */
  function carry(story, earlier) {
    if (!story.continues) throw new Error('This story doesn\'t continue another one');
    const g = new Game(earlier.story, { events: earlier.events });
    if (!earlier.story.scenes[g.state.scene].end) throw new Error('That game isn\'t finished yet. Play it to its end, then bring it here.');
    const both = (a, b) => Object.keys(a || {}).filter((k) => Object.prototype.hasOwnProperty.call(b || {}, k));
    const pick = (o, ks) => Object.fromEntries(ks.map((k) => [k, copy(o[k])]));
    const drop = story.continues.drop || [];
    return {
      flags: pick(g.state.flags, Object.keys(g.state.flags).filter((k) => !drop.includes(k))),
      counters: pick(g.state.counters, both(g.state.counters, story.counters)),
      people: Object.fromEntries(both(g.state.people, story.people).map((id) => {
        const p = copy(g.state.people[id]);
        p.items = pick(p.items, both(p.items, story.items));
        if (!p.stats) delete p.stats; // a person may gain stats in the next story
        return [id, p];
      })),
      journal: g.journal().filter((j) => !j.dreamt).map(({ seq, dreamt, ...j }) =>
        ({ ...j, part: j.part || (j.earlier && story.continues.before) || earlier.story.title })), // which story wrote the line
      from: { story: g._events[0].story, last: g._events[g._events.length - 1].mark },
    };
  }

  function step(story, st, e) {
    if (e.kind === 'act') e.fx.forEach((f) => apply(story, st, f));
    else if (e.kind === 'time') {
      for (const [id, c] of Object.entries(story.counters || {})) {
        if (check(c.while, st)) st.counters[id] = clamp(c, st.counters[id] + c.perHour * e.hours);
      }
      st.hours = tidy(st.hours + e.hours);
    } else if (e.kind === 'world') { st.fired[`${e.counter}:${e.line}`] = true; e.fx.forEach((f) => apply(story, st, f)); }
    else if (e.kind === 'enter') {
      st.scene = e.scene; st.ret = e.ret === undefined ? null : e.ret;
      st.inInterrupt = e.interrupt === undefined ? null : e.interrupt;
      if (story.scenes[e.scene].place) st.place = story.scenes[e.scene].place;
    }
    return st;
  }

  /** The world as the ledger says it is. Dreamt events don't count. */
  function replay(story, events) {
    const dreamt = dreamtSet(events);
    return events.reduce((st, e) => (dreamt.has(e.seq) ? st : step(story, st, e)), firstState(story, events[0] && events[0].carried));
  }

  /** The name a saved game knows its story by: a hash of the whole story, or `edition`,
   *  which an author keeps the same while only the wording changes. */
  const idOf = (story) => story.edition || sha256(canon(story)).slice(0, 16);

  /** Why a ledger can't be trusted, or null. Catches edits, gaps and reordering.
   *  It can't catch lines cut off the end, or a rewrite with every mark redone. */
  function checkLedger(story, events) {
    if (!Array.isArray(events) || !events.length || events[0].kind !== 'begin') return 'the ledger has no beginning';
    let prev = GENESIS;
    for (let i = 0; i < events.length; i++) {
      const e = events[i];
      if (e.seq !== i) return `event ${i} is out of place`;
      if (e.prev !== prev) return `event ${i} doesn't follow the one before it`;
      if (e.mark !== markOf(e)) return `event ${i} was changed after it was written`;
      prev = e.mark;
    }
    if (events[0].story !== idOf(story) && !(story.accepts || []).includes(events[0].story)) return 'this ledger belongs to another version of the story';
    return null;
  }

  // ---- a game ------------------------------------------------------------
  class Game {
    /** opts: { single: one life, no waking; clock: () => real time text;
     *  events: a saved game; earlier: { story, events }, a finished game this story continues } */
    constructor(story, opts) {
      const bad = checkStory(story);
      if (bad.length) throw new Error('This story can\'t run:\n' + bad.join('\n'));
      opts = opts || {};
      this.story = story;
      this.clock = opts.clock;
      this._events = [];
      if (opts.events) {
        const why = checkLedger(story, opts.events);
        if (why) throw new Error('Can\'t load: ' + why);
        this._events = copy(opts.events);
        this.state = replay(story, this._events);
      } else {
        const carried = opts.earlier && carry(story, opts.earlier);
        this.state = firstState(story, carried);
        this._write({ kind: 'begin', by: 'world', story: idOf(story), single: !!opts.single, ...(carried ? { carried } : {}) });
        this._enter(carried ? story.continues.scene : story.start.scene);
      }
    }

    get events() { return copy(this._events); }
    get single() { return this._events[0].single; }

    _when(hours) {
      const h = this.story.hoursPerDay;
      const d = Math.floor(hours / h), c = this.story.calendar;
      if (c) return { era: this.story.start.era, winter: c.winter + Math.floor(d / c.daysPerWinter), day: d % c.daysPerWinter + 1, hour: tidy(hours % h) };
      return { era: this.story.start.era, day: d + 1, hour: tidy(hours % h) };
    }

    _write(e) {
      const last = this._events[this._events.length - 1];
      const full = { seq: this._events.length, when: this._when(this.state.hours), where: this.state.place, as: this.state.as,
        ...copy(e), prev: last ? last.mark : GENESIS };
      if (this.clock) full.real = this.clock();
      full.mark = markOf(full);
      this._events.push(full);
      if (e.kind === 'wake') this.state = replay(this.story, this._events);
      else step(this.story, this.state, full);
      return full;
    }

    /** Let time run. Far-off things move as one number; a crossed line writes one event. */
    _pass(hours) {
      let left = hours;
      for (;;) {
        let next = null;
        for (const [id, c] of Object.entries(this.story.counters || {})) {
          const now = this.state.counters[id], moving = check(c.while, this.state) && c.perHour > 0;
          (c.lines || []).forEach((line, i) => {
            if (this.state.fired[`${id}:${i}`]) return;
            const dt = now >= line.at ? 0 : moving ? (line.at - now) / c.perHour : Infinity;
            if (dt <= left + 1e-9 && (!next || dt < next.dt)) next = { dt, id, i, line };
          });
        }
        const go = next ? Math.min(next.dt, left) : left;
        if (go > 1e-9) { this._write({ kind: 'time', by: 'world', hours: tidy(go) }); left = tidy(left - go); }
        if (!next) return;
        // land exactly on the line, so rounding can't leave it a hair short
        const gap = tidy(next.line.at - this.state.counters[next.id]);
        this._write({ kind: 'world', by: 'world', counter: next.id, line: next.i, what: next.line.what,
          ...(next.line.where ? { where: next.line.where } : {}), ...(next.line.inner ? { inner: true } : {}), fx: gap > 0 ? [{ counter: [next.id, gap] }] : [] });
      }
    }

    _enter(target) {
      let from = null;
      if (target === '@return') { from = this.state.inInterrupt; target = this.state.ret; }
      const list = this.story.interrupts || [];
      const i = list.findIndex((n, j) => j !== from && check(n.if, this.state));
      if (i >= 0) this._write({ kind: 'enter', by: 'world', scene: list[i].scene, ret: target, interrupt: i });
      else this._write({ kind: 'enter', by: 'player', scene: target });
    }

    /** Why a choice can't be taken right now, or null. */
    _blocked(c) {
      if (c.need && !check(c.need.if, this.state)) return c.need.why;
      const trial = copy(this.state);
      for (const f of c.do || []) {
        if (f.hours !== undefined || f.until !== undefined) continue;
        apply(this.story, trial, f);
        if (f.move && weight(this.story, trial, f.move[2]) > capacity(this.story, trial, f.move[2])) return 'Too heavy to carry with everything else.';
        if (!f.item) continue;
        const who = f.item[2] || trial.as;
        if (trial.people[who].items[f.item[0]] < 0) return `Not enough ${this.story.items[f.item[0]].name}.`;
        if (f.item[1] > 0 && weight(this.story, trial, who) > capacity(this.story, trial, who)) return 'Too heavy to carry with everything else.';
      }
      return null;
    }

    _render(text) { return this._lines(text).map((t) => t.text); }

    /** Lines that apply now. `own` marks the author's own words, set by the story. */
    _lines(text) {
      const lang = this.story.language;
      const say = (s) => s.replace(/\[\[(\w+)\]\]/g, (_, w) => {
        const word = lang && lang.words[w];
        if (!word) return w;
        return (this.state.flags[lang.flag] || 0) >= word.need ? word.means : word.sound;
      });
      return (Array.isArray(text) ? text : [text]).map((t) => (typeof t === 'string' ? { text: t } : t))
        .filter((t) => check(t.if, this.state)).map((t) => ({ text: say(t.text), own: !!t.own }));
    }

    view() {
      const st = this.state, sc = this.story.scenes[st.scene], me = st.people[st.as];
      const dreamt = dreamtSet(this._events);
      const seen = new Set(this._events.filter((e) => e.kind === 'act' && dreamt.has(e.seq)).map((e) => e.scene + '#' + e.choice));
      return {
        scene: st.scene, title: sc.title || '', text: this._render(sc.text), own: this._lines(sc.text).map((t) => t.own),
        image: sc.image || null, void: !!sc.void, end: !!sc.end, interrupt: st.inInterrupt !== null,
        choices: (sc.choices || []).map((c, i) => ({ c, i })).filter(({ c }) => check(c.if, st)).map(({ c, i }) => {
          const why = this._blocked(c);
          return { i, text: this._render(c.text)[0], ok: !why, why, dreamt: seen.has(st.scene + '#' + i) };
        }),
        who: this.story.people[st.as].name, place: st.place, when: this._when(st.hours),
        stats: copy(me.stats),
        items: Object.entries(me.items).filter(([, n]) => n > 0).map(([id, n]) => ({ id, name: this.story.items[id].name, n, weight: this.story.items[id].weight || 0 })),
        weight: weight(this.story, st, st.as), capacity: capacity(this.story, st, st.as), single: this.single,
      };
    }

    choose(i) {
      const scene = this.state.scene, c = (this.story.scenes[scene].choices || [])[i];
      if (!c || !check(c.if, this.state)) throw new Error('There is no such choice here');
      const why = this._blocked(c);
      if (why) throw new Error(why);
      const fx = (c.do || []).filter((f) => f.hours === undefined && f.until === undefined);
      const day = this.story.hoursPerDay;
      const hours = (c.do || []).reduce((n, f) => {
        if (f.until === undefined) return n + (f.hours || 0);
        const wait = tidy(((f.until - (this.state.hours + n)) % day + day) % day);
        return n + (wait || (n ? 0 : day)); // on the hour already: only a choice with no other time waits a whole day
      }, 0);
      const what = c.log === undefined ? undefined : this._render(c.log).join(' ');
      this._write({ kind: 'act', by: 'player', scene, choice: i, fx, ...(what ? { what } : {}), ...(this.story.scenes[scene].void ? { void: true } : {}) });
      this._pass(hours); // a choice's time passes after its effects
      this._enter(c.goto);
      return this.view();
    }

    rest() {
      if (this.single) throw new Error('A single life has no rests to wake from');
      return this._write({ kind: 'rest', by: 'player' }).seq;
    }

    /** Rests you can still wake at, newest first. */
    rests() {
      const dreamt = dreamtSet(this._events);
      return this._events.filter((e) => e.kind === 'rest' && !dreamt.has(e.seq)).map((e) => ({ seq: e.seq, when: e.when, where: e.where })).reverse();
    }

    wake(seq) {
      if (this.single) throw new Error('In a single life, nothing was a dream');
      if (!this.rests().some((r) => r.seq === seq)) throw new Error('There is no such rest to wake at');
      this._write({ kind: 'wake', by: 'player', to: seq });
      return this.view();
    }

    /** What happened, in order. Dreamt lines are kept and marked. */
    journal() {
      const dreamt = dreamtSet(this._events);
      const before = ((this._events[0].carried || {}).journal || []).map((j) => ({ ...j, dreamt: false, earlier: true }));
      return before.concat(this._events.filter((e) => e.what).map((e) => ({ seq: e.seq, when: e.when, where: e.where, as: this.story.people[e.as].name, by: e.by, what: e.what, dreamt: dreamt.has(e.seq), void: !!e.void, inner: !!e.inner })));
    }
  }

  return { Game, checkStory, checkLedger, replay, dreamtSet, sha256, canon, markOf, STATS };
});
