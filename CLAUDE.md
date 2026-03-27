# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**API Limits Verifier** - Python toolkit for API throttling and rate limiting verification:
- **Python script** (`load_test.py`) - Custom rate limiting verification tool
- **Dashboard** (`dashboard.py`) - Interactive Streamlit visualization for test results

## Quick Start

### Python Load Testing

```bash
# Setup with uv (recommended)
uv sync
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Or setup with pip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configuration (optional - edit .env file)
# Defaults can be customized in .env:
# - TARGET_URL=https://api.example.com/endpoint (customize with your endpoint)
# - TOTAL_REQUESTS=50
# - MODE=burst (optional - burst, distributed, rafagas)
# - BURST_SIZE=100
# - BURST_DELAY=5.0
# - OUTPUT_FILE=load_test_report.json
# - VERIFY_SSL=false

# Run tests (mode is required unless set in .env)
python load_test.py --mode burst              # All requests at once
python load_test.py --mode distributed        # Spread over 1 hour
python load_test.py --mode rafagas            # Bursts with delays

# Custom parameters (override .env defaults)
python load_test.py \
  --url https://api.example.com/endpoint \
  --requests 2000 \
  --mode rafagas \
  --burst-size 50 \
  --burst-delay 3 \
  --output custom_report.json

# Enable SSL verification (disabled by default)
python load_test.py --mode burst --verify-ssl
```

### Dashboard Visualization

Interactive Streamlit dashboard to visualize load test results:

```bash
# Run dashboard (opens in browser automatically)
streamlit run dashboard.py

# Or specify a custom port
streamlit run dashboard.py --server.port 8080
```

**Dashboard Features:**
- Summary metrics (success rate, avg response time, requests/second)
- Status code distribution (pie chart)
- Response time timeline (scatter plot)
- Response time distribution (histogram)
- Interactive request table with filters
- Response body viewer for individual requests

**Usage:**
1. Run a load test: `python load_test.py --mode burst`
2. Launch dashboard: `streamlit run dashboard.py`
3. Upload report or use default `load_test_report.json`

## Architecture

### Python Script (`load_test.py`)

**Purpose**: Verify API rate limiting (e.g., confirm endpoint rejects request #1001 after 1000/hour limit)

**Core Components**:
- `RequestResult`: Individual request tracking (status, timing, error)
- `TestResults`: Aggregated results with throttling detection
- `LoadTester`: Main orchestrator with three execution modes

**Execution Modes**:
| Mode | Behavior | Use Case |
|------|----------|----------|
| `burst` | Concurrent async requests via `asyncio.gather()` | Verify hard rate limits |
| `distributed` | Sequential with 3600/N second delays | Simulate real usage over 1 hour |
| `rafagas` | Batched bursts with configurable delays | Test burst tolerance |

**Throttling Detection**: Captures HTTP 429/503 responses and records `first_throttle_at` request number

**Output**: Console summary + JSON report with per-request details (status, timing, errors)

## Common Workflows

### Verify Rate Limit Works

```bash
# Should succeed: 1000x HTTP 200, then 1x HTTP 429
python load_test.py --mode burst --requests 1001
```

### Test Different Limit

```bash
python load_test.py --mode burst --requests 501
```

### Simulate Real Traffic Pattern

```bash
python load_test.py --mode distributed --requests 1000
```

## Testing Notes

- Python script uses `aiohttp` for async HTTP client
- No automated test suite included (manual verification via output)
- Expected throttling: HTTP 429 (Too Many Requests) or 503 (Service Unavailable)
- Reports default to `load_test_report.json`

### SSL Certificate Verification

**Default behavior**: SSL verification is **disabled** (`--verify-ssl=False`)

**Why**: Load testing focuses on rate limiting behavior, not SSL validation. CloudFront endpoints may use certificates that Python's `aiohttp` cannot verify due to missing issuer certificates in the local certificate store, even though browsers/Postman work fine (they use their own certificate stores).

**When to enable**: Use `--verify-ssl` flag only if:
- Testing production endpoints where SSL validation is critical
- You've confirmed certificates are properly installed (`pip install --upgrade certifi`)
- You need to verify SSL handshake performance

**Troubleshooting**: If you get `SSLCertVerificationError: certificate verify failed`:
1. Try without `--verify-ssl` flag (recommended for load testing)
2. Or update certificates: `pip install --upgrade certifi`
3. On macOS: run `/Applications/Python\ 3.*/Install\ Certificates.command`

## Dependencies

All dependencies are managed via `pyproject.toml` and can be installed using `uv` or `pip`:

- `aiohttp>=3.13.3` - Async HTTP client for load testing
- `streamlit>=1.55.0` - Dashboard web framework
- `pandas>=2.3.3` - Data manipulation for dashboard
- `plotly>=6.6.0` - Interactive charts for dashboard
- `python-dotenv>=1.2.2` - Environment variables management (.env support)
