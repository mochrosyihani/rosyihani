#!/usr/bin/env python3
"""Check local Markdown links in the repository README and docs folder."""

from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
LINK_RE = re.compile(r"!?(?:\[[^\]]*\])\((<[^>]+>|[^)\s]+)(?:\s+[\"'][^)]*[\"'])?\)")


def local_target(source: Path, destination: str) -> Path | None:
    destination = destination.strip()
    if destination.startswith("<") and destination.endswith(">"):
        destination = destination[1:-1]

    parsed = urlsplit(destination)
    if parsed.scheme or destination.startswith("//") or not parsed.path:
        return None

    path_text = unquote(parsed.path)
    target = Path(path_text)
    if target.is_absolute():
        return ROOT / path_text.lstrip("/")

    return source.parent / target


def main() -> int:
    errors: list[str] = []

    for source in SOURCES:
        if not source.is_file():
            errors.append(f"Missing documentation source: {source.relative_to(ROOT)}")
            continue

        content = source.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(content):
            destination = match.group(1)
            target = local_target(source, destination)
            if target is None:
                continue
            if not target.exists():
                line = content.count("\n", 0, match.start()) + 1
                errors.append(
                    f"{source.relative_to(ROOT)}:{line}: "
                    f"local link target not found: {destination}"
                )

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print(f"Documentation link check passed ({len(SOURCES)} Markdown files scanned).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
