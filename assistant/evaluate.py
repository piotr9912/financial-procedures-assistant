"""Small hand-authored retrieval regression set, not a general quality benchmark."""
import json
from pathlib import Path
from assistant.retrieval import retrieve
from assistant.store import add_document,connect,documents


def evaluate():
    root=Path(__file__).resolve().parent.parent
    db=connect(":memory:")
    for path in sorted((root/"data/procedures").glob("*.md")):
        add_document(db,path.stem,path.read_text(encoding="utf-8"))
    docs=documents(db)
    results=[]
    for case in json.loads((root/"data/evaluation.json").read_text(encoding="utf-8")):
        hits=retrieve(docs,case["question"])
        expected=case["expected_document"]
        titles=[s["title"] for s in hits]
        passed=expected in titles if expected else not hits
        results.append({**case,"retrieved_documents":titles,"passed":passed})
    db.close()
    return {"suite":"Hand-authored retrieval regression (Recall@4 / no-evidence cases)","total":len(results),"passed":sum(c["passed"] for c in results),"cases":results}
