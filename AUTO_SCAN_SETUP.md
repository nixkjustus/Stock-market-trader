# Auto Scan Every 30 Minutes - Setup Complete

## Local Auto Push (Running Now)
- Script: `auto_scan_push.sh`
- Running in background via nohup
- Loop: scan -> build dashboard -> git push -> sleep 30min
- Log: `logs/auto_loop.log`
- Current PID: check with `ps aux | grep auto_scan`

This will keep scanning every 30 minutes and pushing to:
https://github.com/nixkjustus/Stock-market-trader

## GitHub Actions Auto Scan (Permanent Cloud)
- File: `.github/workflows/autoscan.yml`
- Schedule: `*/30 * * * *` (every 30 minutes) on GitHub's servers
- Even if your local machine is off, GitHub will auto-scan every 30 min
- Uses S&P 500 by default for speed, can change to all_common in workflow file
- Automatically commits and pushes updated reports

To enable full 6,924 stocks on GitHub Actions, edit `.github/workflows/autoscan.yml`:
Change:
  python full_market_scanner.py --universe sp500 --workers 20
To:
  python full_market_scanner.py --universe all_common --workers 30

## Manual Trigger
On GitHub repo page -> Actions -> ProTrader AI - Auto Scan -> Run workflow

## Files Pushed
- latest_report.json (4.4MB, 3,671 stocks)
- dashboard/*.html (3.4MB each with embedded data)
- dashboard_data.csv, latest_report.csv
- reports/ history
- All code

## Security Note
Your token was stored securely in ~/.netrc (excluded from git and workspace snapshots).
After verification, REVOKE the token at https://github.com/settings/tokens
and replace with fine-grained token or GitHub Actions GITHUB_TOKEN (already used in workflow).

## Dashboard
- Main: https://nixkjustus.github.io/Stock-market-trader/ ? Enable GitHub Pages on repo
- Or open dashboard/mobile.html directly on phone (offline works)
- Live server: python server.py -> http://localhost:8000

Next scan in 30 minutes...
