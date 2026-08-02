#!/bin/bash
# ProTrader AI - Auto Scan Every 30 Minutes + Push to GitHub
# This script runs infinite loop: scan -> build dashboard -> git push -> sleep 30 min

set -e
cd /home/user

echo "╔══════════════════════════════════════════════════════╗"
echo "║  ProTrader AI - Auto Scanner (30 min interval)     ║"
echo "║  Universe: all_common (6,924) -> currently 5k      ║"
echo "╚══════════════════════════════════════════════════════╝"

# Ensure requirements
pip install -q -r requirements.txt 2>&1 | tail -n 1

# Load config
UNIVERSE=$(python3 -c "import json; print(json.load(open('config.json'))['universes']['active'])" 2>/dev/null || echo "all_common")
WORKERS=$(python3 -c "import json; print(json.load(open('config.json'))['settings']['max_workers'])" 2>/dev/null || echo "20")

while true; do
    TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
    echo ""
    echo "[$TIMESTAMP] Starting full market scan: $UNIVERSE"
    
    # Run scan
    python3 full_market_scanner.py --universe $UNIVERSE --workers $WORKERS 2>&1 | tail -n 20
    
    echo "[$TIMESTAMP] Scan finished, rebuilding dashboard..."
    python3 build_dashboard.py
    
    echo "[$TIMESTAMP] Pushing to GitHub..."
    
    # Git add & commit & push
    git add -A
    git add -f dashboard/*.html 2>/dev/null || true
    git add -f latest_report.json dashboard_data.csv latest_report.csv dashboard_status.json 2>/dev/null || true
    
    if git diff --cached --quiet; then
        echo "No changes to commit"
    else
        COMMIT_MSG="Auto-scan $(date '+%Y-%m-%d %H:%M') - $(cat dashboard_status.json | python3 -c 'import json,sys; print(json.load(sys.stdin).get(\"tickers_analyzed\",\"?\"))' 2>/dev/null) stocks | Universe: $UNIVERSE"
        git commit -m "$COMMIT_MSG" || echo "Commit skip"
        
        # Push using .netrc credentials (no token in URL)
        git push origin main 2>&1 | grep -v "ghp_" | head -n 20
        echo "Push completed"
    fi
    
    echo "[$TIMESTAMP] Sleeping 30 minutes until next scan..."
    echo "Next scan at: $(date -d '+30 minutes' '+%Y-%m-%d %H:%M:%S' 2>/dev/null || echo '30 min later')"
    
    # Sleep 30 minutes (1800 seconds)
    sleep 1800
done
