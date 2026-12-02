#!/usr/bin/env python3
"""Install ContextBridge skills into host discovery directories.

Canonical skill bodies live under repo-root ``skills/``. This script creates
directory links (symlink, or Windows junction) so common Agent Skills hosts
can auto-discover them:

  .agents/skills/<name>   — cross-host convention (Cursor, Codex, OpenCode, …)
  .claude/skills/<name>   — Claude Code
  .cursor/skills/<name>   — Cursor project skills

Idempotent: existing correct links are left alone; wrong targets are replaced.
Does not copy skill files (avoids forking SKILL.md).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

SKILL_NAMES = (
    "context-exporter",
    "context-validator",
    "context-importer",
)

DISCOVERY_ROOTS = (
    Path(".agents") / "skills",
    Path(".claude") / "skills",
    Path(".cursor") / "skills",
)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def link_exists_to(link: Path, target: Path) -> bool:
    if not link.exists() and not link.is_symlink():
        return False
    try:
        return link.resolve() == target.resolve()
    except OSError:
        return False


def remove_link(link: Path, *, force: bool = False) -> None:
    if link.is_symlink() or link.is_file():
        link.unlink()
        return
    if link.is_dir():
        # Windows junction often reports as directory, not symlink.
        try:
            link.rmdir()
            return
        except OSError:
            pass
        if not force:
            raise RuntimeError(
                f"refusing to remove non-empty directory (not a link): {link} "
                f"(re-run with --force to rename aside and replace with a link)"
            )
        # --force: rename real skill-shaped dirs aside; never shutil.rmtree user trees.
        from datetime import datetime, timezone

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = link.with_name(f"{link.name}.bak-{stamp}")
        if backup.exists():
            raise RuntimeError(f"backup path already exists: {backup}")
        link.rename(backup)
        print(f"moved    {link} -> {backup}")
        return


def create_dir_link(link: Path, target: Path, *, force: bool = False) -> str:
    """Create link at ``link`` pointing to ``target``. Returns method used."""
    link.parent.mkdir(parents=True, exist_ok=True)
    if link_exists_to(link, target):
        return "ok"
    if link.exists() or link.is_symlink():
        remove_link(link, force=force)

    # Prefer relative target for portability when using symlink.
    try:
        rel = os.path.relpath(target, start=link.parent)
    except ValueError:
        rel = str(target)

    try:
        os.symlink(rel, link, target_is_directory=True)
        return "symlink"
    except OSError:
        pass

    if os.name == "nt":
        # Directory junction does not require admin / Developer Mode.
        import _winapi  # type: ignore[import-not-found]

        _winapi.CreateJunction(str(target), str(link))
        return "junction"

    # Last resort: absolute symlink retry
    os.symlink(str(target), link, target_is_directory=True)
    return "symlink-abs"


def install(
    discovery_roots: list[Path],
    *,
    dest_root: Path,
    dry_run: bool,
    force: bool,
) -> int:
    """Link canonical skills into ``dest_root / <discovery> / <name>``."""
    canonical = repo_root()
    dest_root = dest_root.resolve()
    errors = 0
    for name in SKILL_NAMES:
        src = canonical / "skills" / name
        if not (src / "SKILL.md").is_file():
            print(f"ERROR missing canonical skill: {src / 'SKILL.md'}", file=sys.stderr)
            errors += 1
            continue
        for disc in discovery_roots:
            link = dest_root / disc / name
            if dry_run:
                print(f"DRY-RUN would link {link} -> {src}")
                continue
            try:
                method = create_dir_link(link, src, force=force)
                rel_disc = disc.as_posix()
                print(f"{method:10} {dest_root.as_posix()}/{rel_disc}/{name} -> {src}")
            except OSError as exc:
                print(f"ERROR {link}: {exc}", file=sys.stderr)
                errors += 1
            except RuntimeError as exc:
                print(f"ERROR {exc}", file=sys.stderr)
                errors += 1
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned links without creating them",
    )
    parser.add_argument(
        "--agents-only",
        action="store_true",
        help="Only install under .agents/skills",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=None,
        help=(
            "Install discovery links into another project root "
            "(default: this ContextBridge repo). Canonical skill bodies stay here."
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "If a discovery path is a non-empty real directory, rename it to "
            "<name>.bak-<utc> and replace with a link (never deletes)."
        ),
    )
    args = parser.parse_args()
    discovery = [Path(".agents") / "skills"] if args.agents_only else list(DISCOVERY_ROOTS)
    dest = args.dest.resolve() if args.dest is not None else repo_root()
    errors = install(
        discovery, dest_root=dest, dry_run=args.dry_run, force=args.force
    )
    if errors:
        print(f"Finished with {errors} error(s).", file=sys.stderr)
        return 1
    print(
        "Install complete. Canonical skills remain under "
        f"{repo_root() / 'skills'}; discovery dirs are mirrors only."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
