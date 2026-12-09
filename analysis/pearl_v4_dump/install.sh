#!/usr/bin/env bash
# Copy the red-team dump module into a local clone of Pearl at commit 5bae0e8.
# Usage: install.sh /path/to/pearl
# The clone is ours and offline; nothing here touches Pearl's network.
set -euo pipefail
PEARL="$1"
HERE="$(cd "$(dirname "$0")" && pwd)"
test "$(git -C "$PEARL" rev-parse --short=7 HEAD)" = "5bae0e8" || { echo "Pearl clone is not at 5bae0e8"; exit 1; }
cp "$HERE/redteam_dump.rs" "$PEARL/zk-pow/src/v4/api/redteam_dump.rs"
grep -q "mod redteam_dump;" "$PEARL/zk-pow/src/v4/api/mod.rs" || echo "mod redteam_dump;" >> "$PEARL/zk-pow/src/v4/api/mod.rs"
echo "installed into $PEARL"
