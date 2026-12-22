import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { table } from '../table/table.mjs';
const demo = () => JSON.parse(readFileSync(new URL('../stories/demo.json', import.meta.url), 'utf8'));

test('every scene of a story is on the table, and the demo has no lost scenes', () => {
  const s = demo(), t = table(s);
  for (const id of Object.keys(s.scenes)) assert.ok(t.includes(`| ${id} |`), id);
  assert.match(t, /Rules: nothing wrong/); assert.match(t, /nobody can reach: none/);
});
test('a lost scene and an unused picture are named', () => {
  const s = demo(); s.scenes.attic = { text: ['Dust.'], end: true }; s.images = { cat: { file: 'cat.jpg', alt: 'A cat | asleep.' } };
  const t = table(s); assert.match(t, /nobody can reach: attic/); assert.match(t, /nobody uses: cat/); assert.match(t, /A cat \/ asleep\./);
});
