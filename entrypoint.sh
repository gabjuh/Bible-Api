#!/bin/sh
set -e

mkdir -p /app/bibles /app/zips

echo "Extracting Bible ZIP files..."
for zip in /app/zips/*.zip /app/zips/*.ZIP; do
    [ -f "$zip" ] || continue
    echo "  → $zip"
    unzip -n "$zip" -d /app/bibles/ '*.SQLite3' '*.sqlite3' '*.db' 2>/dev/null || true
done
echo "Done extracting."

WORKERS="${WORKERS:-4}"
PORT="${PORT:-7777}"

echo "Starting Bible API on port $PORT with $WORKERS workers..."
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "$PORT" \
    --workers "$WORKERS" \
    --log-level info
