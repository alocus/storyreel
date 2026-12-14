# Playing with styles

The same script can become a stick-figure explainer, a cartoon, a nature documentary or an old-time film. StoryReel has **four style knobs**. Each one has ready-made choices to pick from, and every choice is plain words you can change.

| Knob | Where | What it changes | Costs |
|---|---|---|---|
| ✍️ **Tone** | 1 · Story | how the writing sounds | only new writing uses it |
| 🎙 **Narrator** | 2 · Scenes, top | whose voice reads it | re-records every scene |
| 🎬 **Video style** | 2 · Scenes, top | the pictures' look **plus** motion, captions and the change between scenes | see below |
| 🎨 **Look** | 2 · Scenes, top | only the pictures' look | repaints every picture (slow) |

> **The golden rule of experimenting: try it on one scene first.** Pick a style, then click 🎨 **Paint** and 🎬 **Render scene** on scene 1 only. Like it? Then click ⚡ **Make everything**. That way you wait about one minute per try, not twenty.

---

## 🎬 Video styles: the quickest way to change everything

Pick one from **Pick a video style**. It sets the picture look and the three movement settings together:

| Video style | Pictures look like | Motion | Captions | Between scenes |
|---|---|---|---|---|
| **Stick figures** | black stick figures on white paper | still | marker (dark on white) | fade through white |
| **Cartoon** | bright cartoon, thick outlines | lively zoom and pan | bold yellow, pops in | straight cut |
| **Classic documentary** | realistic nature photos | gentle zoom | classic white | fade through black |
| **Old classic** | old-master oil paintings | gentle zoom | typewriter (old film) | fade through black |
| **Whiteboard explainer** | marker sketches on a whiteboard | gentle zoom | marker | fade through white |
| **Storybook** | warm storybook illustrations | gentle zoom | classic white | fade through black |
| **Anime** | anime illustration | lively | bold | cut |
| **Comic book** | comic panels, ink outlines | lively | bold | cut |
| **Retro game** | 16-bit pixel art | still | bold | cut |
| **Clay animation** | clay figures on a tiny set | gentle | bold | fade |
| **Chalk lesson** | chalk drawings on a chalkboard | still | classic | fade |
| **Golden Lion** | flat gold-and-ink drawings on cream paper, like the Golden Lion video | acted-out animation | paper (dark on cream) | fade through cream paper |
| **Animated storybook** | warm storybook illustrations | simple animation | classic white | fade through black |

Then fine-tune with the menus next to it:

- **Captions.** *Classic* is white text with a shadow. *Bold cartoon* is big, yellow and pops in. *Marker* is dark text on a white card, which reads well on light pictures. *Typewriter* looks like an old film. *Paper* is dark serif text on a cream label, as in the Golden Lion video. *No captions* is for when the pictures say it all (but remember many people watch with the sound off).
- **Between scenes.** *Fade through black* is calm and serious. *Fade through white* is light and friendly, and good on white backgrounds. *Fade through cream paper* goes with the Golden storybook pictures, so the change between scenes feels like turning a page. *Straight cut* is fast and punchy.

### 🎞 Motion: how the pictures move

Four choices, as four boxes under the video style. Pick one for the whole video; any scene can pick a different one on its own card (the **Motion:** row, under "Picture comes from").

| Motion | What you see | Speed |
|---|---|---|
| 📷 **Camera moves** | The picture stays still and the camera glides over it, like a documentary. Pick *Gentle zoom* (calm), *Lively zoom and pan* (energetic) or *Still* (for drawings people should read). | fast |
| ✏️ **Simple animation** | Moves the way the Golden Lion video does: each picture first appears as an ink outline on cream paper, then its colour fills in from the top down; a band of light sweeps across it now and then as the narrator speaks, and the camera pushes in very slowly. The heading's words come in one by one over a hand-drawn underline, and title cards get drawn shapes. Looks most like the lion with the **Golden Lion** video style (or the *Golden storybook* look). A dark picture, like a night sky, has no clear lines to draw, so it fades in instead. | fast |
| 🎭 **Acted-out animation** | The simple animation, and then the people, animals and things in the picture come to life and move on their own, on the narrator's words: a hop on "happy", a shake on "scared", a glow on "gold". See below. | fast (a few seconds more per scene; the very first time, about 10 s more to set up the cut-out) |
| 🎞 **AI video** | A video model in Draw Things makes the picture itself move: wings flap, water flows. The clip (about 1.4 s) plays forwards then backwards, so it loops smoothly through the scene. | slow: about 20 minutes per scene on a 16 GB Mac |

All four work with every look, narrator, caption and between-scenes choice.

