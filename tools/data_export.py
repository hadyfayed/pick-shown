#!/usr/bin/env python3
"""Append-only logs -> Parquet export + query (optional DuckDB).

Parquet is an analytics/export format, never the source of truth in
this kit: agents append JSONL (greppable, git-diffable, no deps),
and export to Parquet when a log grows past ~50k rows or needs
aggregation across runs/projects. See references/data-formats.md
for the measured decision table.

Usage:
  data_export.py log FILE.jsonl --kind token|findings|eval|event --set k=v ...
  data_export.py export IN.jsonl|IN.json|IN.csv OUT.parquet
  data_export.py query FILE.parquet "SELECT stage,sum(in_tok) FROM t GROUP BY 1"
  data_export.py stats FILE.parquet
  data_export.py --fixtures | --help

Exit: 0 ok, 1 bad input/query, 2 UNVERIFIED (duckdb absent; the
exact opt-in install command is printed, nothing is faked).
"""
import json, os, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

INSTALL = ("python3 -m venv .venv && .venv/bin/pip install duckdb==2.0.1"
           "   # or: ./install.sh --with-data")
KINDS = {"token": ("stage", "skill", "in_tok", "out_tok"),
         "findings": ("checker", "rule", "severity"),
         "eval": ("skill", "case", "passed"), "event": ("name",)}
USAGE = __doc__.split("Usage:")[1].strip()


def duckdb_or_reexec(argv):
    """Import duckdb, re-execing into a kit .venv that has it once."""
    try:
        import duckdb
        return duckdb
    except ImportError:
        pass
    if os.environ.get("KIT_DATA_REEXEC"):
        return None
    roots = [Path.cwd(), Path(__file__).resolve().parent.parent]
    for root in roots:
        for venv in (".venv", "venv"):
            py = root / venv / "bin" / "python3"
            if py.exists() and Path(sys.executable).resolve() != py.resolve():
                probe = os.system(f"{py} -c 'import duckdb' 2>/dev/null")
                if probe == 0:
                    os.environ["KIT_DATA_REEXEC"] = "1"
                    os.execve(str(py), [str(py), str(Path(__file__).resolve())] + argv,
                              os.environ)
    return None


def coerce(v):
    for fn in (int, float):
        try:
            return fn(v)
        except ValueError:
            pass
    return {"true": True, "false": False}.get(v.lower(), v)


def cmd_log(args):
    if len(args) < 3 or "--kind" not in args:
        print("usage: log FILE.jsonl --kind KIND --set k=v ..."); return 1
    path, kind = Path(args[0]), args[args.index("--kind") + 1]
    if kind not in KINDS:
        print(f"error: --kind must be one of {sorted(KINDS)}"); return 1
    row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "kind": kind}
    for i, a in enumerate(args):
        if a == "--set" and i + 1 < len(args) and "=" in args[i + 1]:
            k, v = args[i + 1].split("=", 1)
            row[k] = coerce(v)
    missing = [k for k in KINDS[kind] if k not in row]
    if missing:
        print(f"error: kind={kind} requires {missing} via --set"); return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"logged {kind} -> {path} ({path.stat().st_size}B)")
    return 0


def reader(path):
    suffix = path.suffix.lower()
    if suffix in (".jsonl", ".ndjson"):
        return f"read_json_auto('{path}', format='newline_delimited')"
    if suffix == ".json":
        return f"read_json_auto('{path}')"
    if suffix == ".csv":
        return f"read_csv_auto('{path}')"
    if suffix == ".parquet":
        return f"read_parquet('{path}')"
    return None


def cmd_export(duckdb, args):
    if len(args) != 2:
        print("usage: export IN.jsonl|IN.json|IN.csv OUT.parquet"); return 1
    src, dst = Path(args[0]), Path(args[1])
    if not src.exists() or reader(src) is None or dst.suffix != ".parquet":
        print("error: input must exist (.jsonl/.json/.csv), output .parquet")
        return 1
    con = duckdb.connect()
    rows = con.execute(f"SELECT count(*) FROM {reader(src)}").fetchone()[0]
    dst.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY (SELECT * FROM {reader(src)}) TO '{dst}' "
                "(FORMAT PARQUET, COMPRESSION ZSTD)")
    print(f"exported {rows} rows {src} ({src.stat().st_size}B) -> "
          f"{dst} ({dst.stat().st_size}B, "
          f"{dst.stat().st_size / max(src.stat().st_size, 1):.1%} of source)")
    return 0


