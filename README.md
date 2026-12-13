# 🎬 StoryReel

**Make a narrated video from an idea, on your own Mac, with no internet services and no accounts.**

You type an idea, like *"how bees tell each other where the flowers are"*. StoryReel helps you turn it into a finished video:

1. **A writing helper** (an AI language model) drafts a storyline, then a script split into scenes.
2. **A narrator** (an AI voice) reads each scene out loud.
3. **An illustrator** (an AI image model) paints a picture for each scene, or you use your own pictures.
4. **A video maker** turns each scene into a short clip with captions and a slow camera move, then **stitches** the clips into one video.

You can change anything along the way: retype a sentence, or tell the helper *"make this scene funnier"*. Only the scenes you change are redone.

Everything runs **on your laptop**. Your ideas, voice and pictures never leave it.

![The Scenes page](docs/images/scenes.png)

---

## How it works, in one picture

```mermaid
flowchart LR
    idea["💡 Your idea"] --> story["✍️ Storyline<br/>(the big parts)"]
    story --> script["📜 Script<br/>(scenes)"]
    script --> voice["🎙 Voice<br/>for each scene"]
    script --> pic["🎨 Picture<br/>for each scene"]
    voice --> clip["🎬 Scene clip<br/>(captions + motion)"]
    pic --> clip
    clip --> final["🎞 Final video"]

    you(("🧑 You")) -. "edit any step<br/>by typing or asking" .-> story
    you -.-> script
    you -.-> pic
```

| Step | Tool that does it | Runs where |
|---|---|---|
| ✍️ Writing | **Ollama**, running a language model (Qwen 2.5, 7B) | your Mac |
| 🎙 Voice | **VoiceStudio** (voice model: OmniVoice) | your Mac |
| 🎨 Pictures | **Draw Things** (image model: e.g. FLUX.1 schnell) | your Mac |
| 🎬 Scene clips | **HyperFrames**: writes each scene as a web page, then records it into video | your Mac |
| 🧵 Stitching | **ffmpeg**: the classic video toolbox | your Mac |
| 🖥 The studio page | **StoryReel** (this repo): Python + a web page | your Mac |

Want the full explanation, good enough to present in class? Read **[How it works](docs/HOW-IT-WORKS.md)**.

---

## What you need

- A Mac account that is an **administrator** (school-managed Macs often aren't: ask whoever manages it).
- A Mac with an **Apple Silicon** chip (M1, M2, M3, M4 or newer). Check under  → About This Mac → Chip.
- **16 GB of memory** is best. 8 GB works with a smaller writing model, slowly.
- About **30 GB of free disk space** for the apps and AI models.
- Internet **only while installing**. After that, everything works offline.

## Install (about 30 minutes, mostly waiting for downloads)

1. **Get the folder.** This repo is private, so ask the owner to add your GitHub account. Then on the GitHub page click **Code → Download ZIP**, unzip it, rename the folder to `storyreel` and move it into **Documents**.
2. **Run the installer.** Open the **Terminal** app (press ⌘-Space, type `Terminal`, press Return) and paste:

   ```bash
   cd ~/Documents/storyreel
   ./install.sh
   ```

Then do three things by hand, once: open VoiceStudio, pick a model in Draw Things, and switch on Draw Things' API Server.
**[The install guide](docs/INSTALL.md)** walks through every step, including what to do if something goes wrong.

## Start it

```bash
cd ~/Documents/storyreel
./start.sh
```

Your browser opens the studio at **http://localhost:8765**. Leave the Terminal window open while you work.

## Make your first video

Follow **[Making a video](docs/MAKING-A-VIDEO.md)**. It's a walkthrough of a 3-minute video with tips for writing good prompts.

## All the guides

| Guide | Read it when |
|---|---|
| [INSTALL](docs/INSTALL.md) | setting up a Mac for the first time |
| [MAKING A VIDEO](docs/MAKING-A-VIDEO.md) | making your first video |
| [STYLES](docs/STYLES.md) | you want stick figures, cartoons, an old-film look, a different narrator or tone |
| [HOW IT WORKS](docs/HOW-IT-WORKS.md) | you want to understand it, or explain it to your class |
| [TROUBLESHOOTING](docs/TROUBLESHOOTING.md) | something isn't working |
| [CHANGE IT YOURSELF](docs/CHANGE-IT-YOURSELF.md) | you want to change the code and build your own features |

## Be a good creator

- **Check the facts.** The writing helper sounds confident even when it's wrong. Check every fact in your script against a real source before you hand it in.
- **Say AI helped.** Tell your teacher which parts AI drafted, voiced or drew.
- **Only clone your own voice,** or a voice whose owner said yes.
- **Use music you're allowed to use:** your own, or free music like the YouTube Audio Library.
- The voice model's license allows **non-commercial use only**. School projects are fine; selling the videos is not.

## License

StoryReel's own code is MIT licensed (see [LICENSE](LICENSE)). The tools it uses have their own licenses. [How it works](docs/HOW-IT-WORKS.md#the-licenses) lists them.
