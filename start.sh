#!/bin/bash
# Start StoryReel: opens the three helper apps, starts the studio and opens it in your browser.
# Stop it with Control-C in this window.
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo "StoryReel isn't installed yet. Run ./install.sh first."; exit 1; }

for app in Ollama VoiceStudio "Draw Things"; do
  [ -d "/Applications/$app.app" ] && open -g -a "$app"
done

PORT="${STORYREEL_PORT:-8765}"
echo ""
echo "  🎬 StoryReel is starting at http://localhost:$PORT"
echo "     Leave this window open while you work. Press Control-C to stop."
echo ""
(sleep 2 && open "http://localhost:$PORT") &
exec .venv/bin/python -m uvicorn app.server:app --host 127.0.0.1 --port "$PORT" --log-level warning