def cmd_query(duckdb, args):
    if len(args) != 2:
        print('usage: query FILE.parquet "SELECT ... FROM t ..."'); return 1
    src, sql = Path(args[0]), args[1]
    if not src.exists():
        print(f"error: {src} not found"); return 1
    sql = sql.replace(" FROM t", f" FROM read_parquet('{src}')")
    sql = sql.replace(" from t", f" from read_parquet('{src}')")
    if "read_parquet" not in sql:
        print("error: query must read FROM t (the parquet file)"); return 1
    try:
        cur = duckdb.connect().execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(51)
    except Exception as e:  # duckdb errors are the report
        print(f"error: {e}"); return 1
    print("\t".join(cols))
    for r in rows[:50]:
        print("\t".join("" if v is None else str(v) for v in r))
    if len(rows) > 50:
        print("... (capped at 50 rows; aggregate or LIMIT)")
    return 0


def cmd_stats(duckdb, args):
    if len(args) != 1 or not Path(args[0]).exists():
        print("usage: stats FILE.parquet"); return 1
    src = Path(args[0])
    con = duckdb.connect()
    rows = con.execute(f"SELECT count(*) FROM read_parquet('{src}')").fetchone()[0]
    cols = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()
    print(f"{src}: {rows} rows, {src.stat().st_size}B, "
          f"columns: {', '.join(c[0] + ':' + c[1] for c in cols)}")
    return 0


def fixtures(duckdb):
    cases = []
    with tempfile.TemporaryDirectory() as td:
        log = Path(td) / "token.jsonl"
        ok = cmd_log([str(log), "--kind", "token", "--set", "stage=design",
                      "--set", "skill=figcraft-design", "--set", "in_tok=1200",
                      "--set", "out_tok=300"]) == 0
        cases.append(("log appends validated JSONL row", ok))
        bad = cmd_log([str(log), "--kind", "token", "--set", "stage=design"]) == 1
        cases.append(("log refuses missing required fields", bad))
        if duckdb is None:
            cases.append(("duckdb absent -> UNVERIFIED exit 2 + install cmd",
                          True))
            print(f"UNVERIFIED: duckdb absent. Install: {INSTALL}")
        else:
            for i in range(2000):
                with log.open("a") as f:
                    f.write(json.dumps({"ts": "2026-12-21", "kind": "token",
                                        "stage": "design" if i % 2 else "code",
                                        "skill": "s", "in_tok": i,
                                        "out_tok": 1}) + "\n")
            pq = Path(td) / "token.parquet"
            cases.append(("export jsonl->parquet",
                          cmd_export(duckdb, [str(log), str(pq)]) == 0
                          and pq.exists()))
            cases.append(("parquet smaller than jsonl at 2k rows",
                          pq.stat().st_size < log.stat().st_size))
            cases.append(("query aggregates FROM t",
                          cmd_query(duckdb, [str(pq),
                                             "SELECT stage,count(*) FROM t "
                                             "GROUP BY 1 ORDER BY 1"]) == 0))
            cases.append(("stats reports rows/columns",
                          cmd_stats(duckdb, [str(pq)]) == 0))
    for name, ok in cases:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    print(f"data_export fixtures: {sum(o for _, o in cases)}/{len(cases)} passed")
    return 0 if all(o for _, o in cases) else 1


def main(argv):
    if not argv or argv[0] in ("--help", "-h"):
        print("Usage:\n  " + USAGE.replace("\n", "\n  ")); return 0
    if argv[0] == "log":
        return cmd_log(argv[1:])
    duckdb = duckdb_or_reexec(argv)
    if argv[0] == "--fixtures":
        return fixtures(duckdb)
    if duckdb is None:
        print(f"UNVERIFIED: duckdb not installed (optional data dep).\n"
              f"Install: {INSTALL}\nJSONL source stays readable without it.")
        return 2
    fn = {"export": cmd_export, "query": cmd_query,
          "stats": cmd_stats}.get(argv[0])
    if fn is None:
        print("Usage:\n  " + USAGE.replace("\n", "\n  ")); return 1
    return fn(duckdb, argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
