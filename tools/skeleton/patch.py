"""Apply / roll back byte patches described by a JSON manifest.

Design rules (see docs/04-safety-net.md):
  * always back up before writing, named by content hash;
  * the manifest records exact before/after bytes;
  * applying twice is a no-op;
  * rollback only touches bytes recorded in the manifest.

Manifest entry (one file):

{
  "file": "target.dll",
  "patches": [
    {
      "name": "describe the intent, not the address",
      "signature": "48 8B 0D ?? ?? ?? ??",
      "offset_from_match": 57,
      "before": "74 69",
      "after": "90 90"
    }
  ]
}

Usage:
    python patch.py apply  <manifest.json>
    python patch.py verify <manifest.json>
    python patch.py revert <manifest.json>
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pe_tools import PEImage          # noqa: E402
from sigscan import compile_pattern   # noqa: E402


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def backup(path: str, backup_dir: str) -> str:
    os.makedirs(backup_dir, exist_ok=True)
    digest = sha256_file(path)[:16]
    dst = os.path.join(backup_dir, f"{digest}.{os.path.basename(path)}")
    if not os.path.exists(dst):
        shutil.copy2(path, dst)
    return dst


def resolve_sites(img: PEImage, patches: list[dict]) -> list[tuple[int, dict]]:
    """Map each patch entry to a file offset, asserting signature uniqueness."""
    sites = []
    for p in patches:
        pat = compile_pattern(p["signature"])
        hits = [m.start() for m in pat.regex.finditer(img.data)]
        if len(hits) != 1:
            raise SystemExit(f"[{p['name']}] signature matches {len(hits)} times; refusing to patch")
        off = hits[0] + int(p.get("offset_from_match", 0))
        sites.append((off, p))
    return sites


def apply(manifest_path: str, revert: bool = False, verify_only: bool = False) -> int:
    here = os.path.dirname(os.path.abspath(manifest_path))
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    target = os.path.join(here, manifest["file"])
    backup_dir = os.path.join(here, "backups")
    img = PEImage(target)
    sites = resolve_sites(img, manifest["patches"])

    changed = 0
    for off, p in sites:
        before = bytes.fromhex(p["before"].replace(" ", ""))
        after = bytes.fromhex(p["after"].replace(" ", ""))
        cur = img.data[off:off + len(before)]
        want = before if revert else after
        if cur == want:
            print(f"  ok    {p['name']} (already {'reverted' if revert else 'applied'})")
            continue
        if verify_only:
            print(f"  DRIFT {p['name']}: expected {want.hex(' ')}, found {cur.hex(' ') if len(cur)==len(want) else 'length mismatch'}")
            changed += 1
            continue
        print(f"  patch {p['name']} @ file 0x{off:X}: {cur.hex(' ')} -> {want.hex(' ')}")
        changed += 1

    if verify_only or changed == 0:
        return 0 if changed == 0 else 1

    bak = backup(target, backup_dir)
    buf = bytearray(img.data)
    for off, p in sites:
        before = bytes.fromhex(p["before"].replace(" ", ""))
        after = bytes.fromhex(p["after"].replace(" ", ""))
        buf[off:off + len(before)] = after if not revert else before
    with open(target, "wb") as f:
        f.write(bytes(buf))
    print(f"backup: {bak}")
    print(f"result sha256: {sha256_file(target)[:16]}")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd, manifest = argv[1], argv[2]
    if cmd == "apply":
        return apply(manifest)
    if cmd == "revert":
        return apply(manifest, revert=True)
    if cmd == "verify":
        return apply(manifest, verify_only=True)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

