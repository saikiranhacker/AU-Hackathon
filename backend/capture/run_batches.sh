#!/bin/zsh
# Capture URLs in batches: each batch opens N tabs on N unique, not-yet-attempted URLs, runs once, then the next batch.
# Usage: capture/run_batches.sh [tabs=50]   (run from backend/; resumable - attempted URLs are kept in capture/attempted.txt)
cd "$(dirname "$0")/.." || exit 1
N=${1:-50}
touch capture/attempted.txt
i=0
while true; do
  python3 - "$N" <<'EOF'
import json, os, sys
n = int(sys.argv[1])
done = {e["url"] for e in json.load(open("capture/pages/index.json"))} if os.path.exists("capture/pages/index.json") else set()
tried = set(open("capture/attempted.txt").read().split())
todo = [u for u in open(os.environ.get("URLS","capture/urls_main.txt")).read().split() if u not in done and u not in tried][:n]
open("capture/batch.txt", "w").write("\n".join(todo) + "\n")
open("capture/attempted.txt", "a").write("".join(u + "\n" for u in todo))
print(len(todo))
EOF
  [ -s capture/batch.txt ] && [ "$(wc -l < capture/batch.txt)" -gt 0 ] && [ -n "$(tr -d '[:space:]' < capture/batch.txt)" ] || { echo "ALL BATCHES DONE"; break; }
  i=$((i+1)); echo "=== batch $i: $(wc -l < capture/batch.txt) URLs, $N tabs ==="
  node scripts/browser_capture.js pages capture/batch.txt capture/pages 1000 "$N"   # exit code 2 on browser close is normal
  echo "=== batch $i finished, saved so far: $(ls capture/pages/*.md | wc -l) ==="
  sleep 20
done
