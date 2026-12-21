#!/usr/bin/env bash
# Build the FigCraft plugin pack and assemble dist/<plugin>/ folders
# (figcraft-plugin.json + .wasm), then refresh the top-level plugin
# folders and .zip files in this directory ready to import in FigCraft.
#
# Prerequisites: Rust (rustup) with the wasm32-unknown-unknown target,
# e.g. `rustup target add wasm32-unknown-unknown --toolchain 1.95`.
# The official FigCraft repo is NOT vendored in this kit (84 MB); it is
# needed both for the Tidy names / Swatch grid examples and for the
# plugin SDK that src/Cargo.toml depends on (../upstream/plugins/sdk).
# Clone it once, next to this script:
#   git clone --branch v0.21.0 --depth 1 \
#     https://github.com/storytold/figcraft.git upstream
set -euo pipefail
cd "$(dirname "$0")"

# On the original build VM the toolchain lived in a non-default place;
# use it only if it actually exists. Everywhere else (e.g. macOS) the
# user's normal rustup/cargo install is used untouched.
if [ -z "${RUSTUP_HOME:-}" ] && [ -d "$HOME/workspace/desigma/toolchain/rustup" ]; then
  export RUSTUP_HOME="$HOME/workspace/desigma/toolchain/rustup"
fi
if [ -z "${CARGO_HOME:-}" ] && [ -d "$HOME/workspace/desigma/toolchain/cargo" ]; then
  export CARGO_HOME="$HOME/workspace/desigma/toolchain/cargo"
  export PATH="$CARGO_HOME/bin:$PATH"
fi
TOOLCHAIN="${TOOLCHAIN:-1.95}"
# Keep build-machine paths out of the .wasm panic strings.
export RUSTFLAGS="${RUSTFLAGS:-} --remap-path-prefix=$HOME=/build"

if [ ! -d upstream/plugins ]; then
  echo "error: upstream/ (official FigCraft clone) not found." >&2
  echo "Clone it first:" >&2
  echo "  git clone --branch v0.21.0 --depth 1 https://github.com/storytold/figcraft.git upstream" >&2
  exit 1
fi

# Official examples (Tidy names, Swatch grid) from upstream clone.
(cd upstream/plugins && cargo +"$TOOLCHAIN" build --release --target wasm32-unknown-unknown -p tidy-names -p swatch-grid)
# Our plugins.
(cd src && cargo +"$TOOLCHAIN" build --release --target wasm32-unknown-unknown)

mkdir -p dist/tidy-names dist/swatch-grid dist/design-lint dist/design2code dist/token-binder dist/redraw
cp upstream/plugins/examples/tidy-names/figcraft-plugin.json dist/tidy-names/
cp upstream/plugins/target/wasm32-unknown-unknown/release/tidy_names.wasm dist/tidy-names/
cp upstream/plugins/examples/swatch-grid/figcraft-plugin.json dist/swatch-grid/
cp upstream/plugins/target/wasm32-unknown-unknown/release/swatch_grid.wasm dist/swatch-grid/
cp src/design-lint/figcraft-plugin.json dist/design-lint/
cp src/target/wasm32-unknown-unknown/release/design_lint.wasm dist/design-lint/
cp src/design2code/figcraft-plugin.json dist/design2code/
cp src/target/wasm32-unknown-unknown/release/design2code.wasm dist/design2code/
cp src/token-binder/figcraft-plugin.json dist/token-binder/
cp src/target/wasm32-unknown-unknown/release/token_binder.wasm dist/token-binder/
cp src/redraw/figcraft-plugin.json dist/redraw/
cp src/target/wasm32-unknown-unknown/release/redraw.wasm dist/redraw/

# Refresh the installable folders + zips at the top level of this kit.
for p in tidy-names swatch-grid design-lint design2code token-binder redraw; do
  mkdir -p "$p"
  cp dist/"$p"/* "$p"/
  if command -v zip >/dev/null 2>&1; then
    rm -f "$p.zip"
    zip -qr "$p.zip" "$p"
  fi
done
ls -la dist/*/
