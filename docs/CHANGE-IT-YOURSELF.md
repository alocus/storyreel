# Change it yourself

StoryReel is small on purpose: about 2,000 lines of code you can read in an afternoon. This guide shows where everything is, then gives you projects to try, from 5-minute tweaks to real features.

You need a code editor. **Visual Studio Code** is free: `brew install --cask visual-studio-code`. Then open the folder: `code ~/Documents/storyreel`.

---

## The map

```
storyreel/
├── install.sh · start.sh · check.sh   ← the three commands you run
├── app/                     ← the Python program (the "producer")
│   ├── server.py            ← the web server: every button on the page calls one of its routes
│   ├── jobs.py              ← the job queue: runs slow work one at a time
│   ├── pipeline.py          ← the steps: voice → picture → render → final, and the fingerprints
│   ├── llm.py               ← talks to Ollama; holds all the prompts for the writing helper
│   ├── voice.py             ← talks to VoiceStudio: record, and listen back
│   ├── pictures.py          ← talks to Draw Things
│   ├── scene_html.py        ← writes the web page for one scene (layout, captions, motion)
│   ├── store.py             ← saves and loads projects (project.json)
│   ├── config.py            ← settings and where files live
│   └── doctor.py            ← the ./check.sh checks
├── static/                  ← the studio page in your browser
│   ├── index.html           ← the page's skeleton
│   ├── style.css            ← colors, sizes, layout
│   └── app.js               ← everything the page does (JavaScript)
├── tests/                   ← automatic checks that the code still works
└── projects/                ← your videos (not uploaded to GitHub)
```

```mermaid
flowchart LR
    page["static/app.js<br/>(browser)"] -->|"fetch('/api/...')"| server["app/server.py"]
    server --> jobs["app/jobs.py"]
    jobs --> pipeline["app/pipeline.py"]
    pipeline --> llm["app/llm.py → Ollama"]
    pipeline --> voice["app/voice.py → VoiceStudio"]
    pipeline --> pictures["app/pictures.py → Draw Things"]
    pipeline --> scene["app/scene_html.py → HyperFrames"]
    server --> store["app/store.py → project.json"]
    pipeline --> store
```

## How to try a change

1. Change a file and save it.
2. In the Terminal window running StoryReel, press **Control-C**, then run `./start.sh` again. (For changes in `static/` only, reloading the page with ⌘R is enough.)
3. Run the tests to make sure nothing broke:

   ```bash
   .venv/bin/python -m pytest
   ```

   You want to see `passed` and no `failed`.

**Save your work with git** before experimenting: `git add -A && git commit -m "before my change"`. If you break something, `git checkout .` takes you back.

---

## Warm-up projects (5–15 minutes each)

### 1. Invent a caption style
Open `app/scene_html.py` and find `CAPTIONS = {`. Each entry is a caption style written in CSS. Copy the `"classic"` entry, call it `"neon"`, and change it:
- `color: #39ff14;` for bright green
- `text-shadow: 0 0 20px #39ff14;` for a glow
- `font-family: "Futura";` for a different font

Then add `neon: "Neon glow"` to `CAPTION_NAMES` in `static/app.js`, restart StoryReel, pick it under **Captions**, and render a scene.

### 1b. Invent a video style
In `static/app.js`, `VIDEO_STYLES` lists the video styles: a name, a look (from `LOOKS`) and the camera, captions and change between scenes. Add your own, e.g. a "Spooky" look of `"dark pencil drawing, moonlight, fog, long shadows"` with gentle camera, typewriter captions and fades through black.

### 2. Change the colors of the studio page
Open `static/style.css`. The first lines set the colors (`--bg`, `--accent`, …). Change `--accent: #c8a45c;` to your favorite color and reload the page.

### 3. Make the writer funnier, or more serious
Open `app/llm.py` and find `SYSTEM = """`. That's the instruction the language model gets before every request. Add a line like `Use a playful tone with one light joke per scene.` Then write a new storyline.

### 4. Longer or shorter scenes
In `app/llm.py`, `SCENE_SECONDS = 20` sets how long the writer aims to make each scene. Try 12 for a fast, punchy video.

---

## Bigger projects (an afternoon or more)

