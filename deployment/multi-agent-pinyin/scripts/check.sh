#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
docker compose ps
docker logs --tail=80 worker-chanpin || true
docker logs --tail=80 worker-houduan || true
docker logs --tail=80 worker-qianduan || true
docker logs --tail=80 worker-ceshi || true
