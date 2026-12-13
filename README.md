# Financial Procedures Assistant

A retrieval-first knowledge workbench for financial operations procedures. Find source passages with exact line ranges and hashes, inspect citations, and optionally generate a draft through an explicitly enabled OpenAI API integration.

**Python 3.11+ · SQLite · BM25 · Optional Responses API · 26 tests · No dependencies for local mode**

## Customer problem
A fictional operations team spends time searching separate documents for SSI checks, funding escalation, reconciliation and shift handover requirements. The team needs traceable evidence and a clear indication when the available documents are insufficient.

This portfolio demo supports a discovery-to-delivery story: define the document boundary, implement an explainable retrieval baseline, expose evidence, evaluate regressions and document what must change before a real client deployment.

## Two explicitly different modes

| Mode | Behavior | External calls |
| --- | --- | --- |
| Evidence only (default) | Retrieves exact excerpts with source IDs, headings, line ranges and SHA-256 hashes. Does **not** synthesize an answer or certify answerability. | None |
| LLM draft (optional) | Retrieves evidence, sends only the question and selected excerpts, requests a structured answer, validates cited IDs and verbatim quotations. | OpenAI Responses API, separately billed |

Evidence mode is a retrieval baseline, **not an offline language model**. The optional LLM pipeline is retrieval-augmented generation (RAG). This project uses lexical BM25, not embedding vectors. Do not describe the default mode as a semantic vector search system.

## Run on Windows
Extract the project, open the folder containing this README in VS Code, and select Terminal → New Terminal:

```powershell
py -m assistant serve --demo
```

Open **http://127.0.0.1:8001**. The second project uses port 8001 so it can run alongside Settlement Exception Tracker on port 8000. If `py` is unavailable, use `python`. Alternatively double-click `start_windows.bat`, which enters the correct directory automatically.

Stop with Ctrl+C. Documents and query traces persist in `procedures.db`. Demo loading is content-idempotent: restarting does not duplicate identical documents.

## Try these questions
- What should I check when SSI instructions are missing?
- What fields belong in a shift handover?
- How do I investigate a cash reconciliation break?
- What is the best pizza recipe? (no evidence expected)
- What is the exact market cutoff for Brazilian bonds? (related source explicitly omits market-specific cutoffs; retrieval is not an answer)

The six included procedures are **fictional training documents**, not real bank policies. A small, explicit Polish keyword map supports a few sample queries; it is not general multilingual semantic retrieval.

## Upload documents and inspect provenance
Upload UTF-8 `.md` or `.txt` files through the sidebar. PDFs are intentionally outside this version's scope: extract text first. The server validates plain-text size and title. Equal content hashes are deduplicated regardless of title. A changed document creates a new immutable record; the app does not decide which revision is authoritative. Both remain searchable.

Every source ID identifies a document hash and starting line. The UI shows the exact passage, source title, heading, line range and full content hash. Local query traces store the question, selected mode and returned result. Download a Markdown evidence report for review.

## Optional OpenAI generation
**Do not paste API keys into the chat, source code, browser form or GitHub.** In the same PowerShell terminal that starts the server, set session environment variables:

```powershell
$env:OPENAI_API_KEY = "YOUR_API_KEY"
$env:OPENAI_MODEL = "YOUR_MODEL_ID"
py -m assistant serve --demo
```

Choose a model available to your API account that supports Responses API structured outputs (`text.format` JSON Schema). The project does not assume a particular model or price. Select LLM draft in the UI and explicitly approve cloud sharing before submitting each question. API usage is billed separately from ChatGPT.

The integration uses `https://api.openai.com/v1/responses`, a timeout, bounded outputs and `store: false`. This flag is not a blanket promise about provider retention; confirm your provider agreement before using anything beyond synthetic data. Missing configuration, API errors, incomplete output and invalid citations produce no accepted generated answer. Retrieved evidence remains available.

No live paid API call was made during project preparation. The provider contract and error paths are tested with mocks; actual model access, model-specific behavior, costs and answer quality remain to be verified with your chosen model.

Official references: [API quickstart](https://developers.openai.com/api/docs/quickstart), [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).

## Evaluation and tests

```powershell
py -m unittest discover -s tests -v
py -m assistant evaluate
```

The 26 tests cover source line provenance, document validation, deduplication, SQL persistence, lexical retrieval, invalid citations, provider errors, consent and real local HTTP calls.

`data/evaluation.json` contains **16 hand-authored retrieval regression cases**. The evaluation checks expected document presence in the top four passages, or no retrieval for unrelated questions. It is not a blind benchmark, not evidence of 100% answer accuracy and not a test of live model faithfulness. The implementation and fixtures were developed together. A useful next step is a separately authored holdout set and human review of generated claims.

## Architecture

```mermaid
flowchart TD
  A[Markdown or TXT] --> B[SQLite document registry]
  B --> C[Line-addressable chunks]
  Q[Question] --> D[BM25 retrieval]
  C --> D
  D --> E[Evidence excerpts]
  D --> F[Optional LLM draft]
  F --> G[Quote and source checks]
  E --> H[UI and local trace]
  G --> H
```

| File | Purpose |
| --- | --- |
| `assistant/retrieval.py` | Tokenization, bounded chunks and BM25 scoring |
| `assistant/store.py` | Immutable document records and local query trace |
| `assistant/engine.py` | Evidence mode, optional generation and citation validation |
| `assistant/__main__.py` | CLI, demo loader and loopback HTTP server |
| `assistant/dashboard.html` | Document upload, questions, sources and report download |
| `assistant/evaluate.py` | Reproducible retrieval regression evaluation |

## Important engineering limits
- Lexical matching can miss paraphrases or retrieve a related passage that does not answer the question. Scores are not probabilities.
- Quote checks establish source membership, **not entailment**: a real quote can accompany an unsupported generated claim. Human review is required.
- Retrieved documents are untrusted input. Instruction separation and output validation reduce some risks but do not solve prompt injection. The model has no computer-control or payment tools.
- There is no SSO, per-document authorization, revision approval, deletion UI, regulatory retention policy or production web server. The app binds to 127.0.0.1 for a local single-user demo.
- Questions and results are stored locally in plaintext; use only data you may store and share. An operator with database access can alter the trace.
- No production deployment, real customer engagement or measured productivity savings are claimed.

See [customer brief](docs/customer_brief.md), [engineering decisions](docs/decisions.md), [demo script](docs/demo_script.md), [verification](docs/VERIFICATION.md) and [Polish instructions](docs/START_PL.md).

Prepared for Piotr Kapelusiak with AI assistance. Study and extend the implementation before presenting it; describe your contribution and assistance honestly.
