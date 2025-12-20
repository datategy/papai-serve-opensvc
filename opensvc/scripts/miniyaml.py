#!/usr/bin/env python3
"""
Very small YAML loader/dumper for a restricted subset we use in this repo:

- dictionaries (key: value)
- nested dicts by indentation (2 spaces)
- lists:
  - item
  - key: value (as list item dict)
- scalars: strings, ints, floats, booleans, null

This avoids external dependencies (PyYAML) while keeping YAML as the source of truth.
"""

from __future__ import annotations

import json
import re
from typing import Any


_BOOL = {"true": True, "false": False}
_NULL = {"null": None, "~": None}


def _parse_scalar(s: str) -> Any:
    s = s.strip()
    if s == "":
        return ""
    if s[0] in {"'", '"'}:
        # Use json to unquote safely for double quotes; for single quotes do a minimal parse
        if s[0] == '"':
            return json.loads(s)
        # single quoted yaml string
        if s[-1] != "'":
            return s
        inner = s[1:-1].replace("''", "'")
        return inner
    lower = s.lower()
    if lower in _BOOL:
        return _BOOL[lower]
    if lower in _NULL:
        return _NULL[lower]
    # numbers
    if re.fullmatch(r"-?\d+", s):
        try:
            return int(s)
        except Exception:
            return s
    if re.fullmatch(r"-?\d+\.\d+", s):
        try:
            return float(s)
        except Exception:
            return s
    return s


def loads(text: str) -> Any:
    lines = [ln.rstrip("\n") for ln in text.splitlines()]
    # drop empty lines and comments-only lines
    raw: list[tuple[int, str]] = []
    for ln in lines:
        if not ln.strip():
            continue
        if ln.lstrip().startswith("#"):
            continue
        indent = len(ln) - len(ln.lstrip(" "))
        raw.append((indent, ln.lstrip(" ")))

    idx = 0

    def parse_block(expected_indent: int) -> Any:
        nonlocal idx
        # Determine if this block is a list or dict by peeking
        if idx >= len(raw):
            return {}
        indent, content = raw[idx]
        if indent != expected_indent:
            return {}
        is_list = content.startswith("-")
        if is_list:
            out_list: list[Any] = []
            while idx < len(raw):
                indent, content = raw[idx]
                if indent < expected_indent:
                    break
                if indent != expected_indent:
                    break
                if not content.startswith("-"):
                    break
                item = content[1:].lstrip(" ")
                idx += 1
                if item == "":
                    # nested structure
                    out_list.append(parse_block(expected_indent + 2))
                    continue
                if ":" in item:
                    k, v = item.split(":", 1)
                    k = k.strip()
                    v = v.strip()
                    if v == "":
                        val = parse_block(expected_indent + 2)
                    else:
                        val = _parse_scalar(v)
                    # allow more keys at deeper indent to extend this dict item
                    if idx < len(raw) and raw[idx][0] == expected_indent + 2 and not raw[idx][1].startswith("-"):
                        extra = parse_block(expected_indent + 2)
                        if isinstance(extra, dict):
                            extra = dict(extra)
                            extra.pop(k, None)
                            d = {k: val, **extra}
                            out_list.append(d)
                        else:
                            out_list.append({k: val})
                    else:
                        out_list.append({k: val})
                else:
                    out_list.append(_parse_scalar(item))
            return out_list

        out_dict: dict[str, Any] = {}
        while idx < len(raw):
            indent, content = raw[idx]
            if indent < expected_indent:
                break
            if indent != expected_indent:
                break
            if content.startswith("-"):
                break
            if ":" not in content:
                raise ValueError(f"Invalid YAML line (expected key: value): {content}")
            k, v = content.split(":", 1)
            k = k.strip()
            v = v.strip()
            idx += 1
            if v == "":
                out_dict[k] = parse_block(expected_indent + 2)
            else:
                out_dict[k] = _parse_scalar(v)
        return out_dict

    result = parse_block(0)
    return result


def dumps(data: Any, indent: int = 0) -> str:
    sp = "  " * indent
    if isinstance(data, dict):
        lines: list[str] = []
        for k in sorted(data.keys()):
            v = data[k]
            if isinstance(v, (dict, list)):
                lines.append(f"{sp}{k}:")
                lines.append(dumps(v, indent + 1).rstrip("\n"))
            else:
                if isinstance(v, str):
                    vv = json.dumps(v)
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
        lines: list[str] = []
        for item in data:
            if isinstance(item, (dict, list)):
                lines.append(f"{sp}-")
                lines.append(dumps(item, indent + 1).rstrip("\n"))
            else:
                lines.append(f"{sp}- {json.dumps(item) if isinstance(item, str) else item}")
        return "\n".join(lines) + "\n"
    return f"{sp}{json.dumps(data) if isinstance(data, str) else data}\n"


