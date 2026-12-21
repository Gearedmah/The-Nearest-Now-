// Puts one story and the engine into a single page that opens anywhere.
//   node build.mjs stories/demo.json dist/demo.html
// Pictures named in the story come from an "images" folder beside it.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join, extname } from 'node:path';
import { createRequire } from 'node:module';
const { checkStory } = createRequire(import.meta.url)('./engine/engine.js');

const [from, to] = process.argv.slice(2);
if (!from || !to) { console.error('Usage: node build.mjs STORY.json OUT.html'); process.exit(2); }
const story = JSON.parse(readFileSync(from, 'utf8'));
const bad = checkStory(story);
if (bad.length) { console.error(bad.join('\n')); process.exit(1); }
// a story that continues another carries that story's rules, to read its saves with
const earlier = story.continues ? JSON.parse(readFileSync(join(dirname(from), story.continues.file), 'utf8')) : null;
if (earlier && checkStory(earlier).length) { console.error(`${story.continues.file} doesn't pass the story check`); process.exit(1); }
const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8');
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const kind = { '.jpg': 'jpeg', '.png': 'png', '.webp': 'webp', '.svg': 'svg+xml' };
const pics = Object.fromEntries(Object.entries(story.images || {}).map(([id, m]) =>
  [id, `data:image/${kind[extname(m.file)]};base64,` + readFileSync(join(dirname(from), 'images', m.file)).toString('base64')]));
const page = read('./play/shell.html')
  .replace('__TITLE__', () => esc(story.title))
  .replace('__STORY__', () => JSON.stringify(story).replace(/</g, '\\u003c'))
  .replace('__EARLIER__', () => JSON.stringify(earlier).replace(/</g, '\\u003c'))
  .replace('__PICS__', () => JSON.stringify(pics))
  .replace('__ENGINE__', () => read('./engine/engine.js'));
mkdirSync(dirname(to), { recursive: true });
writeFileSync(to, page);
console.log(`${to}: ${(page.length / 1024).toFixed(0)} KB`);
