"""Wildcard signature scanning with uniqueness reporting.

Signature syntax: hex bytes separated by spaces, "??" matches any byte.

    "48 8B 0D ?? ?? ?? ?? 48 89 C2"

Usage (library):
    from sigscan import compile_pattern, scan_unique
    pat = compile_pattern("48 8B 0D ?? ?? ?? ??")
    hits = scan_unique(buffer, pat)

Usage (cli):
    python sigscan.py <binary> "<signature>" [--section .text]
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass


@dataclass
class Pattern:
    regex: re.Pattern
    width: int


def compile_pattern(sig: str) -> Pattern:
    tokens = sig.split()
    if not tokens:
        raise ValueError("empty signature")
    parts = []
    for t in tokens:
        if t in ("??", "?"):
            parts.append(b".")
        else:
            if len(t) != 2:
                raise ValueError(f"bad token: {t!r}")
            parts.append(re.escape(bytes([int(t, 16)])))
    return Pattern(re.compile(b"".join(parts), re.DOTALL), len(tokens))


def scan(buf: bytes, pat: Pattern) -> list[int]:
    return [m.start() for m in pat.regex.finditer(buf)]


def scan_unique(buf: bytes, pat: Pattern, limit: int = 10) -> list[int]:
    """Return matches, stopping after `limit` (enough to prove non-uniqueness)."""
    out = []
    for m in pat.regex.finditer(buf):
        out.append(m.start())
        if len(out) >= limit:
            break
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    path, sig = argv[1], argv[2]
    section = None
    if "--section" in argv:
        section = argv[argv.index("--section") + 1]

    sys.path.insert(0, __file__.rsplit("\\", 1)[0])
    from pe_tools import PEImage

    img = PEImage(path)
    buf = img.section_bytes(section) if section else img.data
    base = img.section_va(section) + img.image_base if section else img.image_base

    pat = compile_pattern(sig)
    hits = scan_unique(buf, pat)
    print(f"matches: {len(hits)}{'+' if len(hits) >= 10 else ''}")
    for h in hits:
        print(f"  va=0x{base + h:X}  file=0x{h:X}")
    if len(hits) != 1:
        print("WARNING: signature is not unique — extend it before patching")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
