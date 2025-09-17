from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Dict, List, Optional

import requests


GAMMA_MARKETS_URL = "https://gamma-api.polymarket.com/markets"


def fetch_open_markets(limit: int = 250, max_pages: Optional[int] = None, request_timeout: float = 15.0, backoff_base_seconds: float = 0.5) -> List[Dict]:
    """Fetch all open markets from the Polymarket Gamma API with pagination.

    Uses the `closed=false` query parameter per API docs to only return open markets.
    Paginates over `limit`/`offset` until a page returns fewer than `limit` items
    or `max_pages` (if provided) is reached.

    Args:
        limit: Page size for each API call.
        max_pages: Optional maximum number of pages to fetch. If None, fetch all pages.
        request_timeout: Timeout in seconds for each HTTP request.
        backoff_base_seconds: Base seconds for exponential backoff on transient errors.

    Returns:
        A list of open market objects (as returned by the API).
    """

    if limit <= 0:
        raise ValueError("limit must be > 0")

    session = requests.Session()
    all_markets: List[Dict] = []
    offset = 0
    page_count = 0

    while True:
        if max_pages is not None and page_count >= max_pages:
            break

        params = {
            "limit": limit,
            "offset": offset,
            # API expects a boolean; requests will serialize True/False appropriately,
            # but using explicit string ensures exact 'false' per many backends.
            "closed": "false",
        }

        # Simple retry loop for transient statuses like 429/5xx
        attempts = 0
        max_attempts = 5
        last_error: Optional[Exception] = None
        while attempts < max_attempts:
            try:
                resp = session.get(GAMMA_MARKETS_URL, params=params, timeout=request_timeout)
                if resp.status_code in (429, 500, 502, 503, 504):
                    # Backoff and retry
                    attempts += 1
                    sleep_seconds = backoff_base_seconds * (2 ** (attempts - 1))
                    time.sleep(sleep_seconds)
                    continue
                resp.raise_for_status()
                page: List[Dict] = resp.json()
                break
            except requests.RequestException as exc:  # network or HTTP error
                last_error = exc
                attempts += 1
                sleep_seconds = backoff_base_seconds * (2 ** (attempts - 1))
                time.sleep(sleep_seconds)
        else:
            # Exhausted retries
            assert last_error is not None
            raise RuntimeError(f"Failed to fetch markets after {max_attempts} attempts: {last_error}")

        if not page:
            break

        all_markets.extend(page)

        if len(page) < limit:
            # Last page
            break

        offset += limit
        page_count += 1

    return all_markets


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch all open Polymarket markets using the Gamma API.")
    parser.add_argument("--limit", type=int, default=250, help="Page size per request (default: 250)")
    parser.add_argument("--max-pages", type=int, default=None, help="Optional max pages to fetch (default: all)")
    parser.add_argument("--out", type=str, default=None, help="Optional output file path to write JSON")
    args = parser.parse_args()

    markets = fetch_open_markets(limit=args.limit, max_pages=args.max_pages)
    print(f"Fetched {len(markets)} open markets", file=sys.stderr)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(markets, f, ensure_ascii=False, indent=2)
        print(f"Wrote JSON to {args.out}", file=sys.stderr)
    else:
        # Write full JSON to stdout when no file is specified
        json.dump(markets, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()