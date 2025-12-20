#!/usr/bin/env bash
set -euo pipefail

# Bootstrap files that are expected to exist on the OpenSVC node filesystem,
# under the service data directory (ex: /srv/{svcpath}/data).
#
# Usage:
#   bash opensvc/mlops/scripts/bootstrap_service_files.sh /srv/papai-dev/mlops/data
#
# It will create:
#   - model-interface/config.yaml (generated from values.example.json)

DATA_DIR="${1:-}"
if [[ -z "${DATA_DIR}" ]]; then
  echo "Usage: bootstrap_service_files.sh <service_data_dir>" >&2
  exit 2
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VALUES="${ROOT_DIR}/values.example.yaml"

mkdir -p "${DATA_DIR}/model-interface"
python3 "${ROOT_DIR}/scripts/render_model_interface_config.py" --values "${VALUES}" --out "${DATA_DIR}/model-interface/config.yaml"

echo "Wrote: ${DATA_DIR}/model-interface/config.yaml"


