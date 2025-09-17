## Polymarket Analysis

Scripts and utilities to fetch and analyze Polymarket market data using the Gamma API.

### Prerequisites

- Python 3.11+
- `uv` for dependency management

### Setup

Install dependencies with uv:

```bash
uv sync
```

Activate the environment (optional if your shell auto-activates):

```bash
source .venv/bin/activate
```

### Fetch open markets

This repository includes a script that fetches all open markets (i.e., `closed=false`) from the Polymarket Gamma API with pagination.

```bash
uv run python get_data.py --limit 250 --out markets_open.json
```

Flags:

- `--limit`: page size per request (default: 250)
- `--max-pages`: optionally cap number of pages fetched
- `--out`: write results to a JSON file; omit to print JSON to stdout

The script uses the `GET /markets` endpoint with the `closed` query parameter set to `false`. See the official docs for details: [List markets](https://docs.polymarket.com/api-reference/markets/list-markets).

### Notes

- The script includes simple retries with exponential backoff for transient HTTP errors (429/5xx).
- Returned objects are passed through as-is from the API.

