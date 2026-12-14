#!/bin/bash
# StoryReel installer for macOS (Apple Silicon: M1, M2, M3, M4…).
# Safe to run again: it skips anything already installed.
# Usage:  ./install.sh

set -u
cd "$(dirname "$0")"
MODEL="${STORYREEL_MODEL:-qwen2.5:7b}"

bold() { printf "\n\033[1m%s\033[0m\n" "$1"; }
ok()   { printf "  \033[32m✓\033[0m %s\n" "$1"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$1"; }
fail() { printf "\n  \033[31m✗ %s\033[0m\n\n" "$1"; exit 1; }

bold "StoryReel installer"
echo "  This takes 15–40 minutes the first time, mostly downloading. Keep the laptop plugged in."

# ---------------------------------------------------------------- 1. the Mac
bold "1/7  Checking this Mac"
[ "$(uname)" = "Darwin" ] || fail "StoryReel runs on macOS only."
[ "$(uname -m)" = "arm64" ] || fail "This Mac has an Intel chip. StoryReel needs Apple Silicon (M1 or newer)."
if ! command -v brew >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/brew ] && ! id -Gn | grep -qw admin; then
  fail "This Mac account isn't an administrator, so it can't install Homebrew. Ask whoever manages this Mac (see docs/INSTALL.md, Step 0)."
fi
MEM_GB=$(( $(sysctl -n hw.memsize) / 1073741824 ))
ok "macOS on Apple Silicon, ${MEM_GB} GB memory"
[ "$MEM_GB" -lt 16 ] && warn "Less than 16 GB memory: things will be slow. In Settings, pick a small writing model (llama3.2)."
FREE_GB=$(df -g . | awk 'NR==2 {print $4}')
[ "$FREE_GB" -lt 30 ] && warn "Only ${FREE_GB} GB of free disk. The apps and models need about 30 GB."

# ---------------------------------------------------------------- 2. Homebrew
bold "2/7  Homebrew (installs the other tools)"
if ! command -v brew >/dev/null 2>&1; then
  [ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)"
fi
if ! command -v brew >/dev/null 2>&1; then
  echo "  Homebrew isn't installed. Installing it now; it will ask for this Mac's password"
  echo "  (you won't see the letters as you type; that's normal)."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || fail "Homebrew didn't install. See docs/TROUBLESHOOTING.md"
  eval "$(/opt/homebrew/bin/brew shellenv)"
  grep -q 'brew shellenv' ~/.zprofile 2>/dev/null || echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
fi
ok "Homebrew $(brew --version | head -1 | awk '{print $2}')"

# ---------------------------------------------------------------- 3. command-line tools
bold "3/7  Python, Node.js and ffmpeg"
for f in python@3.12 node ffmpeg; do
  if brew list --formula "$f" >/dev/null 2>&1; then ok "$f already installed"
  else brew install "$f" || fail "Couldn't install $f"; ok "$f installed"; fi
done
PY="$(brew --prefix python@3.12)/bin/python3.12"

# ---------------------------------------------------------------- 4. the three apps
bold "4/7  The apps: Ollama (writer), VoiceStudio (narrator), Draw Things (illustrator)"
install_app() {  # $1 app name in /Applications, $2 brew cask, $3 website
  if [ -d "/Applications/$1.app" ]; then ok "$1 already installed"; return; fi
  if brew install --cask "$2"; then ok "$1 installed"
  else warn "Couldn't install $1 automatically. Download it from $3 and drag it into Applications."; fi
}
install_app "Ollama" "ollama-app" "https://ollama.com/download"
install_app "Draw Things" "draw-things" "https://drawthings.ai"
if [ ! -d "/Applications/VoiceStudio.app" ]; then
  # VoiceStudio comes from its maker's own Homebrew "tap"; Homebrew asks us to trust it first
  brew tap debpalash/tap >/dev/null 2>&1
  brew trust --cask debpalash/tap/voicestudio >/dev/null 2>&1
fi
install_app "VoiceStudio" "debpalash/tap/voicestudio" "https://github.com/debpalash/voicestudio/releases"

# ---------------------------------------------------------------- 5. Python packages
bold "5/7  StoryReel's Python packages"
[ -d .venv ] || "$PY" -m venv .venv || fail "Couldn't make the Python environment"
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements.txt || fail "Couldn't install the Python packages"
ok "Python packages installed in .venv"

# ---------------------------------------------------------------- 6. HyperFrames
bold "6/7  HyperFrames (turns each scene into video)"
npm install --silent --no-fund --no-audit || fail "npm install failed. See docs/TROUBLESHOOTING.md"
./node_modules/.bin/hyperframes telemetry disable >/dev/null 2>&1
./node_modules/.bin/hyperframes browser ensure >/dev/null 2>&1 || fail "Couldn't download the Chrome that HyperFrames records with. Check Wi-Fi and run ./install.sh again."
ok "HyperFrames installed, with its own Chrome (usage reporting switched off)"
# The subject cut-out for the acted-out animation: built from app/cutout.swift with Apple's free command line
# tools. Optional: without it, acted-out scenes get the simple animation.
if .venv/bin/python -c "import sys; from app import acting; sys.exit(0 if acting.tool() else 1)" 2>/dev/null; then
  ok "Subject cut-out ready (for the acted-out animation)"
else
  warn "Couldn't build the subject cut-out (needs macOS 14 and: xcode-select --install). Acted-out scenes will use the simple animation."
fi

# ---------------------------------------------------------------- 7. the writing model
bold "7/7  The writing model ($MODEL, about 5 GB)"
open -g -a Ollama 2>/dev/null
OLLAMA="$(command -v ollama || echo /Applications/Ollama.app/Contents/Resources/ollama)"
for i in $(seq 1 30); do curl -s localhost:11434/api/tags >/dev/null && break; sleep 2; done
if curl -s localhost:11434/api/tags >/dev/null; then
  "$OLLAMA" pull "$MODEL" && ok "Model $MODEL ready" || warn "Model download failed. Try later: ollama pull $MODEL"
else
  warn "Ollama didn't start. Open the Ollama app, then run: ollama pull $MODEL"
fi

bold "Almost done! Three things to do by hand, once (docs/INSTALL.md walks you through each):"
cat <<'MSG'
  a) Open VoiceStudio. The first time, it downloads its voice model. Wait until it says it's ready.
  b) Open Draw Things. Pick a model in the model menu (FLUX.1 [schnell] is a good, fast choice)
     and let it download.
  c) In Draw Things, turn on the API Server: Settings → API Server → on, HTTP, port 7860.

  Then check everything:   ./check.sh
  And start the studio:    ./start.sh
MSG
