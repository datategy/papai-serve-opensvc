#!/usr/bin/env python3
"""
Very small validation helper for OpenSVC JSON service configs.

This is not a replacement for `om <svc> validate config`, but helps to catch
obvious issues in a dry-run context.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any


RID_RE = re.compile(r"^(DEFAULT|env|(container|ip|disk|fs|volume|sync)#\d+)$")


def fail(msg: str) -> None:
    print(f"[validate_opensvc_config] ERROR: {msg}", file=sys.stderr)
    raise SystemExit(2)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: validate_opensvc_config.py <service.json>", file=sys.stderr)
        return 2

    path = Path(sys.argv[1])
    cfg: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(cfg, dict) or not cfg:
        fail("Top-level config must be a non-empty JSON object.")

    for rid, section in cfg.items():
        if not RID_RE.match(rid):
            fail(f"Unexpected section key '{rid}'. Expected keys like 'DEFAULT', 'env', 'container#1', 'ip#0', ...")
        if not isinstance(section, dict):
            fail(f"Section '{rid}' must be a JSON object.")

        if rid.startswith("container#"):
            if section.get("type") != "docker":
                fail(f"Section '{rid}': expected type='docker'")
            if not isinstance(section.get("image"), str) or not section["image"]:
                fail(f"Section '{rid}': missing/empty 'image'")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())


