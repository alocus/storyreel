# Making a video

This walks you through a whole video, from idea to MP4 file. Allow about an hour for your first 3-minute video; after that it goes faster.

Start the studio first (`./start.sh` in the storyreel folder). The page has three steps across the top, **1 · Story**, **2 · Scenes** and **3 · Video**, plus a panel on the right called **What the studio is doing**. Anything slow (writing, recording, painting, rendering) shows up there, one job at a time.

---

## 1 · Start a project

![Home page](images/home.png)

Fill in:

- **Title**: a working title. The helper may suggest a better one.
- **Your idea**: the most important box. Say *what* the video is about, *who* it's for and *what they should learn or feel*. More detail gives a better storyline.
- **Who will watch it?** e.g. "my 10th-grade biology class".
- **How long?** in minutes. 2–5 is a good start; up to 30 works.
- **Language** the narrator speaks.

> **A weak idea:** "bees"
> **A strong idea:** "A video for my biology class about the waggle dance: how a honeybee tells her sisters where flowers are, how far, and in which direction, and how scientist Karl von Frisch figured it out. Make it feel like solving a mystery."

Click **Create project**.

---

## 2 · The storyline

![Story page](images/story.png)

Click **✍️ Write the storyline**. After a minute or so you get:

- **one sentence** saying what the video is about, and
- **4–8 parts** (the big steps of the story), each with a short summary.

Now make it yours:

- **Type** straight into any box. Changes save automatically.
- **↑** moves a part up, **✕** removes it, **+ Add a part** adds one.
- **Ask the helper**: type a request in the box under the parts, like
  - *"start with a surprising question"*
  - *"add a part about why this matters today"*
  - *"make it funnier"*

When you're happy, click **✍️ Write the script from this storyline**. The helper writes each part as a few **scenes**. That takes a few minutes, and you can watch the progress on the right.

---

## 3 · The scenes

![Scenes page](images/scenes.png)

A scene is one short moment of the video, usually 10–25 seconds. Each has:

| Box | What it's for | Tips |
|---|---|---|
| **Title** | a name, only for you | |
| **🎙 Narration** | exactly what the narrator says | Read it out loud yourself. Short sentences sound best. The counter shows about how many seconds it takes. |
| **🎨 Picture** | a description of the image | Say *who/what*, *where*, *lighting*, *camera angle*. Never ask for words or signs: image models are bad at text. |
| **🔤 On-screen heading** | big text over the picture (optional) | Use it for a new chapter, a key number, or a question. Keep it to a few words. |

### Change a scene by asking

Type into **✍️ Change this scene with words** and click **Change**:

- *"explain it more simply"*
- *"make it more dramatic"*
- *"show it at night, from above"*
- *"shorter, and end with a question"*

Didn't like the result? **↶ Undo** brings the scene back.

### Choose the narrator and the style (top of the page)

- **🎙 The narrator**: pick a saved voice, pick a ready-made narrator, or describe one, e.g. `male, middle-aged, low pitch, british accent`. Click **▶ Hear this voice** to try it.
- **🗣 Characters**: other voices for people in the story. **+ Add a character**, name them and pick a voice; then a narration line that starts with their name, like `Casey: Look out!`, is spoken in their voice. See [Styles](STYLES.md#-characters-more-than-one-voice).
- **🎬 Video style**: one click sets the whole feel, e.g. **Stick figures**, **Cartoon**, **Classic documentary**, **Old classic**. Then adjust the captions and change between scenes.
- **Mixing looks**: each scene card has a **Look:** row. Leave it on "same as the video", or pick a different look for just that scene, then 🎨 Paint it. See [Styles](STYLES.md).
- **🎞 Motion**: how the pictures move. 📷 *Camera moves* (like a documentary), ✏️ *Simple animation* (like the Golden Lion video: the picture draws itself in ink, then fills with colour), 🎭 *Acted-out animation* (the same, and then the characters in the picture move on the narrator's words; try the **Golden Lion** video style) or 🎞 *AI video* (a video model makes the picture itself move; slow, so use it on one or two scenes via the scene's **Motion:** row). See [Styles](STYLES.md).
- **🎨 The look of the pictures**: the words added to every picture, so the whole video looks like one piece.

**[The Styles guide](STYLES.md)** explains every choice, how to write your own look, and which words the narrator understands. Try a new style on one scene before painting them all.

### Make the pieces

Each scene has buttons:

| Button | Does |
|---|---|
| 🎙 **Record** | the narrator reads this scene |
| 🔁 **New take** | the same words read again, a little differently |
| 🎨 **Paint** | the illustrator paints this scene's picture |
| 🔁 **New picture** | the same description, a different picture |
| 🎬 **Render scene** | builds this scene's video clip (it records and paints first if needed) |

Or click **⚡ Make everything** at the top: it does every scene that isn't done yet, then builds the final video.

The little labels under each title tell you what's done:

- **voice ✓ / picture ✓ / render ✓**: done and up to date
- **to do**: not made yet, or you changed something since it was made
- **voice may be misread**: after recording, the studio listens back to the take. If what it heard doesn't match the script, use 🔁 **New take** or reword the line. (Hover over the label to see what it heard.)

### Your own pictures

Under **Picture comes from**, choose:

- **the illustrator**: Draw Things paints it.
- **my own picture**: pick a PNG or JPEG file (a drawing you scanned, a photo you took). Wide pictures (16:9) fit best.
- **no picture (title card)**: a colored background with the scene title. Good for chapter openings.

---

## 4 · The final video

![Video page](images/video.png)

On **3 · Video**:

1. **Background music** (optional): choose an MP3. It plays quietly under the voice and loops if it's short. Only use music you're allowed to use.
2. Click **🎞 Build the final video**. Any scene that isn't rendered yet gets rendered first.
3. Watch it right there, then click **⬇ Download the video**.

The file is also saved at `storyreel/projects/<your project>/final.mp4`.

---

## How long things take (16 GB MacBook)

| Job | About |
|---|---|
| Storyline | 30 s – 1 min |
| Script (3-minute video) | 2–4 min |
| Recording one scene | 5–40 s |
| Painting one picture | about 80 s with FLUX.1 schnell on a 16 GB Mac (faster with SDXL Lightning/Turbo) |
| Rendering one scene | 10–30 s |
| Final stitch | 10–30 s |

A first 3-minute video takes about 15–30 minutes of machine time. After you change one scene, only that scene is redone.

---

## Tips for a great video

1. **Hook first.** The first 10 seconds decide if people keep watching. Start with a question or a surprise.
2. **One idea per scene.** If a scene explains two things, split it: **+ Scene after**, then move half the narration.
3. **Read it out loud.** If you stumble reading the narration, the narrator will sound awkward too.
4. **Check every fact.** AI writing sounds sure of itself even when it's wrong. Look facts up in your textbook or a trusted website and fix the script.
5. **Same style everywhere.** Keep one picture style for the whole video.
6. **Watch it once before you hand it in**, with the sound on.
