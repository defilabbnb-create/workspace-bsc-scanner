#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$ROOT/projects/demo-project"
CMD="${1:-help}"

show_help() {
  cat <<'EOF'
zongkong dispatch usage:
  bash scripts/zongkong_dispatch.sh status
  bash scripts/zongkong_dispatch.sh demo
  bash scripts/zongkong_dispatch.sh accept
  bash scripts/zongkong_dispatch.sh logs
  bash scripts/zongkong_dispatch.sh route

commands:
  status  show project/task status
  demo    run minimal host-controlled demo flow
  accept  run acceptance checks only
  logs    show recent role logs
  route   show current chanpin routing manifest
EOF
}

case "$CMD" in
  status)
    echo "[zongkong] project status"
    sed -n '1,220p' "$PROJECT_ROOT/STATUS.json"
    echo
    echo "[zongkong] task status"
    sed -n '1,220p' "$PROJECT_ROOT/tasks/task-001.json"
    ;;
  demo)
    echo "[zongkong] run demo flow"
    bash "$ROOT/scripts/demo_flow.sh"
    ;;
  accept)
    echo "[zongkong] run acceptance"
    bash "$ROOT/scripts/demo_accept.sh"
    ;;
  logs)
    echo "[zongkong] recent role logs"
    for f in "$PROJECT_ROOT"/07_shigu/*.json; do
      [ -f "$f" ] || continue
      echo "--- $(basename "$f")"
      sed -n '1,120p' "$f"
    done
    ;;
  route)
    echo "[zongkong] current routing manifest"
    python3 "$ROOT/scripts/read_routing.py"
    ;;
  *)
    show_help
    ;;
esac
