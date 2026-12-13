# Design decisions

| Choice | Reason | Tradeoff |
| --- | --- | --- |
| BM25 baseline | Explainable, deterministic, no API or embedding cost | Limited paraphrase/multilingual recall |
| Chunk by headings, paragraphs and at most 18 physical lines | Stable line-addressable evidence | No semantic chunking or overlap; long single lines remain long |
| SQLite document content + SHA-256 | Reproducible provenance and local persistence | No real document governance, identity or lifecycle management |
| Evidence mode separate from generated answer | Avoid presenting retrieval as understanding | User must read excerpts |
| Explicit optional cloud request | Make data transfer visible | API setup and billing required for generation |
| JSON Schema and application validation | Catch invalid IDs and invented quotations | Does not prove every generated assertion follows from evidence |
| Fixed provider endpoint and environment credentials | Avoid user-controlled request URLs and browser secrets | Provider-specific adapter |
| No agent tools | Keep scope to information retrieval | No automatic workflow changes or computer control |

## Security and privacy boundaries
Loopback server, POST Host/Origin checks, JSON-only writes, bounded request sizes, parameterized SQL, DOM textContent and no API key in responses. `store:false` is requested from OpenAI but provider retention depends on the applicable agreement. Question and result traces are plaintext in the local database.

Documents and questions are supplied as untrusted data after developer instructions. Source IDs and exact quotes are checked before accepting a generated result. These are partial defenses, not prompt-injection immunity. Quoting a genuine sentence alongside an unsupported interpretation remains possible. Human review and a future claim-level evaluation are necessary.

Before production: replace the HTTP stack, add SSO/RBAC and permission-aware retrieval, version/effective-date approval, trusted connectors, deletion and retention policies, managed secrets, observability, usage budgets, backups and load tests. Do not expose this built-in Python server on the internet.

## Evaluation interpretation
The fixture checks 16 known questions and was developed with the implementation. Passing it is a regression result, not a population accuracy estimate. The near-domain cutoff question deliberately retrieves a passage that says cutoffs are undefined: the system must not equate this with a known cutoff value. Default evidence mode sets answerable=null for matching evidence; only the optional generation step attempts answerability judgment, subject to model error.
