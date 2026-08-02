#!/bin/bash
echo "Installing dependencies..."
pip install -q -r requirements.txt

echo "Creating folders..."
mkdir -p reports logs dashboard

echo "Running initial scan..."
python main.py --once

echo ""
echo "First scan done. Dashboard file: dashboard/index.html"
echo "To start 30-min auto loop, run: python main.py --loop"
echo "Or keep dashboard open - it auto-refreshes every 30s"

# If --loop arg passed to run.sh, start loop
if [ "$1" == "--loop" ]; then
  python main.py --loop
fi
