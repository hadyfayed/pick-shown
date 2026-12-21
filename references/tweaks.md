# Tweaks beyond Parquet — measured verdicts (2026-12-21)

Corpus: 482 canonical files, 2.32MB. At this scale output bytes
(tokens) and ranking cost more than scan latency.

| Tweak | Verdict | Measured |
|---|---|---|
| ripgrep + .ignore, output shaping (-l first, scope, --max-count; never -C/--json default) | **Adopt** | `design` 160KB→6.1KB with -l (26×); rg 8-11ms |
| SQLite FTS5 porter contentless ranked search | **Adopt** `tools/search.py`, generated .kit-cache, hash-invalidated | index 0.7-1.2MB, build ~0.1s, top-10 ~1.2KB; BM25 top-3 12-13/14 labelled queries vs rg-AND 0 files 3/14 |
| FTS5 trigram / zoekt | Reject at kit scale | 9.4-13MB (8-11× porter); revisit corpus ≥50MB |
| Embeddings/vector | Reject now | model+runtime 35-40× corpus, English-only vs EN/AR, gain over BM25 unproven |
| AST skeleton reads | **Adopt** `tools/outline.py` triage only | tools skeleton 19.7KB vs 725KB (2.7%); never skill-body substitute |
| tree-sitter / LSP | Reject/defer | per-language deps/servers, corpus 83% prose; rg symbols = AST 636/636 |
| Hash manifest | **Adopt** in search cache invalidation | sha256 all canonical 11ms |
| zstd archive | **Adopt** optional .tar.zst zstd-10, CLI-if-present | 1.52MB vs zip 2.50MB (-39%); zip/tar.gz stay (macOS no zstd) |
| Brotli archives | Reject | q11 70× slower than zstd-10; HTTP catalog only if served |
| Plugin payload dedupe | Open, human pick | plugin zips duplicate loose .wasm, up to 0.56MB raw |
| MessagePack/CBOR/Protobuf/FlatBuffers | Reject | binary -14-18% raw, JSON ties/beats compressed; opaque to agents |
| Delta encoding stage files | Reject | ≤10KB/version, git already deltas; unified diff is the artefact |
| WASM checkers | Reject rewrite | Python C primitives faster (11.6 vs 27.1ms/1MB); WASM stays FigCraft-hosted/compute |
| SQLite WAL/cache DB | Reject now | storage 1.68× JSON; trigger >10k entries/concurrent/cross-project |
| Prompt-cache hygiene | **Adopt** | bundle estimate to footer, SUMMARIES sizes dropped, sorted detector walk; AGENTS reorder rejected |
| Detector output shaping | **Adopt** | skip lines collapsed grouped (-25% summary), path basename in findings, --delta vs prev JSON (-91% fix round); JSON rules-table dedupe sequenced (schema bump) |
| Diff-only reads | Adopt re-reads/review | median diff 21% of full files; never first read, never -U0 default |
| Checker memoization | Sequenced | whole-detector strict key only; fingerprint reuse rejected (names only) |
| Incremental detector | Sequenced PARTIAL only | -51-71% time; never a verdict, differential fixture first |
| Harder caps max-per-rule 1 | Reject | hides distinct findings, extra fix rounds |

Rules: exact search = rg -l scoped; natural-language = search.py
top-10 then drill; tool triage = outline.py; fix rounds =
detector --delta; archives zip+tar.gz+tar.zst(optional).
