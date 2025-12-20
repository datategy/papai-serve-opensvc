#!/usr/bin/env python3
"""
Generate a minimal model-interface config.yaml from opensvc/mlops values.json.

This keeps the repo self-contained: the OpenSVC service mounts a config file at
values.model_interface.config_host_path.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any


def _miniyaml():
    mod_path = Path(__file__).resolve().parents[2] / "scripts" / "miniyaml.py"  # opensvc/scripts/miniyaml.py
    spec = importlib.util.spec_from_file_location("opensvc_miniyaml", mod_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load miniyaml from {mod_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_values(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        y = _miniyaml()
        obj = y.loads(text)
        if not isinstance(obj, dict):
            raise ValueError("values yaml must be a mapping at top level")
        return obj
    return json.loads(text)


def _yaml_dump(data: Any, indent: int = 0) -> str:
    # Minimal YAML emitter (enough for our example structures).
    sp = "  " * indent
    if isinstance(data, dict):
        lines: list[str] = []
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{sp}{k}:")
                lines.append(_yaml_dump(v, indent + 1).rstrip("\n"))
            else:
                if isinstance(v, str) and (":" in v or v.strip() != v):
                    vv = json.dumps(v)  # quote safely
                elif isinstance(v, str):
                    vv = v
                elif v is True:
                    vv = "true"
                elif v is False:
                    vv = "false"
                elif v is None:
                    vv = "null"
                else:
                    vv = str(v)
                lines.append(f"{sp}{k}: {vv}")
        return "\n".join(lines) + "\n"
    if isinstance(data, list):
        lines = []
        for item in data:
            if isinstance(item, (dict, list)):
                lines.append(f"{sp}-")
                lines.append(_yaml_dump(item, indent + 1).rstrip("\n"))
            else:
                lines.append(f"{sp}- {item}")
        return "\n".join(lines) + "\n"
    return f"{sp}{data}\n"


def build_config(values: dict[str, Any]) -> dict[str, Any]:
    mi = values["model_interface"]
    endpoint = mi.get("endpoint_path", "/predict")

    instances = values.get("model_instances", [])
    models = []
    for inst in instances:
        port = int(inst.get("container_port", 8000))
        models.append({"url": f"http://localhost:{port}{endpoint}", "weight": 1.0})

    # Minimal config inspired by the reference service, but kept generic.
    return {
        "inference_listener": {
            "service_name": "webapi",
            "config": {"n_workers": 1, "n_threads": 1, "port": values["ports"]["model_interface"]["container"]},
            "api_keys": mi.get("api_keys", []),
        },
        "model_collection": {
            "config": {"missing_model_inference": "raise-if-any", "decoding": {"type": "json"}},
            "model_requests": {"timeout": 2, "retry": {"attempts": 3, "initial_wait_time": 1, "backoff_factor": 0.3}},
            "models": models,
        },
        "output_data": {"aggregation": {"type": "polling"}},
        "data_storage_backend": {
            "type": "database",
            "config": {
                "engine_url": {
                    # In netns/host, Postgres is reachable on localhost.
                    "url": f"postgresql://{values['postgres']['user']}:{values['postgres']['password']}@localhost:{values['ports']['postgres']['container']}/{values['postgres']['db']}"
                }
            },
        },
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--values", type=Path, default=Path("opensvc/mlops/values.example.yaml"))
    p.add_argument("--out", type=Path, default=None, help="Output file (default: stdout)")
    args = p.parse_args()

    values = _load_values(args.values)
    cfg = build_config(values)
    yml = _yaml_dump(cfg)
    if args.out is None:
        print(yml, end="")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(yml, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


