#!/usr/bin/env python3
"""Exa search/contents helper for host use (stdlib only).

Reads the API key from the EXA_API_KEY environment variable only; the
key is never printed, logged, or written anywhere. Talks directly to
https://api.exa.ai with the key in the x-api-key header.

Usage:
  EXA_API_KEY=... python3 exa.py search "query" [--num-results 5]
      [--type lite|auto|deep-lite|deep] [--objective "..."]
      [--category C] [--include-domains a.com,b.com]
      [--exclude-domains a.com] [--start-published-date YYYY-MM-DD]
      [--end-published-date YYYY-MM-DD] [--user-location SA]
      [--text] [--summary] [--max-age-hours N] [--no-highlights]
  EXA_API_KEY=... python3 exa.py contents URL [URL...]
      [--max-characters N] [--highlights] [--query "..."]
      [--max-age-hours N]

Output: the API's JSON response on stdout. Exit 2 if EXA_API_KEY is
unset, 1 on HTTP/transport error (message on stderr, key never shown).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://api.exa.ai"


class ExaError(RuntimeError):
    pass


def post(path, payload, timeout=60):
    key = os.environ.get("EXA_API_KEY", "").strip()
    if not key:
        raise ExaError(
            "EXA_API_KEY is not set. Export it in your shell/profile "
            "(never commit it to the repo): export EXA_API_KEY=..."
        )
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-api-key": key,
            # Honest user-agent: default Python user-agents are refused
            # by Exa's Cloudflare rules before the API sees the request.
            "User-Agent": "esegments-design-kit/1.0 (Exa REST helper)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:800].strip()
        hint = ""
        if e.code in (401, 403):
            hint = " (check EXA_API_KEY is valid and has credits)"
        elif e.code == 429:
            hint = " (rate limit or credits exhausted; do not retry in a loop)"
        raise ExaError(f"{path} returned HTTP {e.code}{hint}: {detail}") from None
    except urllib.error.URLError as e:
        raise ExaError(f"request to {path} did not complete: {e.reason}") from None
    try:
        return json.loads(body)
    except ValueError:
        raise ExaError(f"{path} returned a non-JSON response") from None


def split_csv(values):
    out = []
    for value in values or []:
        out.extend(part.strip() for part in value.split(",") if part.strip())
    return out


def build_search_payload(args):
    contents = {}
    if not args.no_highlights:
        contents["highlights"] = True
    if args.text:
        contents["text"] = True
    if args.summary:
        contents["summary"] = True
    if args.max_age_hours is not None:
        contents["maxAgeHours"] = args.max_age_hours
    payload = {"query": args.query, "numResults": args.num_results, "type": args.type}
    if contents:
        payload["contents"] = contents
    if args.objective:
        payload["objective"] = args.objective
    if args.category:
        payload["category"] = args.category
    if split_csv(args.include_domains):
        payload["includeDomains"] = split_csv(args.include_domains)
    if split_csv(args.exclude_domains):
        payload["excludeDomains"] = split_csv(args.exclude_domains)
    if args.start_published_date:
        payload["startPublishedDate"] = args.start_published_date
    if args.end_published_date:
        payload["endPublishedDate"] = args.end_published_date
    if args.user_location:
        payload["userLocation"] = args.user_location
    return payload


def build_contents_payload(args):
    payload = {"urls": args.urls}
    if args.highlights:
        hl = {}
        if args.query:
            hl["query"] = args.query
        if args.max_characters:
            hl["maxCharacters"] = args.max_characters
        payload["highlights"] = hl or True
    else:
        payload["text"] = (
            {"maxCharacters": args.max_characters} if args.max_characters else True
        )
    if args.max_age_hours is not None:
        payload["maxAgeHours"] = args.max_age_hours
    return payload


def main(argv=None):
    ap = argparse.ArgumentParser(description="Exa search/contents (key from EXA_API_KEY env)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="POST /search")
    s.add_argument("query")
    s.add_argument("--num-results", type=int, default=5)
    s.add_argument("--type", default="lite", choices=["lite", "auto", "deep-lite", "deep"])
    s.add_argument("--objective")
    s.add_argument("--category")
    s.add_argument("--include-domains", action="append")
    s.add_argument("--exclude-domains", action="append")
    s.add_argument("--start-published-date")
    s.add_argument("--end-published-date")
    s.add_argument("--user-location", help="two-letter country code, e.g. SA")
    s.add_argument("--text", action="store_true", help="include full page text")
    s.add_argument("--summary", action="store_true")
    s.add_argument("--max-age-hours", type=float)
    s.add_argument("--no-highlights", action="store_true")

    c = sub.add_parser("contents", help="POST /contents")
    c.add_argument("urls", nargs="+")
    c.add_argument("--max-characters", type=int)
    c.add_argument("--highlights", action="store_true")
    c.add_argument("--query", help="focus highlights on this question")
    c.add_argument("--max-age-hours", type=float, help="0 = live fetch")

    args = ap.parse_args(argv)
    if not os.environ.get("EXA_API_KEY", "").strip():
        print("error: EXA_API_KEY is not set (export it; never commit it)", file=sys.stderr)
        return 2
    try:
        if args.cmd == "search":
            result = post("/search", build_search_payload(args))
        else:
            result = post("/contents", build_contents_payload(args))
    except ExaError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