### 5. A "title screen" at the start
Add a first scene automatically when the script is written: the video title as a big heading, with no narration. Hint: in `pipeline.py`, `do_script` builds the scene list; `store.new_scene(p, {...})` makes a scene; a scene with empty narration gets 3 seconds of silence.

### 6. Different camera moves
In `scene_html.py`, the picture zooms and drifts sideways (`MOTIONS`), or, with ✏️ simple animation, draws in as an outline and fills with colour (`_animated_js`, outline made by `pictures.outline`). With 🎭 acted-out animation the characters also move: the list of moves, and what the writing helper is told about each, is `MOVES` in `app/acting.py`. Add your own there (e.g. a spin), as GSAP keyframes. Add a setting per scene, `"move": "zoom-in" | "zoom-out" | "pan-left" | "still"`, with a dropdown on the scene card (`static/app.js`, inside `renderScenes`), saved like the other fields (`store.SCENE_FIELDS`). Don't forget: add it to `render_key` in `pipeline.py`, so changing it re-renders the scene.

### 7. Subtitles file
YouTube can show subtitles from an `.srt` file. Write one while building the final video: you know each scene's length (`voice.duration`) and each caption's timing (`scene_html.caption_times`). Add up the scene lengths to get each caption's start time in the final video.

### 8. A vertical version for phones
Make a 1080×1920 version. `config.py` holds `WIDTH, HEIGHT`; `scene_html.py` places things for a wide screen. You'll need different positions for the heading and captions.

### 9. Better AI video
🎞 AI video already works for a scene (see [Styles](STYLES.md), Motion). Ideas to improve it: a longer clip for slow scenes, two clips joined, or a "moves like…" box on the scene card so the prompt says what should move instead of reusing the picture description.

The code: `pictures.animate` (`app/pictures.py`) asks Draw Things for frames (`/sdapi/v1/img2img` with `num_frames`, the picture as `init_images`, the model from Settings) and joins them into `clip.mp4`; `do_animate` (`app/pipeline.py`) decides when; `scene_html.build(..., clip=True)` plays it. Clip length and size are `ANIMATE_FRAMES`, `ANIMATE_FPS`, `ANIMATE_WIDTH`, `ANIMATE_HEIGHT`. Longer or bigger clips take much longer and can run out of memory on a 16 GB Mac.

### 10. Your own idea
What would make your videos better? A "read the whole script aloud" button? Chapters? Sound effects? A quiz at the end? Look at how a similar feature works, copy the pattern, and change it.

---

## How the pieces connect (for bigger changes)

**Adding a button that starts a job:**
1. `app/pipeline.py`: write the function that does the work, e.g. `def do_subtitles(slug, job=None):`
2. `app/jobs.py`: add it to `KINDS` and `LABELS`.
3. `static/app.js`: add a button with `data-act="subtitles"`, and in that tab's click handler, call `job("subtitles")`.

**Adding a field to each scene:**
1. `app/store.py`: add the name to `SCENE_FIELDS`.
2. `static/app.js`: add an input with `data-sid="${s.id}" data-k="yourfield"` in `renderScenes`, and include the field in `save("scenes")`.
3. Use it in `scene_html.py` or `pipeline.py`. If it changes how the scene looks, add it to `render_key`.

**Talking to the AI apps directly** (good for experiments in Terminal):

```bash
# ask the writer something
curl http://localhost:11434/api/generate -d '{"model": "qwen2.5:7b", "prompt": "Write a haiku about bees", "stream": false}'

# have the narrator say something (saves hello.wav)
curl -X POST http://localhost:3900/generate -F "text=Hello from Terminal" -F "language=en" -o hello.wav && afplay hello.wav

# see your voices
curl http://localhost:3900/profiles
```

## Rules the code follows

- **Never run two AI jobs at once.** The queue in `jobs.py` handles this. If you add a job, add it to the queue; don't start a thread of your own.
- **Every step records its fingerprint** (`_mark` in `pipeline.py`), or "Make everything" will redo it every time.
- **The page never writes fingerprints.** `server.py` ignores any `_done` the page sends, so a bug in the page can't mark something done that isn't.
- **Tests guard the tricky parts.** If you change captions, fingerprints or the server, run `pytest`. If you fix a bug, add a test that would have caught it.
