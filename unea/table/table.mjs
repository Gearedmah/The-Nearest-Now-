#!/usr/bin/env node
// Turn a story file into the lists a Checker and an Artist need (markdown, on the screen).
//   node table/table.mjs STORY.json [--pictures]
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { checkStory } = createRequire(import.meta.url)('../engine/engine.js');

export function table(story, only) {
  const S = story.scenes, ids = Object.keys(S), out = [], cell = (s) => String(s ?? '').replace(/\|/g, '/').replace(/\s+/g, ' ').trim();
  const name = (id) => cell(S[id]?.title || id);
  const ways = (id) => [...new Set((S[id].choices || []).map((c) => c.goto).filter((g) => g && g !== id))];
  // every scene named anywhere in a scene's rules counts as a way on, so nothing is called lost by mistake
  const named = (v) => typeof v === 'string' ? (S[v] ? [v] : []) : v && typeof v === 'object' ? Object.values(v).flatMap(named) : [];
  const seen = new Set(), todo = [story.start.scene, story.continues?.scene, ...named({ ...story, scenes: 0, images: 0 })].filter((x) => S[x]);
  while (todo.length) { const id = todo.pop(); if (seen.has(id)) continue; seen.add(id); todo.push(...named({ ...S[id], text: 0, title: 0, image: 0 })); }
  const used = {}; for (const id of ids) if (S[id].image) (used[S[id].image] ||= []).push(id);
  const pics = Object.entries(story.images || {}), lost = ids.filter((id) => !seen.has(id)), spare = pics.filter(([p]) => !used[p]).map(([p]) => p);
  if (!only) {
    out.push(`### ${cell(story.title)}: scenes`, '', '| Scene | Title | Place | Leads to | Picture |', '|---|---|---|---|---|');
    for (const id of ids) out.push(`| ${id} | ${name(id)} | ${cell(S[id].place)} | ${S[id].end ? '(the end)' : ways(id).map(name).join(', ')} | ${cell(S[id].image)} |`);
    const bad = checkStory(story);
    out.push('', `### ${cell(story.title)}: what the check found`, '', `- Rules: ${bad.length ? bad.join('; ') : 'nothing wrong'}`, `- Scenes nobody can reach: ${lost.join(', ') || 'none'}`,
      `- Pictures nobody uses: ${spare.join(', ') || 'none'}`, `- Scenes with no picture: ${ids.filter((id) => !S[id].image).length} of ${ids.length}`, '');
  }
  if (pics.length) { out.push(`### ${cell(story.title)}: pictures`, '', '| Picture | Scene | What it shows now |', '|---|---|---|');
    for (const [p, m] of pics) out.push(`| ${p} | ${(used[p] || []).map(name).join(', ')} | ${cell(m.alt)} |`); out.push(''); }
  return out.join('\n');
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) {
  const [file, flag] = process.argv.slice(2);
  if (!file) { console.error('Usage: node table/table.mjs STORY.json [--pictures]'); process.exit(2); }
  console.log(table(JSON.parse(readFileSync(file, 'utf8')), flag === '--pictures'));
}
