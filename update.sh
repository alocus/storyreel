#!/bin/bash
# Update StoryReel to the newest version without touching your work.
# Your videos (the projects folder) and your settings (settings.json) are never changed:
# they are backed up first, then only the program files are replaced.
# Usage:  ./update.sh        (stop StoryReel first: Ctrl+C in its Terminal window)

set -eu
cd "$(dirname "$0")"
HERE="$(pwd)"
ZIP_URL="https://github.com/alocus/storyreel/archive/refs/heads/main.zip"

bold() { printf "\n\033[1m%s\033[0m\n" "$1"; }
ok()   { printf "  \033[32m✓\033[0m %s\n" "$1"; }
fail() { printf "\n  \033[31m✗ %s\033[0m\n\n" "$1"; exit 1; }

if pgrep -f "uvicorn app.server" >/dev/null; then
  fail "StoryReel is running. Stop it first (Ctrl+C in its Terminal window), then run ./update.sh again."
fi

# ---------------------------------------------------------------- 1. back up your work
bold "1/3  Backing up your videos and settings"
BACKUP="$HERE/../storyreel-backup-$(date +%Y-%m-%d-%H%M)"
mkdir -p "$BACKUP"
[ -d projects ] && cp -R projects "$BACKUP/"
[ -f settings.json ] && cp settings.json "$BACKUP/"
ok "copied to $(cd "$BACKUP" && pwd)"

# ---------------------------------------------------------------- 2. new program files
bold "2/3  Getting the new version"
if [ -d .git ]; then
  git pull --ff-only || fail "git couldn't update (did you change program files?). Your work is safe in the backup."
  ok "updated with git"
else
  TMP="$(mktemp -d)"
  curl -fsSL "$ZIP_URL" -o "$TMP/storyreel.zip" || fail "Couldn't download the new version. Check the internet connection."
  unzip -q "$TMP/storyreel.zip" -d "$TMP"
  NEW="$(find "$TMP" -mindepth 1 -maxdepth 1 -type d | head -1)"
  [ -f "$NEW/app/server.py" ] || fail "The download didn't look like StoryReel. Nothing was changed."
  # Copy the program over the old one, leaving your projects, settings and installed tools alone.
  rsync -a --exclude "/projects/" --exclude "/settings.json" --exclude "/.venv/" --exclude "/node_modules/" "$NEW/" "$HERE/"
  rm -rf "$TMP"
  ok "new program files copied in"
fi
[ -d projects ] && ok "your projects are still here: $(find projects -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ') of them"

# ---------------------------------------------------------------- 3. install anything new
bold "3/3  Installing anything the new version needs"
./install.sh

bold "Done. Start StoryReel with ./start.sh, then press Cmd + Shift + R in the browser once."
