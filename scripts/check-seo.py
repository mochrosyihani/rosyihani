#!/usr/bin/env python3
"""Validate the public SEO essentials for the Rosyihani GitHub Pages site.

Uses only Python's standard library; it does not call external services or
attempt to submit URLs to search engines.
"""

from __future__ import annotations

import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://mochrosyihani.github.io/rosyihani/"
SITEMAP_PATH = ROOT / "sitemap.xml"
ROBOTS_PATH = ROOT / "robots.txt"
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class PageParser(HTMLParser):
    """Collect page metadata and JSON-LD without third-party dependencies."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.titles: list[str] = []
        self.descriptions: list[str] = []
        self.canonicals: list[str] = []
        self.h1_count = 0
        self.jsonld_blocks: list[str] = []
        self.local_refs: list[str] = []
        self.anchor_ids: set[str] = set()
        self._in_title = False
        self._in_jsonld = False
        self._title_parts: list[str] = []
        self._jsonld_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()

        if attrs_dict.get("id"):
            self.anchor_ids.add(attrs_dict["id"])
        if tag == "a" and attrs_dict.get("name"):
            self.anchor_ids.add(attrs_dict["name"])
        for attribute in ("href", "src", "poster"):
            if attrs_dict.get(attribute):
                self.local_refs.append(attrs_dict[attribute])

        if tag == "title":
            self._in_title = True
            self._title_parts = []
        elif tag == "meta" and attrs_dict.get("name", "").lower() == "description":
            self.descriptions.append(attrs_dict.get("content", "").strip())
        elif tag == "link" and "canonical" in attrs_dict.get("rel", "").lower().split():
            self.canonicals.append(attrs_dict.get("href", "").strip())
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "script" and attrs_dict.get("type", "").lower() == "application/ld+json":
            self._in_jsonld = True
            self._jsonld_parts = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title" and self._in_title:
            self.titles.append(" ".join("".join(self._title_parts).split()))
            self._in_title = False
        elif tag == "script" and self._in_jsonld:
            self.jsonld_blocks.append("".join(self._jsonld_parts).strip())
            self._in_jsonld = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        if self._in_jsonld:
            self._jsonld_parts.append(data)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def local_file_for_url(url: str, errors: list[str]) -> Path | None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "mochrosyihani.github.io":
        fail(errors, f"Sitemap URL uses an unexpected host or scheme: {url}")
        return None
    if parsed.query or parsed.fragment or not parsed.path.startswith("/rosyihani/"):
        fail(errors, f"Sitemap URL is outside the GitHub Pages project path: {url}")
        return None

    relative = parsed.path.removeprefix("/rosyihani/")
    if not relative:
        relative = "index.html"
    elif relative.endswith("/"):
        relative += "index.html"

    target = (ROOT / relative).resolve()
    if ROOT.resolve() not in target.parents and target != ROOT.resolve():
        fail(errors, f"Sitemap URL resolves outside the repository: {url}")
        return None
    return target


def local_target_for_reference(
    reference: str, source_page: Path, errors: list[str]
) -> tuple[Path | None, str]:
    """Resolve a same-site link or asset to a repository path and fragment."""
    relative_source = source_page.relative_to(ROOT).as_posix()
    source_route = relative_source.removesuffix("index.html")
    base_url = SITE_URL + source_route
    resolved = urljoin(base_url, reference)
    parsed = urlsplit(resolved)

    if parsed.scheme not in {"http", "https"} or parsed.netloc != "mochrosyihani.github.io":
        return None, ""
    if not parsed.path.startswith("/rosyihani/"):
        fail(errors, f"{source_page.relative_to(ROOT)}: local link is outside the project path: {reference}")
        return None, ""

    relative_target = parsed.path.removeprefix("/rosyihani/")
    if not relative_target:
        relative_target = "index.html"
    elif relative_target.endswith("/"):
        relative_target += "index.html"

    target = (ROOT / relative_target).resolve()
    if not target.suffix and target.is_dir():
        target = target / "index.html"
    elif not target.suffix and (target / "index.html").is_file():
        target = target / "index.html"

    if ROOT.resolve() not in target.parents and target != ROOT.resolve():
        fail(errors, f"{source_page.relative_to(ROOT)}: link resolves outside the repository: {reference}")
        return None, ""

    return target, unquote(parsed.fragment)


def main() -> int:
    errors: list[str] = []

    if not SITEMAP_PATH.is_file():
        print("ERROR: sitemap.xml is missing.", file=sys.stderr)
        return 1
    if not ROBOTS_PATH.is_file():
        print("ERROR: robots.txt is missing.", file=sys.stderr)
        return 1

    try:
        sitemap = ET.parse(SITEMAP_PATH).getroot()
    except ET.ParseError as exc:
        print(f"ERROR: sitemap.xml is not valid XML: {exc}", file=sys.stderr)
        return 1

    urls = [
        node.text.strip()
        for node in sitemap.findall("sm:url/sm:loc", SITEMAP_NS)
        if node.text and node.text.strip()
    ]
    if not urls:
        fail(errors, "Sitemap contains no URL entries.")

    duplicates = sorted({url for url in urls if urls.count(url) > 1})
    for url in duplicates:
        fail(errors, f"Duplicate sitemap URL: {url}")

    page_parsers: dict[Path, PageParser] = {}

    for url in urls:
        page_path = local_file_for_url(url, errors)
        if page_path is None:
            continue
        if not page_path.is_file():
            fail(errors, f"Sitemap URL has no matching local HTML file: {url} -> {page_path}")
            continue

        parser = PageParser()
        try:
            source_html = page_path.read_text(encoding="utf-8")
            parser.feed(source_html)
            parser.close()
            page_parsers[page_path.resolve()] = parser
        except (OSError, UnicodeError) as exc:
            fail(errors, f"Could not read {page_path.relative_to(ROOT)}: {exc}")
            continue

        relative_name = page_path.relative_to(ROOT).as_posix()
        title_openings = source_html.lower().count("<title>")
        title_closings = source_html.lower().count("</title>")
        title_text = ""
        if title_openings == 1 and title_closings >= 1:
            title_text = source_html.lower().split("<title>", 1)[1].split("</title>", 1)[0]
        titles = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", title_text)).split())] if title_text else []
        if len(titles) != 1 or not titles[0]:
            fail(errors, f"{relative_name}: expected exactly one non-empty <title>.")
        if len(parser.descriptions) != 1 or not parser.descriptions[0]:
            fail(errors, f"{relative_name}: expected exactly one non-empty meta description.")
        if len(parser.canonicals) != 1 or not parser.canonicals[0]:
            fail(errors, f"{relative_name}: expected exactly one canonical URL.")
        elif parser.canonicals[0] != url:
            fail(errors, f"{relative_name}: canonical does not match sitemap URL ({parser.canonicals[0]}).")
        if parser.h1_count != 1:
            fail(errors, f"{relative_name}: expected exactly one H1, found {parser.h1_count}.")

        for index, block in enumerate(parser.jsonld_blocks, start=1):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                fail(errors, f"{relative_name}: JSON-LD block {index} is invalid JSON ({exc}).")


    parsed_targets: dict[Path, PageParser] = dict(page_parsers)
    for source_path, parser in page_parsers.items():
        for reference in parser.local_refs:
            target, fragment = local_target_for_reference(reference, source_path, errors)
            if target is None:
                continue
            if not target.is_file():
                fail(
                    errors,
                    f"{source_path.relative_to(ROOT)}: local link or asset does not exist: "
                    f"{reference} -> {target.relative_to(ROOT) if ROOT.resolve() in target.parents else target}",
                )
                continue

            if fragment and target.suffix.lower() in {".html", ".htm"}:
                target = target.resolve()
                target_parser = parsed_targets.get(target)
                if target_parser is None:
                    target_parser = PageParser()
                    try:
                        target_parser.feed(target.read_text(encoding="utf-8"))
                        target_parser.close()
                    except (OSError, UnicodeError) as exc:
                        fail(errors, f"Could not inspect linked page {target.relative_to(ROOT)}: {exc}")
                        continue
                    parsed_targets[target] = target_parser

                if fragment not in target_parser.anchor_ids:
                    fail(
                        errors,
                        f"{source_path.relative_to(ROOT)}: fragment '#{fragment}' "
                        f"does not exist in {target.relative_to(ROOT)}.",
                    )

    robots = ROBOTS_PATH.read_text(encoding="utf-8")
    if not re.search(r"(?im)^\s*Sitemap:\s*" + re.escape(SITE_URL + "sitemap.xml") + r"\s*$", robots):
        fail(errors, "robots.txt must reference the canonical sitemap URL.")
    if not re.search(r"(?im)^\s*Allow:\s*/\s*$", robots):
        fail(errors, "robots.txt must include 'Allow: /'.")

    if errors:
        print("SEO health check failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(
        "SEO health check passed: "
        f"{len(urls)} sitemap URLs, local page files, title/description/canonical/H1, "
        "JSON-LD syntax, local links/assets/fragments, and robots.txt."
    )
    print("Note: this check does not measure Google indexing, rankings, or traffic.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
