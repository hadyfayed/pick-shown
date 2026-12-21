#!/bin/sh
# FigCraft MCP launcher — portable automation roots (F-005, Grok v5).
#
# Why: configs used --automation-*-root "." — "." resolves against
# the MCP server process cwd, which a harness may inherit from a
# previous kit folder/session (v5 session, v4 roots: opening the v5
# .figcraft was rejected as outside the read folders). This wrapper
# derives the kit root from its OWN location and passes absolute
# roots, so the same tracked config works in any folder, copied or
# moved, with no per-folder config edits. FIGCRAFT_CLI overrides the
# binary (relative values resolve against the kit root).
# Usage: figcraft-mcp.sh [--print-root] [extra figcraft mcp args...]
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
if [ "${1:-}" = "--print-root" ]; then
  printf '%s\n' "$ROOT"
  exit 0
fi
CLI="${FIGCRAFT_CLI:-$ROOT/figcraft/bin/figcraft-cli}"
case "$CLI" in
  /*) ;;
  *) CLI="$ROOT/$CLI" ;;
esac
exec "$CLI" mcp --headless \
  --automation-read-root "$ROOT" \
  --automation-write-root "$ROOT" "$@"
