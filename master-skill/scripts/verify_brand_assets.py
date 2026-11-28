#!/usr/bin/env python3
"""Verify staged SparkEdge brand assets against Dropbox content hashes.

Dropbox content_hash is SHA-256 over the concatenated SHA-256 digests of
4 MiB blocks (not a plain SHA-256 of the whole file). This tool is offline
and never modifies source assets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BLOCK_SIZE = 4 * 1024 * 1024
HASH_RE = re.compile(r"^[0-9a-f]{64}$")


def dropbox_content_hash(path: Path) -> str:
    """Calculate Dropbox's block-based content hash for a local file."""
    block_digests = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            block = handle.read(BLOCK_SIZE)
            if not block:
                break
            block_digests.update(hashlib.sha256(block).digest())
    return block_digests.hexdigest()


def _safe_asset_path(root: Path, relative: str) -> Path:
    candidate_rel = Path(relative)
    if candidate_rel.is_absolute() or not relative or any(part == ".." for part in candidate_rel.parts):
        raise ValueError(f"Asset path must be a non-empty relative path inside the branding root: {relative!r}")
    resolved_root = root.resolve()
    resolved = (resolved_root / candidate_rel).resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        raise ValueError(f"Asset path escapes branding root: {relative!r}")
    return resolved


def verify_assets(manifest_path: Path, branding_root: Path) -> dict:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("assets"), list):
        raise ValueError("Brand asset manifest must be an object containing an assets list")

    results = []
    for index, asset in enumerate(manifest["assets"]):
        if not isinstance(asset, dict):
            raise ValueError(f"Asset entry {index} must be an object")
        relative = str(asset.get("file", ""))
        expected_size = asset.get("expected_size")
        expected_hash = str(asset.get("dropbox_content_hash", "")).lower()
        if not isinstance(expected_size, int) or expected_size < 0:
            raise ValueError(f"Asset entry {index} has an invalid expected_size")
        if not HASH_RE.fullmatch(expected_hash):
            raise ValueError(f"Asset entry {index} has an invalid Dropbox content hash")
        path = _safe_asset_path(branding_root, relative)
        item = {
            "file": relative,
            "role": asset.get("role", "unclassified"),
            "enabled": bool(asset.get("enabled", False)),
            "expected_size": expected_size,
            "expected_content_hash": expected_hash,
        }
        if not path.is_file():
            item.update({"status": "MISSING", "actual_size": None, "actual_content_hash": None})
        else:
            actual_size = path.stat().st_size
            actual_hash = dropbox_content_hash(path)
            if actual_size != expected_size:
                status = "SIZE_MISMATCH"
            elif actual_hash != expected_hash:
                status = "HASH_MISMATCH"
            else:
                status = "VERIFIED"
            item.update({"status": status, "actual_size": actual_size, "actual_content_hash": actual_hash})
        results.append(item)

    counts = {name: sum(1 for item in results if item["status"] == name)
              for name in ("VERIFIED", "MISSING", "SIZE_MISMATCH", "HASH_MISMATCH")}
    return {
        "status": (
            "mismatch" if counts["SIZE_MISMATCH"] or counts["HASH_MISMATCH"]
            else "incomplete" if counts["MISSING"]
            else "ok"
        ),
        "branding_root": str(Path(branding_root)),
        "counts": counts,
        "assets": results,
        "note": "A VERIFIED hash confirms byte identity only; it does not approve an animation's creative role.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="Project-local branding folder containing the staged assets")
    parser.add_argument(
        "--manifest",
        default=str(Path(__file__).resolve().parents[1] / "brand_assets_manifest.example.json"),
        help="Dropbox-hash manifest JSON",
    )
    parser.add_argument("--strict", action="store_true", help="Return failure when any asset is missing")
    args = parser.parse_args()

    try:
        report = verify_assets(Path(args.manifest), Path(args.root))
    except Exception as exc:
        print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] == "mismatch":
        return 1
    if args.strict and report["counts"]["MISSING"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
