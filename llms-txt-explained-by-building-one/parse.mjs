// A parser and linter for llms.txt, following the v2.1 spec at https://llmstxt.org/ (modified 2026-11-28).
// parse(text, fetchedFrom) returns the structure plus a list of problems.

const LINK = /^[-*]\s+\[([^\]]+)\]\(([^)\s]+)\)(?:\s*:\s*(.*))?$/;

export function parse(text, fetchedFrom = 'https://example.com/llms.txt') {
	const problems = [];
	const lines = text.replace(/^﻿/, '').split(/\r?\n/);
	let i = 0;
	while (i < lines.length && lines[i].trim() === '') i++;

	const out = {title: null, summary: null, baseUrl: null, details: [], sections: []};
	if (!/^# /.test(lines[i] ?? '')) problems.push('error: the file must start with an H1 title');
	else out.title = lines[i++].slice(2).trim();

	// Top section: blockquote, optional Base URL line, then details (no H1/H2).
	for (; i < lines.length && !/^## /.test(lines[i]); i++) {
		const line = lines[i];
		if (/^# /.test(line)) problems.push(`error: line ${i + 1}: a second H1`);
		else if (line.startsWith('>') && out.summary === null && out.details.length === 0) out.summary = line.replace(/^>\s?/, '');
		else if (/^Base URL:\s*\S+$/.test(line)) out.baseUrl = line.replace(/^Base URL:\s*/, '').replace(/\/?$/, '/');
		else if (line.trim()) out.details.push(line);
	}
	if (out.summary === null) problems.push('warning: no blockquote summary after the title');

	// H2 sections: an optional summary paragraph, then a file list.
	let section = null;
	for (; i < lines.length; i++) {
		const line = lines[i];
		if (/^## /.test(line)) {
			section = {name: line.slice(3).trim(), summary: [], links: [], line: i + 1};
			out.sections.push(section);
		} else if (/^#{3,} /.test(line)) {
			problems.push(`warning: line ${i + 1}: heading "${line.trim()}" inside a section (v2.1 allows H3+ only in the top section)`);
		} else if (LINK.test(line.trim())) {
			const [, name, url, notes] = line.trim().match(LINK);
			section.links.push({name, url: new URL(url, out.baseUrl ?? fetchedFrom).href, notes: notes ?? null});
		} else if (/^\s*[-*]\s/.test(line)) {
			problems.push(`error: line ${i + 1}: list item is not a [name](url) link`);
		} else if (line.trim() && section.links.length === 0) {
			section.summary.push(line.trim());
		} else if (line.trim()) {
			problems.push(`warning: line ${i + 1}: text after a section's file list`);
		}
	}

	const links = out.sections.flatMap((s) => s.links);
	out.stats = {sections: out.sections.length, links: links.length, withNotes: links.filter((l) => l.notes).length};
	return {...out, problems};
}
