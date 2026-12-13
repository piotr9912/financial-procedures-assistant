# Fictional customer brief

## User and workflow
A settlement operations analyst needs to locate the relevant approved procedure, inspect the source and attach evidence to an investigation. A team lead needs to understand when the corpus has gaps and why the system returned a passage.

## Discovery questions
- Which document repository and owner define the authoritative procedure?
- What are the effective dates, supersession rules and review periods?
- Who may read which procedures, and how should permission filters affect retrieval?
- What content may leave the client network? Which provider agreement applies?
- Which languages, abbreviations, source formats and OCR quality must be supported?
- How will investigators confirm evidence, and which actions must remain manual?
- What retention and deletion policy applies to query traces?

## Acceptance criteria
- Local evidence mode works without a key or network provider.
- Every returned passage can be reconstructed from document lines and its hash.
- Identical content uploads do not create duplicate records.
- An unrelated query produces an explicit no-evidence message.
- Model output with invented source IDs or fabricated quotes is rejected.
- Cloud mode requires explicit sharing consent and does not expose API keys in the UI.
- A reproducible test and retrieval evaluation command is included.

## Pilot measurement plan
Establish baseline time to find the correct approved procedure. Measure retrieval recall on a held-out question set, source correctness, supported-claim rate, abstention precision, p50/p95 latency, cost per generated answer and user corrections. Compare equivalent workloads and report sample size. No pilot measurements have been collected for this demo.

## Scope
Synthetic Markdown/TXT only, local single-user use. No automatic financial actions, regulatory interpretation, PDF OCR, access-controlled enterprise repository or authentication in this MVP.
