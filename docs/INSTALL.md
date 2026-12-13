# Installing StoryReel

This guide takes you from a plain Mac to a working studio. Do the steps in order. Each one says how long it takes and what you should see.

> **Total time:** about 30–40 minutes. Most of that is waiting for downloads, so keep the laptop plugged in and on Wi-Fi.

---

## Step 0 · Check your Mac (1 minute)

Click the  Apple menu → **About This Mac**.

| You see | What it means |
|---|---|
| **Chip: Apple M1 / M2 / M3 / M4…** | ✅ Good to go |
| **Processor: Intel…** | ❌ StoryReel won't run on this Mac (the AI models need Apple Silicon) |
| **Memory: 16 GB or more** | ✅ Great |
| **Memory: 8 GB** | 🟡 Works, slowly. Use the small writing model (see the end of this guide) |

Your Mac account must be an **administrator**, because the installer adds developer tools. Check in System Settings → Users & Groups: your name should say **Admin**. School-managed Macs often aren't. If yours isn't, ask whoever manages it, or use a home Mac.

Also check free disk space: Apple menu → **System Settings → General → Storage**. You need about **30 GB** free.

---

## Step 1 · Open Terminal (1 minute)

Terminal is the app where you type commands for the Mac.

1. Press **⌘ Command + Space** to open Spotlight.
2. Type **Terminal** and press **Return**.

A window with a blinking cursor opens. That's where you'll paste the commands below.

> **How to run a command:** copy it from this page, click in the Terminal window, paste (⌘V), press **Return**, and wait until the cursor comes back before the next one.

---

## Step 2 · Get the StoryReel folder (2 minutes)

The StoryReel repository is **private**, so the owner has to add your GitHub account first. Ask them, then pick **one** of these ways:

**Way A: download a ZIP (easiest)**

1. Sign in at github.com and open the StoryReel page.
2. Click the green **Code** button → **Download ZIP**.
3. Open your **Downloads** folder and double-click the ZIP to unpack it.
4. Rename the folder from `storyreel-main` to `storyreel` and move it into **Documents**.

**Way B: with git**

```bash
cd ~/Documents
git clone https://github.com/alocus/storyreel.git
```

If the Mac asks to install "command line developer tools", click **Install**, wait, then run the command again. For a private repo, git needs a GitHub *token* instead of your password; if that's confusing, use Way A.

---

## Step 3 · Run the installer (20–30 minutes)

```bash
cd ~/Documents/storyreel
./install.sh
```

The installer runs 7 steps and prints a ✓ after each one:

| Step | What it installs | Why |
|---|---|---|
| 1 | (checks your Mac) | makes sure it can run here |
| 2 | **Homebrew** | the "app store" for developer tools; it installs everything else |
| 3 | **Python, Node.js, ffmpeg** | Python runs StoryReel, Node.js runs HyperFrames, ffmpeg edits video |
| 4 | **Ollama, VoiceStudio, Draw Things** | the three AI apps: writer, narrator and illustrator |
| 5 | StoryReel's Python packages | the libraries StoryReel's code uses |
| 6 | **HyperFrames**, plus its own copy of Chrome | turns each scene into video (it "films" a hidden Chrome window) |
| 7 | the **writing model** (about 5 GB) | the "brain" the writing helper uses |

**Things that might happen:**

- **It asks for your password.** That's Homebrew. Type your Mac login password and press Return. You won't see any dots as you type; that's normal.
- **A window asks "Are you sure you want to open…?"** Click **Open**.
- **A step shows a yellow `!`.** It tells you what to do. Usually: download that one app from the website it names, then run `./install.sh` again. It skips everything that's already done.

---

## Step 4 · Set up VoiceStudio, the narrator (5–10 minutes, once)

1. Open **VoiceStudio** from your Applications folder (or Spotlight: ⌘-Space, type VoiceStudio).
2. The first time, it downloads its voice model. Wait until it says it's ready.
3. Leave it open. You can hide the window; StoryReel talks to it in the background.

**Optional, and fun:** use your own voice! In VoiceStudio, make a new voice profile and record a short sample of yourself reading. It then appears in StoryReel's **Narrator voice** menu. Only clone your own voice, or a voice whose owner said yes.

---

## Step 5 · Set up Draw Things, the illustrator (5–15 minutes, once)

1. Open **Draw Things**.
2. Choose a model from the **model menu** (near the top of the left panel) and let it download. Good choices:
   - **16 GB Mac or more:** **FLUX.1 [schnell]** (8-bit if offered): good pictures in 4 steps.
   - **8 GB Mac, or if FLUX is too slow:** an **SDXL "Lightning" or "Turbo"** model: smaller and faster.
3. Make one test picture in Draw Things itself (type a prompt, press **Generate**) to be sure the model works.

---

## Step 6 · Switch on Draw Things' API Server (1 minute, once)

This lets StoryReel ask Draw Things for pictures.

1. In Draw Things, click **Settings** in the far-left column, then the **All** tab at the top of the settings panel (the API Server isn't on the Basic or Advanced tabs). Scroll down to **API Server**.
2. Switch the **API Server** on. (Not "Server Offload": that's a different setting, for using *another* computer.)
3. Set:
   - **Protocol:** **HTTP** (not gRPC)
   - **Port:** 7860
   - **IP:** **127.0.0.1 (localhost only)**
4. Keep Draw Things open while you use StoryReel.

5. Check it's really running. In Terminal:

   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:7860/
   ```

   `200` means it's running. `000` means it isn't: the switch is off, or the app needs restarting. Quit Draw Things with ⌘Q, reopen it, check the switch is still on and try again.

> Menus move between Draw Things versions (this guide matches version 26.1). What matters is: API Server **on**, **HTTP**, port **7860**, **127.0.0.1**. Then `./check.sh` shows Draw Things ✅.

**No Draw Things? You can still make videos.** Each scene can use **your own picture** (a drawing, a photo) or **no picture** (a colored title card).

---

## Step 7 · Check everything (1 minute)

```bash
cd ~/Documents/storyreel
./check.sh
```

You should see:

```
  ✅  Ollama (writing helper)        Running, model qwen2.5:7b ready.
  ✅  VoiceStudio (narrator)         Running.
  ✅  Draw Things (illustrator)      Running with the API Server on.
  ✅  ffmpeg (video stitcher)        Installed.
  ✅  HyperFrames (scene renderer)   Installed.
  ✅  Node.js (runs HyperFrames)     Version 22.x.

  All set! Start the studio with:  ./start.sh
```

A ❌ line says what to do. Also see [TROUBLESHOOTING](TROUBLESHOOTING.md).

---

## Step 8 · Start the studio

```bash
./start.sh
```

Your browser opens **http://localhost:8765**. The dots at the top right show which apps are running (green = ready).

**Every time after this**, you only need:

```bash
cd ~/Documents/storyreel
./start.sh
```

To stop StoryReel, click the Terminal window and press **Control + C**.

Next: **[Make your first video →](MAKING-A-VIDEO.md)**

---

## Only 8 GB of memory?

Use a smaller writing model:

```bash
ollama pull llama3.2
```

Then in StoryReel, open **⚙ Settings**, choose `llama3.2` as the model, and click **Save**. Its writing is simpler, but it leaves room for the voice and picture models.

## Want better writing? (16 GB or more)

Try a different model, for example `ollama pull gemma3:12b` or `ollama pull qwen3:14b`, then pick it in **⚙ Settings**. Bigger models write better but are slower and use more memory.
