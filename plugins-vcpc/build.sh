#!/usr/bin/env bash
# Build the VectorCraft/PhotoCraft plug-ins and refresh dist/*.wasm.
# Needs Rust with the wasm32-unknown-unknown target:
#   rustup target add wasm32-unknown-unknown
# Set CARGO to pick a toolchain, e.g. CARGO="cargo +1.95".
# Set OFFLINE=1 to build from the local cargo cache only.
set -euo pipefail
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
# shellcheck disable=SC2086
$CARGO build --release --target wasm32-unknown-unknown --manifest-path src/Cargo.toml ${OFFLINE:+--offline}
mkdir -p dist
cp src/target/wasm32-unknown-unknown/release/vc_mark_tools.wasm dist/vc-mark-tools.wasm
cp src/target/wasm32-unknown-unknown/release/vc_mark_report.wasm dist/vc-mark-report.wasm
cp src/target/wasm32-unknown-unknown/release/pc_exact_recolour.wasm dist/pc-exact-recolour.wasm
ls -la dist/
