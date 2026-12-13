// Routing eval: give a model only an llms.txt and a question; ask which page it would fetch first.
// Usage: BASE_URL=http://127.0.0.1:8080 [TEMP=0] [SEED=42] node route.mjs <llms.txt> <label> > results.json
import {readFileSync} from 'node:fs';
import {questions} from './questions.mjs';

const [file, label] = process.argv.slice(2);
const llms = readFileSync(file, 'utf8');
const base = process.env.BASE_URL ?? 'http://127.0.0.1:8080';
// The llms.txt goes in the system message so every question shares the same cached prefix.
const system = `You are a coding agent. This is the llms.txt file for the Vitest documentation site, https://vitest.dev/:\n\n${llms}\n\nWhen the user asks a question, reply with only the URL of the one page you would fetch first to answer it. No other text.`;
const norm = (u) => { try { return new URL(u.trim(), 'https://vitest.dev/').pathname.replace(/^\//, '').replace(/\.md$/, '').toLowerCase(); } catch { return null; } };

const results = [];
for (const q of questions) {
	const res = await fetch(`${base}/v1/chat/completions`, {method: 'POST', headers: {'content-type': 'application/json'},
		body: JSON.stringify({messages: [{role: 'system', content: system}, {role: 'user', content: q.q}], temperature: Number(process.env.TEMP ?? 0), seed: Number(process.env.SEED ?? 42), max_tokens: 60})}).then((r) => r.json());
	const text = res.choices[0].message.content;
	const url = text.match(/\S*\.md\b|https?:\/\/\S+|[\w/-]+/)?.[0] ?? '';
	const picked = norm(url);
	results.push({id: q.id, picked, pass: q.targets.includes(picked), text, prompt_tokens: res.usage.prompt_tokens});
	console.error(`${label} ${q.id}: ${picked} ${q.targets.includes(picked) ? 'PASS' : 'FAIL'}`);
}
console.log(JSON.stringify({label, file, passed: results.filter((r) => r.pass).length, of: results.length, results}, null, 1));
