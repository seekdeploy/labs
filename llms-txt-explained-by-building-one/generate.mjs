// Generates llms.txt for the Vitest docs, in two variants that differ only in link notes.
// Usage: node generate.mjs <docs dir> <out dir>
import {readFileSync, readdirSync, writeFileSync, statSync} from 'node:fs';
import {join, relative} from 'node:path';

const [docs, out] = process.argv.slice(2);

// Hand-written: section names and a one-line summary each. Order matters: first match wins.
const SECTIONS = [
	['guide/mocking', 'Mocking', 'How to fake functions, modules, classes, timers, dates, globals, files and network requests.'],
	['guide/learn', 'Tutorials', 'Step-by-step lessons for people new to testing or to Vitest.'],
	['guide/recipes', 'Recipes', 'Short solutions to specific problems.'],
	['guide/migration', 'Migration', 'Moving to Vitest from Jest or Mocha, and between Vitest versions.'],
	['guide/browser', 'Browser Mode', 'Running tests in a real browser.'],
	['guide/advanced', 'Advanced guides', 'Custom pools, reporters and the Node API.'],
	['guide', 'Guide', 'Concepts and how-to guides: coverage, snapshots, environments, projects, debugging and performance.'],
	['api/browser', 'Browser API', 'APIs available in Browser Mode.'],
	['api/advanced', 'Advanced API', 'Programmatic APIs for tools built on Vitest.'],
	['api', 'Test API', 'test, describe, expect, vi and hooks.'],
	['config/browser', 'Browser config', 'Options under test.browser.'],
	['config', 'Config', 'One page per configuration option.'],
];

function walk(dir) {
	return readdirSync(dir).flatMap((f) => {
		const p = join(dir, f);
		if (statSync(p).isDirectory()) return f === 'snippets' || f === 'examples' ? [] : walk(p);
		return f.endsWith('.md') ? [p] : [];
	});
}

// The first prose sentence after the H1: skips frontmatter, containers, lists, code, tables and headings.
function firstSentence(md) {
	const body = md.replace(/^---[\s\S]*?\n---\n/, '').replace(/```[\s\S]*?```/g, '').replace(/:::[\s\S]*?:::/g, '');
	for (const block of body.split(/\n\s*\n/)) {
		const t = block.trim();
		if (!t || /^(#|[-*|>]|\d+\.|<|!\[|:::)/.test(t)) continue;
		const plain = t.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ');
		const s = plain.match(/^.*?[.!?](?=\s|$)/)?.[0] ?? plain;
		return s.length > 160 ? s.slice(0, 157).replace(/\s+\S*$/, '') + '...' : s;
	}
	return null;
}

const title = (md, path) => md.match(/^title:\s*(.+)$/m)?.[1].replace(/\s*\|.*$/, '').trim() ?? md.match(/^# (.+)$/m)?.[1].trim() ?? path;

const pages = walk(join(docs, 'guide')).concat(walk(join(docs, 'api')), walk(join(docs, 'config')))
	.map((p) => ({path: relative(docs, p).replace(/\\/g, '/'), md: readFileSync(p, 'utf8')}))
	.filter((p) => !/^guide\/cli-generated/.test(p.path))
	.sort((a, b) => a.path.localeCompare(b.path));

function render(withNotes) {
	const lines = ['# Vitest', '', '> Vitest is a testing framework powered by Vite: Jest-compatible APIs, native ESM and TypeScript, and watch mode by default.', '', 'Base URL: https://vitest.dev/', ''];
	for (const [prefix, name, summary] of SECTIONS) {
		const mine = pages.filter((p) => p.path.startsWith(prefix + '/') && !p.taken);
		if (!mine.length) continue;
		lines.push(`## ${name}`, '', summary, '');
		for (const p of mine) {
			p.taken = true;
			const note = withNotes ? firstSentence(p.md) : null;
			lines.push(`- [${title(p.md, p.path)}](${p.path})${note ? `: ${note}` : ''}`);
		}
		lines.push('');
	}
	pages.forEach((p) => delete p.taken);
	return lines.join('\n');
}

writeFileSync(join(out, 'llms-bare.txt'), render(false));
writeFileSync(join(out, 'llms-described.txt'), render(true));
console.log(`${pages.length} pages`);
