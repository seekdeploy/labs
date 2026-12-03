// Runs evals.mjs against any OpenAI-compatible chat completions endpoint.
// Usage: BASE_URL=http://localhost:8080/v1 MODEL=name node run-evals.mjs [out.json]
// Optional: API_KEY for hosted providers. Exits 1 if any case is below its pass rate, like a test suite.
import fs from 'node:fs';
import {cases, defaults} from './evals.mjs';

const {BASE_URL = 'http://localhost:8080/v1', MODEL = 'local', API_KEY} = process.env;

const call = async (messages, params = {}) => {
	const started = performance.now();
	const response = await fetch(`${BASE_URL}/chat/completions`, {
		method: 'POST',
		headers: {'content-type': 'application/json', ...(API_KEY ? {authorization: `Bearer ${API_KEY}`} : {})},
		body: JSON.stringify({model: MODEL, temperature: defaults.temperature, max_tokens: defaults.max_tokens, ...params, messages}),
	});
	const res = await response.json();
	return {res, text: res.choices?.[0]?.message?.content ?? '', ms: performance.now() - started};
};

const report = [];
let failed = 0;
for (const c of cases) {
	const runs = c.runs ?? defaults.runs;
	const outcomes = [];
	for (let i = 0; i < runs; i++) {
		const first = await call(c.messages, c.params);
		let pass = c.check(first.text, first.res);
		if (c.repeatSame) pass = first.text === (await call(c.messages, c.params)).text;
		outcomes.push({pass, text: first.text, ms: Math.round(first.ms)});
	}
	const rate = outcomes.filter((o) => o.pass).length / runs;
	const ok = rate >= (c.passRate ?? defaults.passRate);
	if (!ok) failed++;
	console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.id.padEnd(14)} ${outcomes.filter((o) => o.pass).length}/${runs}  median ${outcomes.map((o) => o.ms).sort((a, b) => a - b)[Math.floor(runs / 2)]} ms`);
	report.push({id: c.id, what: c.what, rate, ok, outcomes});
}

if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify({model: MODEL, baseUrl: BASE_URL, date: new Date().toISOString(), report}, null, '\t'));
console.log(`\n${cases.length - failed}/${cases.length} cases passed`);
process.exitCode = failed ? 1 : 0;
