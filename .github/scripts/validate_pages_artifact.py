#!/usr/bin/env python3
"""Fail closed when the GitHub Pages HTML points at missing local assets."""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class References(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.scripts: list[str] = []
        self.stylesheets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): value or "" for key, value in attrs}
        if tag.lower() == "script" and values.get("src"):
            self.scripts.append(values["src"])
            self.links.append(("script", values["src"]))
        elif tag.lower() == "link" and values.get("href"):
            href = values["href"]
            rel = set(values.get("rel", "").lower().split())
            self.links.append(("link", href))
            if "stylesheet" in rel:
                self.stylesheets.append(href)


def local_path(root: Path, base: Path, url: str) -> Path | None:
    parsed = urlsplit(url.strip())
    if not parsed.path or parsed.scheme or parsed.netloc or parsed.path.startswith("//"):
        return None
    raw = unquote(parsed.path)
    candidate = (root / raw.lstrip("/")) if raw.startswith("/") else (base / raw)
    resolved = candidate.resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError(f"asset escapes artifact root: {url}")
    return resolved


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "site/dist").resolve()
    html = root / "index.html"
    if not html.is_file() or html.stat().st_size == 0:
        raise SystemExit(f"missing/empty entry point: {html}")

    parser = References()
    parser.feed(html.read_text(encoding="utf-8"))
    if not parser.scripts or not parser.stylesheets:
        raise SystemExit("entry point must reference at least one script and stylesheet")

    missing: list[str] = []
    checked: list[Path] = []
    for kind, url in parser.links:
        path = local_path(root, root, url)
        if path is None:
            continue
        if not path.is_file() or path.stat().st_size == 0:
            missing.append(f"{kind}: {url}")
        else:
            checked.append(path)

    # Check local url(...) resources in each stylesheet too (fonts/images included).
    for css_url in parser.stylesheets:
        css_path = local_path(root, root, css_url)
        if css_path is None or not css_path.is_file():
            continue
        css = css_path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"url\(\s*(['\"]?)(.*?)\1\s*\)", css, re.IGNORECASE):
            url = match.group(2).strip()
            if not url or url.startswith("#"):
                continue
            path = local_path(root, css_path.parent, url)
            if path is not None and (not path.is_file() or path.stat().st_size == 0):
                missing.append(f"css url: {url} (from {css_path.name})")

    required = root / "skull-kill.png"
    if not required.is_file() or required.stat().st_size == 0:
        missing.append("required overlay: skull-kill.png")

    if missing:
        print("Missing/empty local assets:", file=sys.stderr)
        for item in sorted(set(missing)):
            print(f" - {item}", file=sys.stderr)
        return 1

    print(f"OK: {len(set(checked))} HTML assets and local stylesheet URLs exist under {root}")
    print("Scripts: " + ", ".join(parser.scripts))
    print("Stylesheets: " + ", ".join(parser.stylesheets))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
