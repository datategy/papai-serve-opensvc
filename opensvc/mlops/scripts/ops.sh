#!/usr/bin/env bash
set -euo pipefail

# Small helper for common OpenSVC operations on papai-serve MLOps service.
#
# Usage:
#   bash opensvc/mlops/scripts/ops.sh <svc_path> status
#   bash opensvc/mlops/scripts/ops.sh <svc_path> logs
#   bash opensvc/mlops/scripts/ops.sh <svc_path> docker-ps
#   bash opensvc/mlops/scripts/ops.sh <svc_path> status-r
#   bash opensvc/mlops/scripts/ops.sh <svc_path> edit-config
#   bash opensvc/mlops/scripts/ops.sh <svc_path> set-kw <key>=<value> [<key>=<value>...]
#   bash opensvc/mlops/scripts/ops.sh <svc_path> deploy-host
#   bash opensvc/mlops/scripts/ops.sh <svc_path> deploy-netns
#
# Example:
#   bash opensvc/mlops/scripts/ops.sh papai-dev/mlops status

SVC_PATH="${1:-}"
ACTION="${2:-}"

if [[ -z "${SVC_PATH}" || -z "${ACTION}" ]]; then
  echo "Usage: ops.sh <svc_path> <action>" >&2
  exit 2
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VALUES="${ROOT_DIR}/values.example.yaml"

case "${ACTION}" in
  status)
    om "${SVC_PATH}" print status
    ;;
  status-r)
    om "${SVC_PATH}" print status -r
    ;;
  config)
    om "${SVC_PATH}" print config
    ;;
  edit-config)
    om "${SVC_PATH}" edit config
    ;;
  set-kw)
    shift 2
    if [[ $# -lt 1 ]]; then
      echo "Usage: ops.sh <svc_path> set-kw <key>=<value> [<key>=<value>...]" >&2
      exit 2
    fi
    cmd=(om "${SVC_PATH}" set)
    for kv in "$@"; do
      cmd+=(--kw "${kv}")
    done
    "${cmd[@]}"
    ;;
  logs)
    om "${SVC_PATH}" logs --follow
    ;;
  docker-ps)
    om "${SVC_PATH}" docker ps
    ;;
  start)
    om "${SVC_PATH}" start --local
    ;;
  stop)
    om "${SVC_PATH}" stop --local
    ;;
  restart)
    om "${SVC_PATH}" restart --local
    ;;
  render-host)
    python3 "${ROOT_DIR}/render_mlops_service.py" --mode host --values "${VALUES}" --format yaml
    ;;
  render-netns)
    python3 "${ROOT_DIR}/render_mlops_service.py" --mode netns --values "${VALUES}" --format yaml
    ;;
  deploy-host)
    tmp_yaml="$(mktemp)"
    tmp_json="$(mktemp)"
    python3 "${ROOT_DIR}/render_mlops_service.py" --mode host --values "${VALUES}" --format yaml --out "${tmp_yaml}"
    python3 "${ROOT_DIR}/scripts/opensvc_yaml_to_json.py" "${tmp_yaml}" --out "${tmp_json}"
    cat "${tmp_json}" | om "${SVC_PATH}" deploy --config=- --provision --local
    ;;
  deploy-netns)
    tmp_yaml="$(mktemp)"
    tmp_json="$(mktemp)"
    python3 "${ROOT_DIR}/render_mlops_service.py" --mode netns --values "${VALUES}" --format yaml --out "${tmp_yaml}"
    python3 "${ROOT_DIR}/scripts/opensvc_yaml_to_json.py" "${tmp_yaml}" --out "${tmp_json}"
    cat "${tmp_json}" | om "${SVC_PATH}" deploy --config=- --provision --local
    ;;
  *)
    echo "Unknown action: ${ACTION}" >&2
    exit 2
    ;;
esac


