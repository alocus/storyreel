# Troubleshooting

**Always try this first:** run the check, and read what it says.

```bash
cd ~/Documents/storyreel
./check.sh
```

The colored dots at the top right of the studio page show the same thing (green = running). Click them for details.

When a job fails, its message appears in red in the right-hand panel. Find that message below.

---

## Installing

| Problem | Fix |
|---|---|
| `zsh: permission denied: ./install.sh` | Run `chmod +x *.sh` once, then try again. |
| `zsh: command not found: brew` right after Homebrew installed | Close Terminal, open it again, `cd ~/Documents/storyreel`, and run `./install.sh` again. |
| Asks for a password and nothing appears as you type | Normal. Type your Mac login password and press Return. |
| "…can't be opened because Apple cannot check it for malicious software" | Open System Settings → Privacy & Security, scroll down, click **Open Anyway** next to the app's name. |
| "This Mac account isn't an administrator" | Homebrew needs an admin account. Ask whoever manages the Mac, or use another Mac. |
| VoiceStudio: "Cask … is unavailable" or "tap … not trusted" | Run `brew tap debpalash/tap && brew trust --cask debpalash/tap/voicestudio && brew install --cask debpalash/tap/voicestudio` |
| A step shows `!` "Couldn't install … automatically" | Download that app from the website it shows, drag it into Applications, then run `./install.sh` again. |
| `npm install failed` | Check Wi-Fi, then run `./install.sh` again. If it still fails: `rm -rf node_modules` and try again. |
| "This Mac has an Intel chip" | Sorry: the AI models need Apple Silicon (M1 or newer). |

## The writer (Ollama)

| Message | Fix |
|---|---|
| **Can't reach Ollama** | Open the **Ollama** app (look for the llama icon in the menu bar at the top of the screen). |
| **Ollama doesn't have the model 'qwen2.5:7b'** | In Terminal: `ollama pull qwen2.5:7b` |
| **The model's answer wasn't valid JSON** | Just try again. If it keeps happening, pick a bigger model in ⚙ Settings. |
| Writing is very slow (minutes) | Close other apps, especially browsers with many tabs. On 8 GB Macs, use `llama3.2` (see [INSTALL](INSTALL.md#only-8-gb-of-memory)). |
| The script has wrong facts | That's how language models are: they predict likely words, they don't look things up. Fix the facts yourself, or ask: *"Correct this: bees have five eyes, not two."* |

## The narrator (VoiceStudio)

| Message | Fix |
|---|---|
| **Can't reach VoiceStudio** | Open the **VoiceStudio** app and wait until it's ready. |
| **VoiceStudio couldn't record this line** | Open VoiceStudio and check that its voice model has finished downloading. Then try again. |
| **voice may be misread** | Click 🔁 **New take**. If it happens again, reword the line: spell out numbers ("twenty-five" instead of "25") and unusual names the way they sound. |
| The voice changes between scenes | Pick a saved voice in the **Narrator voice** menu instead of a description; saved voices are the most consistent. The same goes for each character. |
| A character's line is read by the narrator, name and all | The name before the colon must match a character in **🗣 Characters** (any upper or lower case). Add them, or fix the spelling, then 🎙 Record the scene again. |
| Recording is very slow | The first recording loads the model (up to a minute); later ones are faster. |

## The illustrator (Draw Things)

| Message | Fix |
|---|---|
| **Can't reach Draw Things** | Open Draw Things → Settings → **All** tab → switch on **API Server** (HTTP, port 7860, 127.0.0.1). Setting the protocol and port isn't enough: the switch itself must be on. Still not working? Quit Draw Things (⌘Q) and reopen it. See [INSTALL step 6](INSTALL.md#step-6--switch-on-draw-things-api-server-1-minute-once). |
| **Draw Things answered with no picture** | Pick a model in Draw Things and make one picture in the app itself to be sure it works. |
| Pictures look wrong or have weird text | Describe the picture more clearly. Don't ask for words or signs. Try 🔁 **New picture**. |
| Pictures take a very long time | Use a faster model in Draw Things (FLUX.1 schnell, or an SDXL "Lightning"/"Turbo" model). In ⚙ Settings, set Steps to 4 for those models. |
| My Mac gets very hot and slow | Normal while painting. Make sure it's plugged in. |

No Draw Things at all? Choose **my own picture** or **no picture (title card)** for each scene.

## Rendering and the final video

| Message | Fix |
|---|---|
| **hyperframes failed** | Run `./check.sh`. If Node.js is too old: `brew upgrade node`. If HyperFrames is missing: `npm install` in the storyreel folder. If its Chrome is missing or broken: `./node_modules/.bin/hyperframes browser ensure --force` |
| **ffmpeg failed** | `brew install ffmpeg` (or `brew reinstall ffmpeg`). |
| The video has no sound | Check the scenes have a 🎙 voice ✓ and your Mac's volume is up. |
| Music is too loud or too quiet | Move the **Music volume** slider on 3 · Video, then build the final video again. |
| Old picture still shows after a change | Reload the page (⌘R). |

## The studio page

| Problem | Fix |
|---|---|
| The browser says "can't connect to localhost:8765" | StoryReel isn't running. In Terminal: `cd ~/Documents/storyreel` then `./start.sh`. |
| `address already in use` when starting | StoryReel is already running in another Terminal window. Use that one, or close it with Control-C. |
| A job is stuck "running" for a very long time | Check the AI app it's waiting for. To restart StoryReel, press Control-C in its Terminal window, then `./start.sh`. Your project is saved. |
| I deleted a scene by mistake | There's no undo for deleting scenes. Next time, copy the project folder (in `projects/`) as a backup before big changes. |

## Still stuck?

1. Run `./check.sh` and take a screenshot.
2. Take a screenshot of the red error in the right-hand panel.
3. Look at the Terminal window where StoryReel is running. The last lines often say what went wrong.
4. Show those to whoever set up StoryReel, or open an issue on the GitHub page.
