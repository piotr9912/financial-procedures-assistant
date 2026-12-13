"""Document registry, immutable source hashes and local query trace."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS queries(id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, question TEXT NOT NULL, mode TEXT NOT NULL, result_json TEXT NOT NULL);
    """)
    return db


def add_document(db, title, content):
    if not isinstance(title, str) or not title.strip() or len(title)>120:
        raise ValueError("Title must contain 1–120 characters")
    if not isinstance(content, str) or not content.strip() or len(content)>150000 or "\x00" in content:
        raise ValueError("Provide 1–150,000 characters of plain text without null bytes")
    sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
    existing = db.execute("SELECT id FROM documents WHERE sha256=?", (sha,)).fetchone()
    if existing:
        return {"id": existing[0], "added": False}
    if db.execute("SELECT COUNT(*) FROM documents").fetchone()[0] >= 100:
        raise ValueError("Demo limit: 100 documents")
    doc_id = "DOC-"+sha[:16]
    with db:
        db.execute("INSERT INTO documents VALUES (?,?,?,?,?)", (doc_id,title.strip(),content,sha,datetime.now(timezone.utc).isoformat()))
    return {"id": doc_id,"added": True}


def documents(db):
    return [dict(row) for row in db.execute("SELECT * FROM documents ORDER BY title,id")]


def log_query(db, question, mode, result):
    with db:
        cursor = db.execute("INSERT INTO queries(created_at,question,mode,result_json) VALUES (?,?,?,?)", (datetime.now(timezone.utc).isoformat(),question,mode,json.dumps(result)))
    return cursor.lastrowid
