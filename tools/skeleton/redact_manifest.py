#!/usr/bin/env python3
"""Redact sensitive fields from a binary patch manifest.

Usage:
    python redact_manifest.py --input private.json --output public.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

SENSITIVE_KEYS = {
    "signature", "signature_pattern", "pattern",
    "original", "original_bytes", "patched", "patched_bytes",
    "before", "after", "bytes",
    "va", "rva", "file_offset", "offset", "offset_from_match",
    "sha256", "source_sha256", "result_sha256",
    "token", "session", "session_key", "password", "secret",
    "api_key", "admin_key", "private_key", "public_key",
    "account_id", "user_id", "uid", "steam_id",
    "binary_path", "file_path", "client_path", "server_path",
    "absolute_path",
}

REDACTED = "<REDACTED>"


def redact(value: Any) -> tuple[Any, int]:
    count = 0
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if key.lower() in SENSITIVE_KEYS:
                out[key] = REDACTED
                count += 1
            else:
                out[key], child_count = redact(item)
                count += child_count
        return out, count
    if isinstance(value, list):
        out = []
        for item in value:
            new_item, child_count = redact(item)
            out.append(new_item)
            count += child_count
        return out, count
    return value, count


def main() -> int:
    parser = argparse.ArgumentParser(description="Redact sensitive fields from a patch manifest.")
    parser.add_argument("--input", required=True, help="Input JSON manifest")
    parser.add_argument("--output", required=True, help="Output redacted JSON manifest")
    args = parser.parse_args()

    source = Path(args.input)
    target = Path(args.output)
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    clean, count = redact(data)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"redacted {count} field(s) -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())