**Can I mix?** Yes, scene by scene, for the picture look and the motion. On a scene's card:
- **Look:** pick a look for this scene only, e.g. Golden storybook for the story and Nature documentary for a scene of real facts. "same as the video" follows the look above. After changing it, click 🎨 **Paint** (and, for a very different look, ✍️ change the scene with words like "describe the picture for this look").
- **Motion:** e.g. simple animation everywhere and AI video on the opening scene.

Captions and the change between scenes are for the whole video, so the scenes still feel like one piece.

- **AI video needs a video model.** Download one in Draw Things, then choose it in **⚙ Settings → Video model**. Until then the AI video box is greyed out. On a 16 GB Mac, use **SkyReels v2 I2V 1.3B 540p**: "I2V" means it animates a picture. (Wan 2.2 5B can't start from your picture in Draw Things.)
- **AI video needs a picture from the illustrator.** A scene with your own picture or a title card gets the simple animation instead.
- **Use AI video for a few scenes**, not the whole video: each clip takes about 20 minutes on a 16 GB Mac (a 10-scene video would take over 3 hours). Watch the first clip: video models sometimes add things that aren't in the picture. If one does, switch that scene to simple animation, or paint a 🔁 new picture and let it try again. Set the video to camera moves or simple animation, then pick 🎞 AI video on one or two important scenes.

**Switching to a very different style?** Click **✍️ Rewrite every picture description to fit this style**. Descriptions written for photos ("a close-up of the scientist's face") don't work as stick figures. The writer rewrites each one to suit the new style, and each scene's **↶ Undo** brings the old one back.

Changing motion (except AI video), captions or between-scenes only **re-renders** the scenes, which is fast (10–30 s each). The voices and pictures stay.

### 🎭 How the acted-out animation works

1. **Cut out.** The Mac's own subject cut-out (the one Photos uses to lift a subject off a photo) finds up to three people, animals or things in the picture and lifts each one out. Where they were, the picture is filled in with the colours around them.
2. **Plan.** The writing helper (Ollama) reads the narration, line by line, and chooses who moves, how and on which word, from a fixed list: hop, bounce, squash, stretch, wiggle, lean left or right, nod, grow, shrink, shake, shine, pop. The log on the right shows what it chose, e.g. *🎭 s003: 2 to move, 4 moves, planned by the writing helper*.
3. **Play.** When the scene is rendered, each move starts as the narrator says its word. In between, everyone breathes gently, so nothing is ever frozen.

Good to know:
- **It needs a picture with clear subjects:** a few characters or things on a simple background. A picture with nothing to lift out (a night sky, a wide landscape) gets the simple animation instead; the log says so.
- **If the writing helper isn't running**, the scene gets a standard plan (everyone takes turns) and the helper is asked again the next time you render or ⚡ Make everything.
- **The moves stay small and on the spot.** Behind each subject is only a soft fill, so it can hop, lean and squash, but not walk across the picture. Sometimes the cut-out misses a bit, like a ponytail or a hand, and that bit stays still on the background.
- **It needs Apple's free command line tools** (`xcode-select --install`, macOS 14 or newer). `./check.sh` shows it as *Subject cut-out*.

> **Can the characters act out the story?** Partly, now. The acted-out animation moves each character on the right words, but it can only move what the illustrator painted, as a whole: it can't turn a lion into a gold bar or draw anything new. Videos like that still need each scene's animation written by hand.

---

## 🎨 Writing your own look

The **picture style** is a few words added to every picture description, at the start and again at the end. So if scene 3 says *"a honeybee dancing on a honeycomb"* and the style is *"watercolor painting, soft edges"*, the illustrator gets:

> watercolor painting, soft edges. a honeybee dancing on a honeycomb. watercolor painting, soft edges

Why twice? Image models pay the most attention to the start of a prompt. With the style only at the end, a description that sounds like a photo ("a close-up of a scientist's face") wins, and you get a photo instead of a drawing.

### The recipe: five ingredients

A good style names some of these, separated by commas:

| Ingredient | Ask yourself | Examples |
|---|---|---|
| **1. Medium** (most important) | what is it made *with*? | watercolor painting · pencil sketch · stick figure doodle · oil painting · 3D render · paper cut-out · photograph · pixel art · claymation · chalk drawing |
| **2. Light** | where does the light come from, what's it like? | soft morning light · golden hour · dramatic shadows · neon glow · flat even light · candlelight |
| **3. Color** | what colors fill it? | pastel colors · black and white · sepia · bright saturated colors · only blue and orange · muted earth tones |
| **4. Mood** | how should it feel? | cozy · mysterious · epic · playful · lonely · peaceful |
| **5. Detail** | busy or simple? | minimal, lots of empty space · highly detailed · simple shapes · textured |

**Example:** `pencil sketch, soft window light, black and white with one red accent, quiet and thoughtful, simple shapes`

### Tips

- **Start from a preset** (**Pick a look**) and change one ingredient at a time. Then you know what each change did.
- **Keep one style for the whole video.** That's what makes it look like one film instead of a random slideshow.
- **Describe, don't name artists.** Write *"swirling brushstrokes, thick paint, starry night sky"* rather than a painter's name. It's more respectful to artists, and you learn to see what makes a style.
- **Don't ask for words in pictures.** Image models scramble text. Put words in the **on-screen heading** instead.
- **Stick figures and simple styles** work best when each picture description is simple too: *"a stick figure pointing at a big sun"*, not a busy scene.
- **🔁 New picture** keeps the description but rolls new dice (a new *seed*). Try 2–3 before rewriting.

---

## 🎙 Choosing the narrator

**Pick a narrator** offers ready-made voices. To make your own, type a description. The voice model only understands **certain words**, so stick to these:

| Dial | Words it knows |
|---|---|
| **Gender** | male · female |
| **Age** | child · teenager · young adult · middle-aged · elderly |
| **Pitch** | very low pitch · low pitch · moderate pitch · high pitch · very high pitch |
| **Style** | whisper |
| **Accent** (English) | american · british · australian · canadian · indian · chinese · japanese · korean · russian · portuguese accent |

**Example:** `female, elderly, low pitch, british accent`

Under the box, StoryReel shows **what the narrator understood** and what it **ignored**. If you type *"warm grandfatherly storyteller, male, elderly"*, it understands *male, elderly* and ignores *warm grandfatherly storyteller*. Words like *excited* or *fast* are ignored too. Use the **Speed** box for fast or slow (0.9 = calmer, 1.1 = more energetic).

Click **▶ Hear this voice** to hear a sample before recording everything. It takes a few seconds (up to a minute the first time, while the voice model loads).

**Want a voice that's really yours?** Record yourself in VoiceStudio to make a saved voice, then pick it under **Saved voice**. Only clone your own voice, or someone's who said yes.

### 🗣 Characters: more than one voice

A story can have people who talk, like the narrator and the curious learner in the Golden Lion video. Under the narrator, click **+ Add a character**, give them a name (e.g. *Casey*) and a voice, the same way as the narrator. A new character starts with a ready-made voice nobody else in the video has; click **▶ Hear** to try it.

Then, in a scene's narration, start a line with the character's name and a colon:

```
The frisbee lands in Casey's hair.
Alex: Wow, that was close!
Casey: You're lucky I ducked!
They laugh and run on.
```

Lines without a name are the narrator's. Each speaker's lines are recorded in their own voice and joined, with a short pause when the speaker changes. Each character's captions show their name in a colour of their own.

Good to know:
- **Only names in your cast count.** "Remember: bees can't see red" stays narration. If you write a name the cast doesn't have yet, a **+ Casey** button appears next to *+ Add a character*.
- **The writing helper writes for them too.** With characters in the cast, ✍️ *Write the script* and *Change it* give them lines, e.g. ask a scene to *"make Alex and Casey talk about the frisbee"*.
- **Changing a character's voice re-records only the scenes where they speak.** Scenes with only the narrator are never re-recorded because of characters.
- **Renaming a character** doesn't change the names already written in the narration. Change those too, or those lines go back to the narrator.
- With 🎭 **acted-out animation**, the character who is speaking is usually the one who moves.
- **For the steadiest voices**, make each character a saved voice in VoiceStudio and pick it under **Saved voice**. A described voice can sound a little different from scene to scene.

---

## ✍️ Choosing the tone of the writing

On **1 · Story**, **Tone of the writing** tells the writing helper *how* to write: like a favorite teacher, a mystery, a movie trailer, a bedtime story, a sports commentator…

The tone is used for **new writing**: a new storyline, a new script, or a scene you change with **Change**. Your existing scenes don't change by themselves. To restyle one scene, type *"rewrite in the project tone"* into its change box.

Mix and match for fun. A *sports commentator* tone with a *nature documentary* video style, narrating bees, is surprisingly good.

---

## Five experiments to try

1. **Same scene, three looks.** Paint scene 1 in *Stick figures*, *Classic painting* and *Pixel art*. Which explains the idea best? Which is most fun?
2. **The caption test.** Render one scene with each caption style. Watch it with the sound **off**. Which is easiest to read?
3. **Tone swap.** Write the same storyline as a *Mystery* and as a *News report*. Which makes you want to keep watching?
4. **Build your own style** using the five-ingredient recipe, and give it a name. Can a friend guess the ingredients from the pictures?
5. **Voice casting.** Hear three narrators read the same line. Which one fits your topic, and why?
