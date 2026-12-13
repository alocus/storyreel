# How StoryReel works

This guide explains what happens inside StoryReel, from your idea to the finished video. It's written so you can understand it **and explain it to your class**. No coding knowledge needed. Words in **bold** are in the [glossary](#glossary) at the end.

---

## The 60-second version (to tell your friends)

> "StoryReel is a video studio that runs entirely on my laptop. It uses three AI models, each one good at one thing. A **language model** writes: it turns my idea into a storyline and then a script, split into scenes. A **voice model** reads each scene out loud. An **image model** paints a picture for each scene. Then a program called HyperFrames turns each scene into a little web page with captions and a slow camera move and records it as a video clip. Finally ffmpeg glues all the clips into one video. I can change any scene by typing or by asking the AI, and only that scene gets redone. Nothing goes to the internet: it's all on my Mac."

---

## The pipeline

A **pipeline** is a chain of steps where each step's output is the next step's input, like an assembly line.

```mermaid
flowchart TD
    A["💡 Idea<br/><i>you type it</i>"] -->|"language model"| B["✍️ Storyline<br/>4–8 big parts"]
    B -->|"language model, one part at a time"| C["📜 Script<br/>scenes: narration + picture description"]
    C -->|"voice model"| D["🎙 voice.wav<br/>one per scene"]
    D -->|"speech-to-text listens back"| D2["✔️ check: did it say the right words?"]
    C -->|"image model"| E["🎨 picture.png<br/>one per scene"]
    D --> F["🎬 scene.mp4<br/>HyperFrames"]
    E --> F
    F -->|"ffmpeg joins them"| G["🎞 final.mp4"]
    H["🎵 music (optional)"] --> G
```

You stay in charge at every step: you can retype anything, or ask the language model to change it.

---

## The team: who does what

Think of StoryReel as a small film crew. Each member is a separate program.

| Crew member | Program | What it really is |
|---|---|---|
| 🧑‍💼 **Producer** | **StoryReel** (this repo) | a Python program plus a web page. It keeps track of the project, sends work to the others in the right order, and shows you everything |
| ✍️ **Writer** | **Ollama** running **Qwen 2.5** | a **language model**, a program that has read a huge amount of text and learned to predict what words come next |
| 🎙 **Narrator** | **VoiceStudio** running **OmniVoice** | a **text-to-speech** model: text goes in, a sound wave comes out |
| 👂 **Fact-checker for the voice** | VoiceStudio's **Whisper** | a **speech-to-text** model; it listens to each recording and writes down what it heard |
| 🎨 **Illustrator** | **Draw Things** running e.g. **FLUX.1 schnell** | an **image model** (a diffusion model) that paints a picture from a description |
| 🎬 **Camera operator** | **HyperFrames** | records a web page as a video, one frame at a time |
| ✂️ **Editor** | **ffmpeg** | the classic toolbox for cutting, joining and converting video and sound |

### How does each AI model work? (simple version)

**The writer (language model).** It writes one small piece of a word (a **token**) at a time, each time choosing a likely next piece given everything before it. It has learned patterns from billions of sentences, so its writing sounds natural. But it doesn't *look things up*. That's why it can state wrong facts confidently, and why **you must check facts**. StoryReel asks it for answers in a strict format (**JSON**), so the program can read them reliably.

**The narrator (text-to-speech).** It turns text into a **waveform**: 24,000 numbers per second describing how the air should vibrate. A **seed** number controls the small random choices it makes, so the same seed gives the same reading. "🔁 New take" simply changes the seed.

**The illustrator (diffusion model).** It starts with a picture of pure random noise, like TV static. Step by step it removes noise, steering each step toward your description, until a picture appears. The style text (e.g. "storybook illustration") is added to every description so all the pictures match.

**The listener (speech-to-text).** After each recording, Whisper writes down what it heard. StoryReel compares that with the script letter by letter. If they match less than 85%, the scene is flagged "voice may be misread".

---

## Why everything runs on your laptop

| Good | Trade-off |
|---|---|
| **Private**: your ideas, voice and pictures never leave your Mac | needs a fairly new Mac (Apple Silicon) |
| **Free**: no subscriptions, no accounts | slower than big cloud computers |
| **Works offline**, after installing | models use lots of memory and disk (≈ 20 GB) |
| **You can see and change everything** | the models are smaller than the biggest online ones |

