# 🚀 Quick Start Guide

Get up and running in 2 minutes with **API Limits Verifier** - a practical example testing Google.

## Prerequisites

- Python 3.13+ installed
- Internet connection

## Step 1: Install Dependencies

```bash
# Clone or download the project, then:
cd api-limits-verifier

# Option A: Using uv (fastest)
uv sync
source .venv/bin/activate

# Option B: Using pip
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Step 2: Configure Test Target

Edit the `.env` file to point to a test endpoint:

```bash
TARGET_URL=https://www.google.com
TOTAL_REQUESTS=1000
MODE=burst
```

**Note:** We're using Google as a simple example. For production testing, use your own API endpoint.

## Step 3: Run the Load Test

Execute the test in burst mode (all 1000 requests at once):

```bash
python load_test.py --mode burst --requests 1000
```

You'll see output like this:

```
🎯 Target: https://www.google.com
📝 Mode: BURST
------------------------------------------------------------
🚀 Running in BURST mode: sending 1000 requests as fast as possible

  Completed 100/1000 requests...
  Completed 200/1000 requests...
  ...
  Completed 1000/1000 requests...

============================================================
LOAD TEST RESULTS
============================================================
Total requests:      1000
Successful (200):    1000
Throttled (429/503): 0
Failed (other):      0
Total time:          15.42s

✅ No throttling detected (expected after request 1000)
============================================================

📄 Detailed report saved to: load_test_report.json
```

## Step 4: Visualize Results in Dashboard

Launch the interactive dashboard:

```bash
streamlit run dashboard.py
```

Your browser will automatically open at `http://localhost:8501`.

### What You'll See

**Home screen** — upload your JSON report or use the default:

![Dashboard Home](assets/dashboard/home.png)

**Analytics view** — metrics, charts, and interactive table:

![Dashboard Analytics](assets/dashboard/dashboard.png)

The dashboard provides:

1. **Summary Metrics**
   - Success rate: 100%
   - Average response time
   - Requests per second

2. **Visual Charts**
   - Status code distribution (pie chart)
   - Response time timeline (scatter plot)
   - Response time distribution (histogram)

3. **Interactive Table**
   - Filter requests by status code
   - Search through response bodies
   - Click any row to see full response details

## Step 5: Test Your Own Endpoint

Once you've verified everything works with Google, test your actual API:

1. **Update `.env`:**
   ```bash
   TARGET_URL=https://api.yourservice.com/endpoint
   TOTAL_REQUESTS=1001  # Test rate limit at 1000/hour
   MODE=burst
   ```

2. **Run test:**
   ```bash
   python load_test.py
   ```

3. **Check results:**
   - First 1000 requests should succeed (HTTP 200)
   - Request #1001 should be throttled (HTTP 429/503)

## Different Test Modes

### Burst Mode (Default)
All requests at once - verifies hard rate limits:
```bash
python load_test.py --mode burst --requests 1000
```

### Distributed Mode
Spread over 1 hour - simulates real traffic:
```bash
python load_test.py --mode distributed --requests 1000
```

### Rafagas Mode
Bursts with delays - tests burst tolerance:
```bash
python load_test.py --mode rafagas --burst-size 50 --burst-delay 5 --requests 1000
```

## Troubleshooting

### Error: `ModuleNotFoundError`
```bash
pip install -r requirements.txt
```

### Port 8501 already in use
```bash
streamlit run dashboard.py --server.port 8502
```

### Connection timeout to target
- Check your internet connection
- Verify the `TARGET_URL` is accessible: `curl -I https://www.google.com`

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Customize test parameters in `.env`
- Review [CLAUDE.md](CLAUDE.md) for architecture details

---

**Happy Load Testing! 🎯**
