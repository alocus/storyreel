# Playing with styles

The same script can become a stick-figure explainer, a cartoon, a nature documentary or an old-time film. StoryReel has **four style knobs**. Each one has ready-made choices to pick from, and every choice is plain words you can change.

| Knob | Where | What it changes | Costs |
|---|---|---|---|
| ✍️ **Tone** | 1 · Story | how the writing sounds | only new writing uses it |
| 🎙 **Narrator** | 2 · Scenes, top | whose voice reads it | re-records every scene |
| 🎬 **Video style** | 2 · Scenes, top | the pictures' look **plus** camera, captions and the change between scenes | see below |
| 🎨 **Look** | 2 · Scenes, top | only the pictures' look | repaints every picture (slow) |

> **The golden rule of experimenting: try it on one scene first.** Pick a style, then click 🎨 **Paint** and 🎬 **Render scene** on scene 1 only. Like it? Then click ⚡ **Make everything**. That way you wait about one minute per try, not twenty.

---

## 🎬 Video styles: the quickest way to change everything

Pick one from **Pick a video style**. It sets the picture look and the three movement settings together:

| Video style | Pictures look like | Camera | Captions | Between scenes |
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

Then fine-tune with the three menus next to it:

- **Camera.** *Gentle zoom* feels calm, like a documentary. *Lively zoom and pan* has more energy, good for cartoons. *Still* holds the picture, good for drawings you want people to read.
- **Captions.** *Classic* is white text with a shadow. *Bold cartoon* is big, yellow and pops in. *Marker* is dark text on a white card, which reads well on light pictures. *Typewriter* looks like an old film. *No captions* is for when the pictures say it all (but remember many people watch with the sound off).
- **Between scenes.** *Fade through black* is calm and serious. *Fade through white* is light and friendly, and good on white backgrounds. *Straight cut* is fast and punchy.

**Switching to a very different style?** Click **✍️ Rewrite every picture description to fit this style**. Descriptions written for photos ("a close-up of the scientist's face") don't work as stick figures. The writer rewrites each one to suit the new style, and each scene's **↶ Undo** brings the old one back.

Changing camera, captions or between-scenes only **re-renders** the scenes, which is fast (10–30 s each). The voices and pictures stay.

> **Can the characters actually move?** Not in StoryReel today. The pictures are still images, and the *camera* moves over them, the way documentaries show old photos. Real animation needs a video model. Draw Things has some (like Wan), but on a laptop one 5-second clip takes many minutes, too slow for a long video. It could be a great project for later: see [Change it yourself](CHANGE-IT-YOURSELF.md).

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