Apple Silicon chips have a strong built-in graphics processor (**GPU**) that shares memory with the main processor. That's what makes running AI models on a laptop possible.

---

## How the programs talk to each other

Each AI app runs a small **server** on your Mac. A server is a program that waits for requests and answers them. Each one listens on its own **port**, like apartment numbers in one building. The building's address is **localhost**, which means "this computer".

```mermaid
flowchart LR
    subgraph mac ["💻 Your Mac (localhost)"]
        browser["🌐 Browser<br/>the studio page"]
        sr["🧑‍💼 StoryReel server<br/>port 8765"]
        ol["✍️ Ollama<br/>port 11434"]
        vs["🎙 VoiceStudio<br/>port 3900"]
        dt["🎨 Draw Things<br/>port 7860"]
        hf["🎬 HyperFrames<br/>(command)"]
        ff["✂️ ffmpeg<br/>(command)"]
        files[("📁 projects/ folder")]
    end
    browser <-->|"HTTP"| sr
    sr <-->|"HTTP + JSON"| ol
    sr <-->|"HTTP"| vs
    sr <-->|"HTTP + JSON"| dt
    sr -->|"runs"| hf
    sr -->|"runs"| ff
    sr <--> files
```

They talk using **HTTP**, the same language your browser uses with websites. The set of requests a program understands is called its **API**. For example, to get a picture StoryReel sends Draw Things:

```json
POST http://localhost:7860/sdapi/v1/txt2img
{ "prompt": "storybook illustration, soft warm light. a honeybee dancing on a honeycomb. storybook illustration, soft warm light",
  "width": 1344, "height": 768, "seed": 1 }
```

and Draw Things answers with the picture, encoded as text.

HyperFrames and ffmpeg aren't servers. They are **command-line programs**: StoryReel runs them like typing a command in Terminal, and waits for them to finish.

---

## What happens when you click "Change" on a scene

```mermaid
sequenceDiagram
    actor You
    participant Page as Studio page
    participant SR as StoryReel server
    participant Q as Job queue
    participant LM as Ollama (writer)
    You->>Page: "make it more dramatic" + Change
    Page->>SR: save your edits, start job "edit_scene"
    SR->>Q: add the job to the line
    Q->>LM: here's the scene, the ones before/after, and the request
    LM-->>Q: the new scene, as JSON
    Q->>SR: save it (and keep the old one for Undo)
    Page->>SR: (every 1.5 s) "any news?"
    SR-->>Page: job done
    Page->>You: shows the new scene
```

### The job queue: one thing at a time

Each AI model needs several gigabytes of memory. If the writer, the narrator and the illustrator all worked at once, a laptop would run out of memory and crawl. So every slow task becomes a **job** and waits in one **queue**, like a line at a counter. The right-hand panel shows the line. Before painting starts, StoryReel even tells the writer to unload its model, to free memory for the illustrator.

### Fingerprints: only redo what changed

For each scene, StoryReel remembers a **fingerprint** of what it used for each step. A fingerprint (a **hash**) is a short code computed from the text, like `3f9a2c1b…`. Change even one letter and the fingerprint is completely different.

| Step | Its fingerprint is made from |
|---|---|
| 🎙 voice | the narration + the voice settings |
| 🎨 picture | the picture description + the style + the seed |
| 🎬 render | the voice fingerprint + the picture fingerprint + the heading |

When you click **Make everything**, each step compares the current fingerprint with the one it saved. Same → skip. Different → redo. So if you fix a typo in scene 7's narration, only scene 7's voice and clip are remade; its picture stays. That's why editing is fast even in a 20-minute video.

---

## How a scene becomes video

This is the cleverest part. StoryReel doesn't draw video directly. It writes **a web page** for each scene, then has HyperFrames *film* that page.

1. **Measure the voice.** voice.wav is 14.2 seconds, so the scene is 0.4 s + 14.2 s + 0.6 s = 15.2 seconds long.
2. **Split the narration into captions** of about 8 words, and give each one a share of the 14.2 seconds based on its length.
3. **Write the page** (`scenes/<id>/build/index.html`): the picture filling the screen, the captions, the heading and the sound. An animation **timeline** (made with a library called **GSAP**) says what moves when:
   - the picture slowly zooms and drifts (a "Ken Burns" effect, named after a documentary maker who used it on still photos)
   - each caption fades in and out on time
   - the scene fades in from black and out to black, so scenes join smoothly
