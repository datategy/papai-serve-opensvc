#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-host}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VALUES="${ROOT_DIR}/mlops/values.example.yaml"

OUT_DIR="${ROOT_DIR}/mlops/out"
mkdir -p "${OUT_DIR}"

OUT_YAML="${OUT_DIR}/papai-mlops.${MODE}.rendered.opensvc.yaml"
OUT_JSON="${OUT_DIR}/papai-mlops.${MODE}.rendered.opensvc.json"

python3 "${ROOT_DIR}/mlops/render_mlops_service.py" --mode "${MODE}" --values "${VALUES}" --format yaml --out "${OUT_YAML}"
python3 "${ROOT_DIR}/mlops/scripts/opensvc_yaml_to_json.py" "${OUT_YAML}" --out "${OUT_JSON}"
python3 "${ROOT_DIR}/mlops/scripts/validate_opensvc_config.py" "${OUT_JSON}"

echo
echo "Rendered YAML (repo-style): ${OUT_YAML}"
echo "Rendered JSON (OpenSVC input): ${OUT_JSON}"
echo
echo "Example OpenSVC command (adapt svc path / flags to your environment):"
echo "cat \"${OUT_JSON}\" | om papai-dev/mlops deploy --config=- --provision --local"


