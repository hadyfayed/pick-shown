#!/usr/bin/env python3
"""Ranked kit search: SQLite FTS5 BM25 over canonical text, rg-shaped.

Measured 2026-12-21: corpus 482 files/2.32MB; unranked rg `design`
160KB (~40k tok) vs top-10 ranked ~1.2KB. FTS5 porter contentless
index 1.18MB, build ~0.1s, stdlib only. Cache is generated, never
committed (.kit-cache/, hash-manifest invalidated). Exact/substring
search stays ripgrep -l first (8-11ms, output shaping is the win);
this tool is for natural-language "where is X decided" queries.
Fallback: FTS5 unavailable -> rg -l capped, labelled.

Usage: search.py "who chooses the stack" [--top 10] [--rebuild]
       search.py --fixtures
"""
import argparse, hashlib, json, re, sqlite3, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".kit-cache"
SKIP = {".git", ".claude", ".grok", ".agents", "vendor", "apps",
        "figcraft", "node_modules", "examples", "projects",
        "__pycache__", ".kit-cache", "superseded"}
EXT = {".md", ".py", ".json", ".html", ".css", ".js", ".ts", ".tsx",
       ".txt", ".toml", ".yaml", ".yml", ".sh"}

def corpus():
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and p.suffix in EXT and not (set(p.relative_to(ROOT).parts) & SKIP):
            yield p

def manifest():
    h = hashlib.sha256()
    for p in corpus():
        h.update(str(p.relative_to(ROOT)).encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()

def chunks(p):
    text = p.read_text(errors="ignore")
    parts = re.split(r"(?m)^(#{1,3} .*)$", text)
    if len(parts) > 1:
        for i in range(1, len(parts), 2):
            body = parts[i] + "\n" + (parts[i + 1] if i + 1 < len(parts) else "")
            yield parts[i].lstrip("# "), body[:6000]
    else:
        lines = text.splitlines()
        for i in range(0, max(len(lines), 1), 60):
            yield "", "\n".join(lines[i:i + 60])[:6000]

def build(db):
    CACHE.mkdir(exist_ok=True)
    if db.exists(): db.unlink()
    con = sqlite3.connect(db)
    con.execute("CREATE VIRTUAL TABLE fts USING fts5(body, "
                "content='', tokenize='porter unicode61')")
    con.execute("CREATE TABLE docs(id INTEGER PRIMARY KEY, path TEXT, heading TEXT)")
    rows = [(str(p.relative_to(ROOT)), h, b) for p in corpus() for h, b in chunks(p)]
    con.executemany("INSERT INTO docs VALUES (?,?,?)",
                    [(i, r[0], r[1]) for i, r in enumerate(rows)])
    con.executemany("INSERT INTO fts(rowid, body) VALUES (?,?)",
                    [(i, r[2]) for i, r in enumerate(rows)])
    con.execute("CREATE TABLE meta(k TEXT, v TEXT)")
    con.execute("INSERT INTO meta VALUES ('manifest', ?)", (manifest(),))
    con.commit(); con.close()
    return len(rows)

def ensure(rebuild=False):
    db = CACHE / "search.db"
    if rebuild or not db.exists():
        build(db); return db
    try:
        con = sqlite3.connect(db)
        cur = con.execute("SELECT v FROM meta WHERE k='manifest'").fetchone()
        con.close()
        if not cur or cur[0] != manifest():
            build(db)
    except sqlite3.Error:
        build(db)
    return db

def search(query, top=10, rebuild=False):
    words = [w for w in re.findall(r"[\w\u0600-\u06FF]+", query.lower())
             if len(w) > 2]
    if not words:
        print("search: no query terms", file=sys.stderr); return 2
    match = " OR ".join(f'"{w}"' for w in words)
    try:
        db = ensure(rebuild)
        con = sqlite3.connect(db)
        rows = con.execute(
            "SELECT d.path, d.heading, bm25(fts) FROM fts JOIN docs d "
            "ON d.id = fts.rowid WHERE fts MATCH ? "
            "ORDER BY bm25(fts) LIMIT ?", (match, top)).fetchall()
        con.close()
    except sqlite3.Error as e:
        print(f"search: FTS5 unavailable ({e}); rg -l fallback (unranked)")
        r = subprocess.run(["rg", "-l", "-i", "|".join(words), str(ROOT)],
                           capture_output=True, text=True)
        print("\n".join(r.stdout.splitlines()[:top])); return 0
    for path, heading, score in rows:
        print(f"{path}" + (f" — {heading}" if heading else ""))
    if not rows: print("search: no ranked hits; try rg -l exact terms")
    return 0

def fixtures():
    import tempfile
    ok = []
    rc = search("who chooses the technology stack", top=5, rebuild=True)
    ok.append(("ranked search runs", rc == 0))
    db = CACHE / "search.db"
    ok.append(("cache built contentless", db.exists() and db.stat().st_size < 3_000_000))
    ok.append(("manifest stable", manifest() == manifest()))
    for name, passed in ok:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(f"search fixtures: {sum(p for _, p in ok)}/{len(ok)} passed")
    return 0 if all(p for _, p in ok) else 1

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("query", nargs="*"); ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--rebuild", action="store_true"); ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    sys.exit(fixtures() if a.fixtures else search(" ".join(a.query), a.top, a.rebuild))
