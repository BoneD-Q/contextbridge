#!/usr/bin/env python3
"""Copy user source files into a CBHF package and refresh source-index.json.

Deterministic helper for context-exporter fast path. Does NOT extract knowledge,
redact, or run Validator. User originals are read-only; only package copies are written.

Typical flow:
  scaffold_package.py → ingest_sources.py → Agent fills knowledge/evidence → validate_package.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import re
import shutil
import sys
from pathlib import Path

TEXT_SUFFIXES = {
    ".md",
    ".markdown",
    ".txt",
    ".rst",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".csv",
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cs",
    ".sql",
    ".ini",
    ".cfg",
    ".conf",
    ".xml",
    ".html",
    ".css",
}


def safe_package_name(path: Path) -> str:
    name = path.name
    # Collapse path separators if a weird name slips through
    name = name.replace("\\", "__").replace("/", "__")
    name = re.sub(r"[^\w.\-+=@]+", "_", name, flags=re.UNICODE)
    if not name or name in {".", ".."}:
        name = "source.bin"
    return name


def guess_media_type(path: Path) -> str:
    guessed, _ = mimetypes.guess_type(path.name)
    if guessed:
        return guessed
    if path.suffix.lower() in {".md", ".markdown"}:
        return "text/markdown"
    return "application/octet-stream"


def is_probably_text(path: Path, sample: bytes) -> bool:
    if path.suffix.lower() in TEXT_SUFFIXES:
        return True
    if b"\x00" in sample:
        return False
    try:
        sample.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_index(path: Path) -> dict:
    if not path.is_file():
        return {"sources": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "sources" not in data:
        raise SystemExit(f"invalid source-index.json: {path}")
    if not isinstance(data["sources"], list):
        raise SystemExit(f"sources must be a list: {path}")
    return data


def next_source_id(existing: list[dict], start: int = 1) -> str:
    used = {s.get("source_id") for s in existing if isinstance(s, dict)}
    n = start
    while f"src_{n:03d}" in used:
        n += 1
    return f"src_{n:03d}"


def patch_manifest_sources(manifest: Path, source_ids: list[str]) -> None:
    """Best-effort rewrite of sources_summary in manifest.yaml without full YAML round-trip."""
    if not manifest.is_file():
        return
    text = manifest.read_text(encoding="utf-8")
    # Replace count
    text2, n1 = re.subn(
        r"(sources_summary:\s*\n\s*count:\s*)\d+",
        rf"\g<1>{len(source_ids)}",
        text,
        count=1,
    )
    if n1 == 0:
        return
    # Replace source_ids block (empty or populated)
    block = "  source_ids:\n" + "".join(f"    - {sid}\n" for sid in source_ids)
    if not source_ids:
        block = "  source_ids: []\n"
    text3, n2 = re.subn(
        r"  source_ids:(?:\s*\[\]\s*\n|\n(?:    - .+\n)*)",
        block,
        text2,
        count=1,
    )
    if n2 == 0:
        return
    manifest.write_text(text3, encoding="utf-8")


def ingest(
    package: Path,
    sources: list[Path],
    *,
    language: str,
    received_from: str,
    privacy_null_user_path: bool,
    update_manifest: bool,
) -> list[dict]:
    package = package.resolve()
    if not (package / "manifest.yaml").is_file():
        raise SystemExit(f"not a CBHF package root (missing manifest.yaml): {package}")
    original_dir = package / "source" / "original"
    original_dir.mkdir(parents=True, exist_ok=True)
    index_path = package / "source" / "source-index.json"
    index = load_index(index_path)
    entries: list[dict] = list(index["sources"])

    for src in sources:
        src = src.resolve()
        if not src.is_file():
            raise SystemExit(f"source is not a file: {src}")
        # Refuse writing user original; only copy into package
        dest_name = safe_package_name(src)
        dest = original_dir / dest_name
        # Avoid clobber: uniquify
        if dest.exists():
            stem, suffix = dest.stem, dest.suffix
            k = 2
            while True:
                cand = original_dir / f"{stem}_{k}{suffix}"
                if not cand.exists():
                    dest = cand
                    dest_name = cand.name
                    break
                k += 1

        shutil.copy2(src, dest)
        sample = dest.read_bytes()[:8192]
        readable = is_probably_text(dest, sample)
        sid = next_source_id(entries)
        role = "primary" if not entries else "supporting"
        user_path = None if privacy_null_user_path else str(src).replace("\\", "/")
        entry = {
            "source_id": sid,
            "original_name": src.name,
            "user_path": user_path,
            "package_path": f"source/original/{dest_name}",
            "media_type": guess_media_type(src),
            "language": language,
            "role": role,
            "received_from": received_from,
            "content_transformed": False,
            "transform_reason": "none",
            "readable": readable,
            "notes": "Ingested by ingest_sources.py; user original untouched.",
            "checksum": {
                "alg": "sha256",
                "value": sha256_file(dest),
                "of": "package_copy",
            },
        }
        entries.append(entry)
        print(f"copied {src.name} -> {entry['package_path']} ({sid}, readable={readable})")

    index_path.write_text(
        json.dumps({"sources": entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if update_manifest:
        patch_manifest_sources(
            package / "manifest.yaml",
            [e["source_id"] for e in entries if isinstance(e.get("source_id"), str)],
        )
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_root", type=Path, help="CBHF package root")
    parser.add_argument(
        "--source",
        action="append",
        type=Path,
        required=True,
        help="Source file to copy (repeatable; prefer ≤3 for fast path)",
    )
    parser.add_argument(
        "--language",
        default="und",
        choices=("zh", "en", "mixed", "und"),
        help="language field for new source entries",
    )
    parser.add_argument(
        "--received-from",
        default="workspace",
        choices=("user", "workspace", "other"),
    )
    parser.add_argument(
        "--privacy-null-user-path",
        action="store_true",
        help="Store user_path as null (privacy)",
    )
    parser.add_argument(
        "--no-manifest-update",
        action="store_true",
        help="Do not patch manifest.yaml sources_summary",
    )
    args = parser.parse_args()
    if len(args.source) > 3:
        print(
            "WARNING: more than 3 sources — exporter fast path recommends ≤3.",
            file=sys.stderr,
        )
    try:
        entries = ingest(
            args.package_root,
            args.source,
            language=args.language,
            received_from=args.received_from,
            privacy_null_user_path=args.privacy_null_user_path,
            update_manifest=not args.no_manifest_update,
        )
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"source-index entries: {len(entries)}")
    print("next: Agent fills knowledge/evidence (fast-path caps); then validate_package.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
