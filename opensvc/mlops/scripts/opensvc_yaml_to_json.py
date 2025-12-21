#!/usr/bin/env python3
"""
Convert an OpenSVC YAML config (repo source-of-truth) to OpenSVC JSON.

OpenSVC consumes INI or JSON. We keep YAML files in the repo for readability.
"""

from __future__ import annotations

import argparse
import json
import importlib.util
from pathlib import Path


def _miniyaml():
    mod_path = Path(__file__).resolve().parents[2] / "scripts" / "miniyaml.py"  # opensvc/scripts/miniyaml.py
    spec = importlib.util.spec_from_file_location("opensvc_miniyaml", mod_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load miniyaml from {mod_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("input_yaml", type=Path)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    y = _miniyaml()
    obj = y.loads(args.input_yaml.read_text(encoding="utf-8"))
    data = json.dumps(obj, indent=2, sort_keys=True) + "\n"
    if args.out is None:
        print(data, end="")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