4. **Film it.** HyperFrames opens the page in an invisible Chrome browser. It jumps the timeline to 0.000 s and takes a screenshot, then 0.033 s, 0.067 s… **30 screenshots for every second**, so a 15-second scene is 456 screenshots. ffmpeg then packs them, with the sound, into `scene.mp4` using the **H.264** codec.

Why a web page? Because web pages are great at text, layout and animation, and everyone can learn HTML and CSS. To change how scenes look, change the page (see [CHANGE IT YOURSELF](CHANGE-IT-YOURSELF.md)).

## How the scenes are stitched

All scene clips are made with exactly the same settings (1920×1080, 30 frames per second, same codecs). So ffmpeg can join them **without re-encoding**: it copies the compressed video one clip after another, which takes seconds. Then one more pass:

- mixes in the music (quietly, looped, faded in), and
- evens out the loudness to a standard level (**−16 LUFS**), so the video isn't too quiet or too loud on phones and laptops.

---

## Where your files are

```
storyreel/
└── projects/
    └── the-secret-code-of-bees/
        ├── project.json          ← everything you typed: idea, storyline, scenes, settings
        ├── music.mp3             ← your music (if any)
        ├── final.mp4             ← the finished video
        └── scenes/
            ├── s001/
            │   ├── voice.wav     ← the narrator's recording
            │   ├── picture.png   ← the picture
            │   ├── scene.mp4     ← this scene's clip
            │   ├── poster.jpg    ← a thumbnail
            │   └── build/        ← the web page HyperFrames filmed
            └── s002/ …
```

`project.json` is plain text. Open it in any text editor to see how the project is stored.

**Back up or share a project:** copy its folder. To move it to a friend's StoryReel, put the folder inside their `projects/` folder.

---

## Glossary

| Word | Meaning |
|---|---|
| **AI model** | a big file of numbers learned from examples, plus the program that uses them to make predictions |
| **API** | the list of requests a program accepts from other programs |
| **codec** | a way of compressing video or sound (H.264 for video, AAC for sound) |
| **diffusion model** | an image model that makes pictures by removing noise step by step |
| **fingerprint / hash** | a short code computed from some data; changes completely if the data changes even a little |
| **frame** | one still picture in a video; StoryReel makes 30 per second |
| **GPU** | the graphics chip; AI models run fast on it |
| **HTTP** | the language browsers and servers use to talk |
| **JSON** | a simple text format for data, like `{"title": "Bees", "scenes": 12}` |
| **language model** | an AI model that predicts text, one token at a time |
| **localhost** | "this computer" |
| **LUFS** | a unit for how loud something sounds to people |
| **pipeline** | a chain of steps where each step's output feeds the next |
| **port** | a numbered "door" a server listens on (StoryReel uses 8765) |
| **prompt** | the text you give an AI model to tell it what to make |
| **queue** | a waiting line: first in, first out |
| **render** | to turn a description of a scene into actual video frames |
| **seed** | a number that controls an AI model's random choices; same seed + same input = same result |
| **server** | a program that waits for requests and answers them |
| **speech-to-text** | an AI model that writes down what it hears |
| **text-to-speech** | an AI model that reads text out loud |
| **token** | a piece of a word; language models read and write tokens |
| **waveform** | sound stored as a long list of numbers describing air vibrations |

---

## The licenses

| Part | License | What it means for you |
|---|---|---|
| StoryReel (this repo) | MIT | free to use, change and share |
| HyperFrames | Apache 2.0 | free to use, change and share |
| GSAP (animation library) | GSAP "no charge" license | free to use |
| ffmpeg | LGPL/GPL | free to use |
| Ollama | MIT | free to use |
| Qwen 2.5 (writing model) | Apache 2.0 | free to use |
| VoiceStudio app | AGPL 3.0 | free to use; if you change and share *its* code, share your changes too |
| OmniVoice (voice model) | CC BY-NC | **non-commercial only**: fine for school, not for selling videos |
| Draw Things | free app | check each image model's license on its page |
