import {readFileSync} from 'node:fs';
import {parse} from './parse.mjs';
for (const [file, url] of process.argv.slice(2).map((a) => a.split('='))) {
	const r = parse(readFileSync(file, 'utf8'), url);
	const kinds = r.problems.reduce((m, p) => ((m[p.split(':')[0]] = (m[p.split(':')[0]] ?? 0) + 1), m), {});
	console.log(JSON.stringify({url, bytes: readFileSync(file).length, title: r.title, summary: Boolean(r.summary), baseUrl: r.baseUrl, ...r.stats, problems: kinds, first: r.problems.slice(0, 2)}));
}
