// Scores saved routing results two ways, from the raw model replies.
//   rightPage: the reply names a target page, as .md, .html or no extension.
//   exactLink: the reply is a link copied exactly from the llms.txt.
//   rightPageCorrected: the same, with the targets in corrections.mjs added after the first run.
//   invented:  the reply names a page that the llms.txt doesn't list at all.
// Usage: node score.mjs results/*.json
import {readFileSync} from 'node:fs';
import {parse} from './parse.mjs';
import {questions} from './questions.mjs';
import {corrections} from './corrections.mjs';

const page = (u) => { try { return new URL(u, 'https://vitest.dev/').pathname.replace(/^\//, '').replace(/\.(md|html)$/, '').replace(/\/$/, '').toLowerCase(); } catch { return null; } };
const targets = Object.fromEntries(questions.map((q) => [q.id, q.targets]));

for (const file of process.argv.slice(2)) {
	const run = JSON.parse(readFileSync(file, 'utf8'));
	const links = parse(readFileSync(run.file, 'utf8'), 'https://vitest.dev/llms.txt').sections.flatMap((s) => s.links.map((l) => l.url));
	const listedPages = new Set(links.map(page));
	const n = {rightPage: 0, rightPageCorrected: 0, exactLink: 0, invented: 0};
	for (const r of run.results) {
		const raw = r.text.trim().match(/\S+/)?.[0] ?? '';
		const p = page(raw);
		if (targets[r.id].includes(p)) n.rightPage++;
		if (targets[r.id].concat(corrections[r.id] ?? []).includes(p)) n.rightPageCorrected++;
		if (links.includes(new URL(raw, 'https://vitest.dev/').href)) n.exactLink++;
		if (!listedPages.has(p)) n.invented++;
	}
	console.log(JSON.stringify({label: run.label, of: run.results.length, ...n}));
}
