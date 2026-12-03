// The eval suite, written before any model was run.
// Each case is one request plus one check. Every case runs `runs` times,
// and passes if at least `passRate` of those runs pass, because model output varies.

const parseJson = (text) => {
	try {
		return JSON.parse(text.trim().replace(/^```(json)?\s*|\s*```$/g, ''));
	} catch {
		return undefined;
	}
};

export const cases = [
	{
		id: 'json-extract',
		what: 'Returns valid JSON with the right fields from a sentence',
		messages: [{role: 'user', content: 'Extract the person as JSON with keys "name" and "email", nothing else: "Contact Ada Lovelace at ada@example.com about the engine."'}],
		check: (text) => {
			const j = parseJson(text);
			return j?.name === 'Ada Lovelace' && j?.email === 'ada@example.com';
		},
	},
	{
		id: 'one-word',
		what: 'Follows a strict output-length instruction',
		messages: [{role: 'user', content: 'What colour is a clear daytime sky? Answer with exactly one lowercase word and no punctuation.'}],
		check: (text) => text.trim() === 'blue',
	},
	{
		id: 'arithmetic',
		what: 'Gets a closed-form answer exactly right',
		messages: [{role: 'user', content: 'A crate holds 17 boxes and each box holds 23 pens. How many pens are in the crate? Reply with the number only.'}],
		check: (text) => text.trim().replace(/[.,\s]/g, '') === '391',
	},
	{
		id: 'classify',
		what: 'Picks one label from a fixed set',
		messages: [{role: 'user', content: 'Classify the sentiment of this review as positive, negative or neutral. Reply with the label only.\n\nReview: "The build kept failing and support never answered."'}],
		check: (text) => text.trim().toLowerCase().replace(/[^a-z]/g, '') === 'negative',
	},
	{
		id: 'length-stop',
		what: 'Reports finish_reason "length" when max_tokens cuts it off',
		messages: [{role: 'user', content: 'Count from 1 to 100, separated by commas.'}],
		params: {max_tokens: 8},
		check: (text, res) => res.choices?.[0]?.finish_reason === 'length',
	},
	{
		id: 'usage-fields',
		what: 'Returns token usage the way OpenAI-style clients expect',
		messages: [{role: 'user', content: 'Say hello.'}],
		check: (text, res) => Number.isInteger(res.usage?.prompt_tokens) && Number.isInteger(res.usage?.completion_tokens),
	},
	{
		id: 'deterministic',
		what: 'Same request at temperature 0 and a fixed seed gives the same text twice',
		messages: [{role: 'user', content: 'Write one sentence about rivers.'}],
		params: {temperature: 0, seed: 42},
		repeatSame: true,
		check: () => true,
	},
	// Round 2: added after round 1, because Qwen passed every case above. A suite that a model aces tells you little.
	{
		id: 'multi-step',
		what: 'Two-step arithmetic with a unit price',
		messages: [{role: 'user', content: 'Pens cost $2 for a pack of 3. How many dollars do 27 pens cost? Reply with the number only.'}],
		check: (text) => text.trim().replace(/[$.,\s]/g, '') === '18',
	},
	{
		id: 'json-strict',
		what: 'Exact JSON shape: only the asked-for keys, a list of three strings',
		messages: [{role: 'user', content: 'Return JSON only, with exactly one key "colors" whose value is a list of the three primary colours of light in lowercase.'}],
		check: (text) => {
			const j = parseJson(text);
			return Boolean(j) && Object.keys(j).join() === 'colors' && Array.isArray(j.colors) && [...j.colors].sort().join() === 'blue,green,red';
		},
	},
	{
		id: 'day-math',
		what: 'Simple calendar reasoning, one-word answer',
		messages: [{role: 'user', content: 'If today is Monday, what day of the week is it 10 days from today? Answer with the day name only.'}],
		check: (text) => text.trim().toLowerCase().replace(/[^a-z]/g, '') === 'thursday',
	},
];

export const defaults = {runs: 5, passRate: 0.8, temperature: 0.7, max_tokens: 200};
