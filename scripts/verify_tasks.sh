#!/usr/bin/env bash
# Run Harbor's validation matrix on every task package in a folder and print the rewards.
#
#   scripts/verify_tasks.sh                          # output/run-submission/tasks
#   scripts/verify_tasks.sh path/to/tasks [out_dir]
#
# Uses exactly the commands from the participant guide:
#   harbor run -p <task_dir> -a nop    -k 1 -o <out_dir> --no-delete -y   (expect 0.0)
#   harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y   (expect 1.0)
# Exits 0 only if at least one task ran and every task scored nop 0.0 and oracle 1.0.
set -uo pipefail
shopt -s nullglob

TASKS="${1:-output/run-submission/tasks}"
OUT="${2:-$(mktemp -d "${TMPDIR:-/tmp}/harbor-verify.XXXXXX")}"
HARBOR="${HARBOR:-$(command -v harbor || echo .venv/bin/harbor)}"

[ -d "$TASKS" ] || { echo "no such folder: $TASKS" >&2; exit 2; }
mkdir -p "$OUT"
docker info >/dev/null 2>&1 || { echo "Docker is not running" >&2; exit 2; }
"$HARBOR" --version >/dev/null 2>&1 || { echo "harbor not found (pip install 'harbor==0.25.*')" >&2; exit 2; }

reward() {  # reward.txt of the single trial in a fresh job folder, or "none"
  local files=()
  while IFS= read -r -d '' f; do files+=("$f"); done \
    < <(find "$1" -path '*verifier*' -name reward.txt -print0 2>/dev/null)
  if [ "${#files[@]}" -eq 1 ]; then tr -d '[:space:]' < "${files[0]}"; else echo "none"; fi
}

printf '%-40s %6s %8s  %s\n' TASK NOP ORACLE RESULT
fail=0; count=0
for task in "$TASKS"/*/; do
  [ -f "$task/task.toml" ] || continue
  name="$(basename "$task")"; count=$((count + 1))
  harbor_ok=1
  for agent in nop oracle; do
    rm -rf "$OUT/$name/$agent"
    if ! "$HARBOR" run -p "$task" -a "$agent" -k 1 -o "$OUT/$name/$agent" --no-delete -y -q \
        > "$OUT/$name-$agent.log" 2>&1; then
      harbor_ok=0; echo "  harbor exited non-zero for $name/$agent (see $OUT/$name-$agent.log)" >&2
    fi
  done
  n="$(reward "$OUT/$name/nop")"; o="$(reward "$OUT/$name/oracle")"
  if [ "$harbor_ok" = 1 ] && [ "$n" = "0.0" ] && [ "$o" = "1.0" ]; then r=PASS; else r=FAIL; fail=1; fi
  printf '%-40s %6s %8s  %s\n' "$name" "$n" "$o" "$r"
done
[ "$count" -gt 0 ] || { echo "no task packages (folders with task.toml) in $TASKS" >&2; exit 2; }
echo "Harbor job folders and logs: $OUT"
exit $fail
