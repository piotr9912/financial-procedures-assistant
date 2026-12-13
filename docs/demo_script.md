# Recruiter demo: three minutes

1. Explain the fictional customer's need: traceable procedure evidence for settlement investigations.
2. Start `py -m assistant serve --demo`, open port 8001 and show six source documents.
3. Ask “What should I check when SSI instructions are missing?” Show exact excerpts, line ranges and content hashes. Explain BM25 is lexical, not vector search.
4. Ask a pizza question. Show the no-evidence response. Then ask for an exact Brazilian market cutoff: explain why a related passage saying cutoffs are not defined cannot supply a value.
5. Upload a small own Markdown training note and query it. Upload the same text again to demonstrate hash deduplication.
6. Download the evidence report. Show the local query trace schema and test suite.
7. Optional, only with a configured API account: select LLM draft, read the sharing consent and submit a synthetic question. Inspect source quotations and explain quote membership does not prove claim support.
8. State limitations and next discovery questions: document authority, access permissions, revision policy, held-out evaluation and model cost. Do not claim real client savings.

Practice explaining why an LLM is optional, how line provenance works, how unsupported citations are rejected and what remains unsafe in a production context.
