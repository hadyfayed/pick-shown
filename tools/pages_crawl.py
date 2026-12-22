#!/usr/bin/env python3
"""Crawl the GitHub Pages tree under a simulated /pick-shown/ subpath.

Mirrors production: Pages serves `docs/` as
https://hadyfayed.github.io/pick-shown/.

This tool:
  1. Copies docs/ into a temp root at <tmp>/pick-shown/
  2. Serves that temp root over HTTP
  3. Crawls every internal href/src from the front door
  4. Asserts HTTP 200, no URL escapes /pick-shown/, images are
     readable PNG/SVG/JPEG (header or non-empty)

Usage:
  python3 tools/pages_crawl.py
  python3 tools/pages_crawl.py --root docs --base-path /pick-shown/
"""
from __future__ import annotations

import argparse
import http.server
import shutil
import socketserver
import struct
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        ad = dict(attrs)
        if tag == "a" and "href" in ad:
            self.refs.append(("href", ad["href"]))
        if tag == "img" and "src" in ad:
            self.refs.append(("src", ad["src"]))
        if tag == "link" and ad.get("rel") == "icon" and "href" in ad:
            self.refs.append(("href", ad["href"]))
        if tag in {"script", "source"} and "src" in ad:
            self.refs.append(("src", ad["src"]))


def is_internal(url: str) -> bool:
    if not url or url.startswith(("#", "mailto:", "javascript:")):
        return False
    if url.startswith(("http://", "https://")):
        return False
    return True


def resolve(base_url: str, ref: str) -> str:
    return urllib.parse.urljoin(base_url, ref)


def png_ok(data: bytes) -> bool:
    return len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n"


def svg_ok(data: bytes) -> bool:
    head = data[:200].lstrip().lower()
    return head.startswith(b"<svg") or b"<svg" in head


def jpeg_ok(data: bytes) -> bool:
    return len(data) >= 2 and data[:2] == b"\xff\xd8"


def crawl(base_path: str, port: int) -> list[str]:
    errors = []
    origin = f"http://127.0.0.1:{port}"
    start = f"{origin}{base_path.rstrip('/')}/"
    allowed_prefix = f"{origin}{base_path.rstrip('/')}/"
    seen = set()
    queue = [start]
    img_urls = []

    while queue:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not url.startswith(allowed_prefix):
            errors.append(f"ESCAPE {url} (from crawl frontier)")
            continue
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                status = resp.status
                data = resp.read()
                ctype = resp.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            errors.append(f"HTTP {e.code} {url}")
            continue
        except Exception as e:  # noqa: BLE001
            errors.append(f"ERR {url}: {e}")
            continue
        if status != 200:
            errors.append(f"HTTP {status} {url}")
            continue
        path = urllib.parse.urlparse(url).path.lower()
        if path.endswith((".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp")):
            img_urls.append((url, data, path))
            continue
        if "html" not in ctype and not path.endswith(".html") and not path.endswith("/"):
            continue
        parser = LinkParser()
        try:
            parser.feed(data.decode("utf-8", errors="ignore"))
        except Exception as e:  # noqa: BLE001
            errors.append(f"PARSE {url}: {e}")
            continue
        for kind, ref in parser.refs:
            if not is_internal(ref):
                # Absolute https://github.com/... is fine; absolute
                # https://hadyfayed.github.io/... outside subpath is not
                # when crawled from pages — skip external hosts.
                if ref.startswith("http"):
                    host = urllib.parse.urlparse(ref).netloc
                    if host.endswith("github.io") and "/pick-shown" not in ref:
                        errors.append(f"ESCAPE abs {ref} via {url}")
                continue
            abs_url = resolve(url, ref)
            # Strip fragment
            abs_url = abs_url.split("#")[0]
            if not abs_url.startswith(allowed_prefix):
                errors.append(f"ESCAPE {abs_url} via {kind} on {url}")
                continue
            if abs_url not in seen:
                queue.append(abs_url)

    for url, data, path in img_urls:
        if path.endswith(".png") and not png_ok(data):
            errors.append(f"BAD_PNG {url}")
        elif path.endswith(".svg") and not svg_ok(data):
            errors.append(f"BAD_SVG {url}")
        elif path.endswith((".jpg", ".jpeg")) and not jpeg_ok(data):
            errors.append(f"BAD_JPEG {url}")
        elif len(data) < 16:
            errors.append(f"EMPTY_ASSET {url}")

    print(f"pages_crawl: visited={len(seen)} images={len(img_urls)} "
          f"errors={len(errors)} base={base_path}")
    for e in errors:
        print(f"FLOOR {e}")
    if not errors:
        print("pages_crawl: ok")
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(ROOT / "docs"),
                    help="Pages source folder (repo docs/)")
    ap.add_argument("--base-path", default="/pick-shown/",
                    help="Simulated GitHub project Pages subpath")
    a = ap.parse_args()
    docs = Path(a.root).resolve()
    if not docs.is_dir():
        print(f"FLOOR docs root missing: {docs}", file=sys.stderr)
        return 1
    if not (docs / "index.html").is_file():
        print(f"FLOOR {docs}/index.html missing", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="pages-crawl-") as td:
        td_path = Path(td)
        mount = td_path / a.base_path.strip("/")
        mount.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(docs, mount)

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(td_path), **kwargs)

            def log_message(self, fmt, *args):  # noqa: A003
                return

        with socketserver.TCPServer(("127.0.0.1", 0), Handler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                errors = crawl(a.base_path, port)
            finally:
                httpd.shutdown()
        return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
