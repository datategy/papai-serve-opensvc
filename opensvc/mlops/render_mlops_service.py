#!/usr/bin/env python3
"""
Render an OpenSVC service configuration (JSON) for a papAI MLOps stack.

This script is intentionally dependency-free (stdlib only).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

def _miniyaml():
    """
    Load the local minimal YAML implementation without requiring a Python package install.
    """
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
        data = y.loads(text)
        if not isinstance(data, dict):
            raise ValueError("values yaml must be a mapping at top level")
        return data
    return json.loads(text)


def _docker_env_to_run_args(env: dict[str, str]) -> str:
    # Order is kept stable for reproducible outputs.
    parts: list[str] = []
    for k in sorted(env.keys()):
        v = env[k]
        parts.append(f"-e {k}={v}")
    return " ".join(parts)


def _docker_ports_to_run_args(ports: list[tuple[int, int]]) -> str:
    return " ".join([f"-p {h}:{c}" for (h, c) in ports])


def _docker_vols_to_run_args(vols: list[tuple[str, str, str]]) -> str:
    # (host_path, container_path, mode)
    return " ".join([f"-v {h}:{c}:{m}" for (h, c, m) in vols])

def _join_args(*parts: str) -> str:
    """Join docker args fragments, skipping empty fragments."""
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
    images = values["images"]
    ports = values["ports"]
    data_root = values["paths"]["data_root"]
    components = values.get("components", {})
    profile = values.get("profile", "edge")

    default_section: dict[str, Any] = {
        "env": values["metadata"].get("env", "DEV"),
    }
    docker_data_dir = values["metadata"].get("docker_data_dir")
    if docker_data_dir:
        default_section["docker_data_dir"] = docker_data_dir

    cfg: dict[str, Any] = {"DEFAULT": default_section}

    use_netns = mode == "netns"
    use_hostnet = mode == "host"
    if mode not in {"host", "netns"}:
        raise ValueError("mode must be one of: host, netns")

    # Network namespace holder (recommended OpenSVC pattern for multi-containers + ip#netns)
    if use_netns:
        cfg["container#0"] = {
            "type": "docker",
            "image": images["pause"],
            "rm": True,
        }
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

    def _netns_key() -> dict[str, str]:
        return {"netns": "container#0"} if use_netns else {}

    def _net_arg() -> str:
        # In "host" mode, all containers share host network namespace, so localhost works between services.
        # In "netns" mode, containers share the pause container network namespace (no --net needed).
        return "--net=host" if use_hostnet else ""

    next_rid = 1

    def _add_container(section: dict[str, Any]) -> str:
        nonlocal next_rid
        rid = f"container#{next_rid}"
        next_rid += 1
        cfg[rid] = section
        return rid

    # --- Postgres (predictions/feedback/state) ---
    if components.get("postgres", True):
        pg = values["postgres"]
        pg_ports: list[tuple[int, int]] = []
        _add_container(
            {
                "type": "docker",
                "image": images["postgres"],
                **_netns_key(),
                "rm": True,
                "run_args": _join_args(
                    _net_arg(),
                    _docker_ports_to_run_args(pg_ports),
                    _docker_env_to_run_args(
                        {
                            "POSTGRES_USER": pg["user"],
                            "POSTGRES_PASSWORD": pg["password"],
                            "POSTGRES_DB": pg["db"],
                        }
                    ),
                    _docker_vols_to_run_args([(f"{data_root}/postgres", "/var/lib/postgresql/data", "rw")]),
                ),
            }
        )

    # --- RabbitMQ (broker) ---
    if components.get("rabbitmq", profile == "full"):
        rmq_ports: list[tuple[int, int]] = []
        _add_container(
            {
                "type": "docker",
                "image": images["rabbitmq"],
                **_netns_key(),
                "rm": True,
                "run_args": _join_args(
                    _net_arg(),
                    _docker_ports_to_run_args(rmq_ports),
                    _docker_env_to_run_args(
                        {
                            "RABBITMQ_DEFAULT_USER": values["rabbitmq"]["user"],
                            "RABBITMQ_DEFAULT_PASS": values["rabbitmq"]["password"],
                        }
                    ),
                    _docker_vols_to_run_args([(f"{data_root}/rabbitmq", "/var/lib/rabbitmq", "rw")]),
                ),
            }
        )

    # --- MinIO (artefacts) ---
    if components.get("minio", profile == "full"):
        minio_ports: list[tuple[int, int]] = []
        _add_container(
            {
                "type": "docker",
                "image": images["minio"],
                **_netns_key(),
                "rm": True,
                "run_args": _join_args(
                    _net_arg(),
                    _docker_ports_to_run_args(minio_ports),
                    _docker_env_to_run_args(
                        {
                            "MINIO_ROOT_USER": values["minio"]["root_user"],
                            "MINIO_ROOT_PASSWORD": values["minio"]["root_password"],
                        }
                    ),
                    _docker_vols_to_run_args([(f"{data_root}/minio", "/data", "rw")]),
                ),
                "command": "server /data --console-address :9001",
            }
        )

    # --- Builder service (papAI deployment/orchestration) ---
    # Note: actual env vars must be aligned with builder-service's BaseSettings.
    if components.get("builder_service", profile == "full"):
        bs_ports: list[tuple[int, int]] = []
        bs_env = dict(values.get("builder_service", {}).get("env", {}))
        if components.get("postgres", True):
            pg = values["postgres"]
            bs_env.setdefault(
                "DATABASE_URL",
                f"postgresql://{pg['user']}:{pg['password']}@localhost:{ports['postgres']['container']}/{pg['db']}",
            )
        if components.get("rabbitmq", profile == "full"):
            bs_env.setdefault(
                "RABBITMQ_URL",
                f"amqp://{values['rabbitmq']['user']}:{values['rabbitmq']['password']}@localhost:5672/",
            )
        _add_container(
            {
                "type": "docker",
                "image": images["builder_service"],
                **_netns_key(),
                "rm": True,
                "run_args": _join_args(
                    _net_arg(),
                    _docker_ports_to_run_args(bs_ports),
                    _docker_env_to_run_args(bs_env),
                ),
            }
        )

    # --- Model Interface service (gateway) ---
    mi_ports: list[tuple[int, int]] = []
    mi_cfg_host = values["model_interface"]["config_host_path"]
    mi_cfg_container = values["model_interface"]["config_mount_path"]
    _add_container(
        {
            "type": "docker",
            "image": images["model_interface"],
            **_netns_key(),
            "rm": True,
            "run_args": _join_args(
                _net_arg(),
                _docker_ports_to_run_args(mi_ports),
                _docker_vols_to_run_args([(mi_cfg_host, mi_cfg_container, "ro")]),
                _docker_env_to_run_args(
                    {
                        # Align with model-interface-service config expectations (config file path is app-specific).
                        "PAPAI_CONFIG_PATH": mi_cfg_container,
                    }
                ),
            ),
        }
    )

    # --- Model Instances (pool) ---
    # Model instances typically expose /predict. In netns mode, multiple instances require distinct ports.
    instances = values.get("model_instances") or [
        {"name": "model1-v1", "image": images["model_instance"], "container_port": 8000}
    ]
    for inst in instances:
        img = inst.get("image") or images["model_instance"]
        port = int(inst.get("container_port", 8000))
        inst_env = dict(inst.get("env", {}))
        # Convention: many app servers read PORT from env; keep it as a hint (optional).
        inst_env.setdefault("PORT", str(port))
        _add_container(
            {
                "type": "docker",
                "image": img,
                **_netns_key(),
                "rm": True,
                "run_args": _join_args(
                    _net_arg(),
                    _docker_env_to_run_args(inst_env),
                ),
            }
        )

    return Rendered(config=cfg)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--values",
        type=Path,
        default=Path("opensvc/mlops/values.example.yaml"),
        help="Path to a values YAML/JSON file",
    )
    parser.add_argument(
        "--mode",
        choices=["host", "netns"],
        default="host",
        help="Networking mode",
    )
    parser.add_argument("--out", type=Path, default=None, help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "yaml"], default="yaml", help="Output format (yaml is for repo; OpenSVC consumes json/ini)")
    args = parser.parse_args()

    values = _load_values(args.values)
    rendered = render(values, mode=args.mode)
    data = rendered.dumps_yaml() if args.format == "yaml" else rendered.dumps()

    if args.out is None:
        print(data, end="")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


