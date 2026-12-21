# Data formats — Parquet verdict (measured 2026-12-21)

Parquet is an **analytics/export format, never the source of truth**
in this kit. Agents append JSONL (greppable, git-diffable, zero
deps, LLM-readable); Parquet is where a log goes when it outgrows
reading and starts needing aggregation across runs/projects.

## Measured (synthetic, seed-fixed, this VM)

| dataset | JSONL | JSONL.gz | CSV.gz | Parquet zstd | SQLite |
|---|---|---|---|---|---|
| token log 100k rows | 17,551 KB | 2,132 KB | 1,818 KB | **1,188 KB** | 7,420 KB |
| findings history 50k | 7,062 KB | 614 KB | 441 KB | **39 KB** | 3,288 KB |
| commerce catalog 50k | 8,921 KB | 915 KB | 707 KB | **463 KB** | 3,352 KB |

Group-by query: JSONL+Python 97–255 ms · JSONL+DuckDB 69–108 ms ·
Parquet+DuckDB 16–18 ms · SQLite 3–12 ms (fastest local, but a
mutable DB file, not an interchange format). Dependency cost:
pyarrow ~169 MB installed, duckdb ~69 MB — vs the whole kit zip
at ~2.5 MB. That is why the dep is opt-in, never default.

## Decision per use case

| Use case | Verdict |
|---|---|
| Token/cost logs | **Adopt export.** Best fit: append-only numeric time series, aggregate by stage/skill/model/project. `data_export.py log --kind token`, export past ~50k rows. |
| Detector findings history | **Adopt export.** Per-run JSON stays; history JSONL (`--kind findings`) exports for trend queries (which rule fires most, per project). FINDINGS.md register stays human markdown. |
| Eval results history | **Adopt export.** Cases stay authored JSONL; results across runs (`--kind eval`) export for pass-rate-by-skill over time. |
| Analytics events (product) | **Adopt.** Parquet is the standard warehouse interchange; export, don't invent a format. |
| Commerce catalog at scale | **Adopt for interchange/analytics** (50k+ SKUs, search-index builds, price/stock snapshots). Scaffold JSON stays for small catalogs; storefront runtime is a DB/search engine, never a Parquet file. |
| Skill catalog / registry | **Reject.** 37 rows, human+agent read, git-reviewed. JSON/YAML. |
| Design tokens | **Reject.** Tiny nested DTCG JSON; Parquet flattens what must stay nested. |
| Eval cases, copy, findings register, config | **Reject.** Human-edited, diff-reviewed, LLM-read. Markdown/JSONL. |
| Runtime app data (auth, orders, cart) | **Reject — SQLite/Postgres.** Transactions and point lookups; Parquet is append/scan only. |

## Rules

- Threshold: <10k rows or human-edited → JSONL/Markdown. >50k
  append-only rows or cross-project aggregation → Parquet export,
  JSONL source retained (export is derived, regenerable).
- Tool: `tools/data_export.py log|export|query|stats` — optional
  DuckDB (`./install.sh --with-data` or pip into `.venv`), absent =
  UNVERIFIED exit 2 with the install command, never faked. DuckDB
  alone covers read/write/query; pyarrow rejected on footprint.
- Query output is capped TSV (50 rows) — aggregate in SQL, never
  dump rows into agent context. That is the token-economy point:
  one `GROUP BY` answer instead of reading a 17 MB log.
- CSV only for spreadsheet handoff; it loses types and Arabic
  text invites encoding bugs. JSONL.gz is the no-dep archive.
