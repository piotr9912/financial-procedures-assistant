"""Local BM25 retrieval with bounded, line-addressable Markdown chunks."""
import math
import re
from collections import Counter

STOP = set("the a an and or to of in on for is are do does i we you it be with how what when who should can must by this that as from please".split())
ALIASES = {
    "ssi": ["standing", "settlement", "instructions"],
    "instrukcje": ["instructions"], "brakuje": ["missing"], "brak": ["missing"],
    "nierozliczone": ["unsettled"], "transakcje": ["trades"], "uzgodnienie": ["reconciliation"],
    "eskalacja": ["escalation"], "eskalować": ["escalate"], "przekazanie": ["handover"],
    "zmiany": ["shift"], "gotówka": ["cash"], "gotówki": ["cash"],
    "kontakt": ["contact"], "kontrahent": ["counterparty"], "rozbieżność": ["break"],
}


def tokens(text):
    words = re.findall(r"[^\W_]+", text.lower(), re.UNICODE)
    result = []
    for word in words:
        if word not in STOP and len(word) > 1:
            result.append(word)
            result.extend(ALIASES.get(word, []))
    return result


def chunks(document):
    """Split at headings/blank lines; at most 18 physical lines per chunk."""
    lines = document["content"].splitlines()
    result, start, buffer, heading = [], None, [], document["title"]
    def flush():
        nonlocal start, buffer
        if buffer and any(not line.startswith("#") for line in buffer):
            result.append({"source_id": document["id"] + ":L" + str(start),
                           "document_id": document["id"], "title": document["title"],
                           "heading": heading, "sha256": document["sha256"],
                           "start_line": start, "end_line": start+len(buffer)-1,
                           "text": "\n".join(buffer)})
        start, buffer = None, []
    for number, line in enumerate(lines, 1):
        if line.startswith("#"):
            flush()
            heading = line.lstrip("# ").strip() or document["title"]
        if not line.strip():
            flush()
            continue
        if start is None:
            start = number
        buffer.append(line)
        if len(buffer) == 18:
            flush()
    flush()
    return result


def retrieve(documents, question, top_k=4):
    query = set(tokens(question))
    if not query:
        return []
    passages = [chunk for doc in documents for chunk in chunks(doc)]
    vectors = [Counter(tokens(c["title"] + " " + c["heading"] + " " + c["text"])) for c in passages]
    if not vectors:
        return []
    average = sum(sum(v.values()) for v in vectors)/len(vectors)
    frequency = Counter(term for v in vectors for term in v)
    ranked = []
    for chunk, vector in zip(passages, vectors):
        overlap = query & vector.keys()
        # One shared generic word is too weak to produce an answer.
        if len(overlap) < min(2, len(query)):
            continue
        score = 0
        for term in overlap:
            idf = math.log(1 + (len(vectors)-frequency[term]+.5)/(frequency[term]+.5))
            tf = vector[term]
            score += idf*tf*2.2/(tf+1.2*(.25+.75*sum(vector.values())/average))
        if score >= 1.0:
            ranked.append({**chunk, "score": round(score, 4)})
    return sorted(ranked, key=lambda x: (-x["score"], x["source_id"]))[:top_k]
