#!/bin/bash
# Check that every part of StoryReel is installed and running.
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo "StoryReel isn't installed yet. Run ./install.sh first."; exit 1; }
exec .venv/bin/python -m app.doctor
