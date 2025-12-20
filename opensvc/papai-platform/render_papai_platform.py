#!/usr/bin/env python3
"""
Render an OpenSVC service configuration (JSON) for a papAI platform stack.

This renderer is intentionally minimal and uses placeholders for images.
It provides a coherent OpenSVC structure to be reviewed and adapted.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _miniyaml():
    mod_path = Path(__file__).resolve().parents[1] / "scripts" / "miniyaml.py"  # opensvc/scripts/miniyaml.py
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


def _env_to_args(env: dict[str, str]) -> str:
    return " ".join([f"-e {k}={env[k]}" for k in sorted(env.keys())]).strip()


def _vols_to_args(vols: list[tuple[str, str, str]]) -> str:
    return " ".join([f"-v {h}:{c}:{m}" for (h, c, m) in vols]).strip()


def _join(*parts: str) -> str:
    return " ".join([p for p in parts if p]).strip()


@dataclass(frozen=True)
class Rendered:
    config: dict[str, Any]

    def dumps(self) -> str:
        return json.dumps(self.config, indent=2, sort_keys=True) + "\n"

    def dumps_yaml(self) -> str:
        y = _miniyaml()
        return y.dumps(self.config)


def render(values: dict[str, Any], mode: str) -> Rendered:
    if mode not in {"netns", "host"}:
        raise ValueError("mode must be one of: host, netns")

    use_netns = mode == "netns"
    use_host = mode == "host"

    images = values["images"]
    data_root = values["paths"]["data_root"]

    cfg: dict[str, Any] = {
        "DEFAULT": {
            "env": values["metadata"].get("env", "DEV"),
            **({"docker_data_dir": values["metadata"]["docker_data_dir"]} if values["metadata"].get("docker_data_dir") else {}),
        }
    }

    def _netns_key() -> dict[str, str]:
        return {"netns": "container#0"} if use_netns else {}

    def _net_arg() -> str:
        return "--net=host" if use_host else ""

    if use_netns:
        cfg["container#0"] = {"type": "docker", "image": images["pause"], "rm": True}
        cfg["ip#0"] = {
            "type": "netns",
            "mode": "ipvlan-l2",
            "netns": "container#0",
            "ipdev": "{env.bridge}",
            "ipname": "{env.ipaddr}",
            "netmask": "{env.netmask}",
            "gateway": "{env.gateway}",
        }
        cfg["env"] = {
            "bridge": values["netns"].get("bridge", "docker0"),
            "ipaddr": values["netns"].get("ipaddr", ""),
            "netmask": values["netns"].get("netmask", ""),
            "gateway": values["netns"].get("gateway", ""),
        }

    # Postgres
    pg = values["postgres"]
    cfg["container#1"] = {
        "type": "docker",
        "image": images["postgres"],
        **_netns_key(),
        "rm": True,
        "run_args": _join(
            _net_arg(),
            _env_to_args(
                {"POSTGRES_USER": pg["user"], "POSTGRES_PASSWORD": pg["password"], "POSTGRES_DB": pg["db"]}
            ),
            _vols_to_args([(f"{data_root}/postgres", "/var/lib/postgresql/data", "rw")]),
        ),
    }

    # MinIO
    mi = values["minio"]
    cfg["container#2"] = {
        "type": "docker",
        "image": images["minio"],
        **_netns_key(),
        "rm": True,
        "command": "server /data --console-address :9001",
        "run_args": _join(
            _net_arg(),
            _env_to_args({"MINIO_ROOT_USER": mi["root_user"], "MINIO_ROOT_PASSWORD": mi["root_password"]}),
            _vols_to_args([(f"{data_root}/minio", "/data", "rw")]),
        ),
    }

    # Keycloak (placeholder)
    kc = values["keycloak"]
    cfg["container#3"] = {
        "type": "docker",
        "image": images["keycloak"],
        **_netns_key(),
        "rm": True,
        "command": "start-dev",
        "run_args": _join(
            _net_arg(),
            _env_to_args(
                {
                    "KEYCLOAK_ADMIN": kc["admin_user"],
                    "KEYCLOAK_ADMIN_PASSWORD": kc["admin_password"],
                }
            ),
        ),
    }

    # papAI core (placeholder)
    cfg["container#4"] = {
        "type": "docker",
        "image": images["papai_core"],
        **_netns_key(),
        "rm": True,
        "run_args": _net_arg(),
    }

    # Frontend (placeholder)
    cfg["container#5"] = {
        "type": "docker",
        "image": images["papai_frontend"],
        **_netns_key(),
        "rm": True,
        "run_args": _net_arg(),
    }

    # Spark (optional placeholder)
    cfg["container#6"] = {
        "type": "docker",
        "image": images["spark"],
        **_netns_key(),
        "rm": True,
        "run_args": _net_arg(),
    }

    return Rendered(cfg)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument(
        "--values",
        type=Path,
        default=Path("opensvc/papai-platform/values.example.yaml"),
        help="Values YAML/JSON",
    )
    p.add_argument("--mode", choices=["host", "netns"], default="netns")
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--format", choices=["yaml", "json"], default="yaml")
    args = p.parse_args()

    values = _load_values(args.values)
    r = render(values, mode=args.mode)
    rendered = r.dumps_yaml() if args.format == "yaml" else r.dumps()
    if args.out is None:
        print(rendered, end="")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


