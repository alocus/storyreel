"""The writing helper: a language model running on this Mac through Ollama.

Every call asks Ollama for JSON that matches a schema (Ollama's "format" option), so the answer can be
read by the program directly instead of being pulled out of free text.
"""
import json

import requests

from .config import settings

LANGUAGES = {"en": "English", "zh": "Traditional Chinese", "es": "Spanish", "fr": "French",
             "de": "German", "ja": "Japanese", "ko": "Korean"}

STORYLINE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "logline": {"type": "string"},
        "beats": {"type": "array", "minItems": 3, "maxItems": 10, "items": {
            "type": "object",
            "properties": {"title": {"type": "string"}, "summary": {"type": "string"}},
            "required": ["title", "summary"]}},
    },
    "required": ["title", "logline", "beats"],
}

SCENE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "narration": {"type": "string"},
        "picture": {"type": "string"},
        "onscreen": {"type": "string"},
    },
    "required": ["title", "narration", "picture", "onscreen"],
}

SCENES_SCHEMA = {
    "type": "object",
    "properties": {"scenes": {"type": "array", "minItems": 1, "maxItems": 8, "items": SCENE_SCHEMA}},
    "required": ["scenes"],
}

WORDS_PER_SECOND = 2.5
SCENE_SECONDS = 20

SYSTEM = """You are a friendly writing partner helping high-school students make a narrated video.
Write clearly and vividly, in short sentences that sound natural when read aloud.
Be accurate: if the topic is factual, only say things that are true and widely accepted.
Never include anything unsafe, hateful or unkind. Answer only with the JSON asked for."""

SCENE_RULES = """Each scene has:
- title: a short name for the scene (2-5 words).
- narration: exactly what the narrator says, written in {language}. About {words} words. No stage directions,
  no "Scene 1", no sound effects, nothing in brackets. Just the spoken words.
- picture: one still image that shows this moment, written in English for an image generator: who or what is in it,
  where, and the camera angle, in one or two sentences. Never ask for words, letters or signs in the image.
  {picture_style}
- onscreen: a short heading to show on screen (at most 6 words), or "" for none. Use it for the first scene of a
  new part of the story, a key fact, or a question. Most scenes should have "".
"""


# With characters in the cast, narration comes back as turns, each with a speaker from the cast (an enum, so
# the model can't make up a name nobody has a voice for), and is stored as "Name: line" text (app/cast.py).
CAST_RULES = """- narration: the spoken words, as a list of turns, in order. Each turn has a speaker and the words they say,
  in {language}. speaker is "narrator" or one of these characters:
{characters}
  The narrator tells the story and says everything that happens. A character's text is only the words that
  character says out loud, as dialogue, never what they do: actions, looks and feelings ("tosses the ball",
  "grins", "fumbles") belong in the narrator's turns. Characters speak in short natural lines, like a
  conversation; use them where it helps the story (a question, a reaction, an answer), and not every scene
  needs them. About {words} words in all. No quotation marks, nothing in brackets, never a speaker's name in the words.
  For example:
    {{"speaker": "narrator", "text": "Alex tosses the ball, and Casey nearly drops it."}}
    {{"speaker": "Casey", "text": "Whoa, careful!"}}
    {{"speaker": "Alex", "text": "Don't worry, we can clean it later."}}
"""


def scene_schema(p: dict) -> dict:
    """SCENE_SCHEMA, or with characters in the cast, narration as a list of turns."""
    from . import cast
    names = cast.names(p)
    if not names:
        return SCENE_SCHEMA
    turn = {"type": "object", "properties": {"speaker": {"type": "string", "enum": ["narrator", *names]},
                                             "text": {"type": "string"}}, "required": ["speaker", "text"]}
    return {**SCENE_SCHEMA, "properties": {**SCENE_SCHEMA["properties"], "narration": {"type": "array", "items": turn}}}


def scene_rules(p: dict, language: str, words, picture: str) -> str:
    from . import cast
    rules = SCENE_RULES.format(language=language, words=words, picture_style=picture)
    if not cast.names(p):
        return rules
    people = "\n".join(f"    - {c['name']}" + (f" ({c['describe']})" if c.get("describe") else "") for c in cast.members(p))
    lines = rules.splitlines(keepends=True)
    start = next(i for i, ln in enumerate(lines) if ln.startswith("- narration:"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("- "))
    return "".join(lines[:start]) + CAST_RULES.format(language=language, words=words, characters=people) + "".join(lines[end:])


def narration_text(p: dict, value) -> str:
    """The model's narration as stored: plain text, or turns as "Name: line" lines."""
    from . import cast
    if isinstance(value, list):
        names = {n.lower(): n for n in cast.names(p)}
        turns = [(names.get(str(t.get("speaker", "")).lower(), cast.NARRATOR), str(t.get("text", "")).strip())
                 for t in value if isinstance(t, dict)]
        return cast.tagged(turns)
    return str(value or "").strip()


def scene_fields(p: dict, out: dict) -> dict:
    return {k: narration_text(p, out.get(k)) if k == "narration" else str(out.get(k, "")).strip()
            for k in SCENE_SCHEMA["required"]}


class LLMError(RuntimeError):
    pass


def chat_json(user: str, schema: dict, temperature: float = 0.8) -> dict:
    s = settings()
    body = {
        "model": s["ollama_model"],
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
        "format": schema,
        "stream": False,
        "options": {"temperature": temperature, "num_ctx": 8192},
    }
    try:
        r = requests.post(s["ollama_url"].rstrip("/") + "/api/chat", json=body, timeout=900)
    except requests.ConnectionError:
        raise LLMError("Can't reach Ollama. Is the Ollama app running? (see docs/TROUBLESHOOTING.md)")
    if r.status_code == 404:
        raise LLMError(f"Ollama doesn't have the model '{s['ollama_model']}'. Run: ollama pull {s['ollama_model']}")
    r.raise_for_status()
    try:
        return json.loads(r.json()["message"]["content"])
    except (KeyError, json.JSONDecodeError) as e:
        raise LLMError(f"The model's answer wasn't valid JSON ({e}). Try again, or try a bigger model.")


def unload() -> None:
    """Free the model's memory so the picture and voice apps have room (a 16 GB Mac needs this)."""
    s = settings()
    try:
        requests.post(s["ollama_url"].rstrip("/") + "/api/generate",
                      json={"model": s["ollama_model"], "keep_alive": 0}, timeout=30)
    except requests.RequestException:
        pass


def language_name(code: str) -> str:
    return LANGUAGES.get(code, code)


def picture_style(p: dict, style: str | None = None) -> str:
    style = (p.get("style") or "").strip() if style is None else style.strip()
    if not style:
        return ""
    return (f"Every picture will be drawn in this style: {style}. Describe only what can be shown well in that style "
            "(for simple styles like stick figures or doodles: simple poses, objects and actions, no close-ups of faces). "
            "Don't repeat the style words; they are added automatically.")


PICTURE_SCHEMA = {"type": "object", "properties": {"picture": {"type": "string"}}, "required": ["picture"]}


def restyle_picture(p: dict, scene: dict, style: str | None = None) -> str:
    """A new picture description for one scene that fits its picture style (the project's, unless given)."""
    from . import cast
    prompt = f"""A narrated video called "{p['title']}" shows one still picture per scene.
This scene's narration: {cast.spoken(scene['narration'], cast.names(p))}
Its current picture description: {scene['picture'] or '(none)'}

Write a new picture description for this scene, in English, one or two sentences: who or what is in it,
where, and the camera angle. Never ask for words, letters or signs in the image.
{picture_style(p, style)}"""
    return chat_json(prompt, PICTURE_SCHEMA, temperature=0.6)["picture"].strip()


def tone(p: dict) -> str:
    return (p.get("tone") or "friendly and clear").strip()


def write_storyline(p: dict) -> dict:
    prompt = f"""Plan a narrated video.
Idea: {p['idea']}
Audience: {p['audience'] or 'high-school students'}
Tone of the writing: {tone(p)}
Length: about {p['minutes']} minutes.
Language of the narration: {language_name(p['language'])}.

Give it a title, a one-sentence logline (what the video is about and why it matters), and 4 to 8 beats:
the big parts of the story in order. Start with a hook that makes the viewer curious and end with a
satisfying close. Each beat has a short title and a 2-3 sentence summary of what happens in it."""
    out = chat_json(prompt, STORYLINE_SCHEMA)
    return {"title": out["title"].strip(), "logline": out["logline"].strip(),
            "beats": [{"title": b["title"].strip(), "summary": b["summary"].strip()} for b in out["beats"]]}


def scenes_per_beat(minutes: float, beats: int) -> int:
    total = max(1, round(minutes * 60 / SCENE_SECONDS))
    return max(1, min(8, round(total / max(1, beats))))


def write_scenes_for_beat(p: dict, index: int) -> list:
    beats = p["storyline"]["beats"]
    beat = beats[index]
    outline = "\n".join(f"{i + 1}. {b['title']}: {b['summary']}" for i, b in enumerate(beats))
    count = scenes_per_beat(p["minutes"], len(beats))
    words = round(SCENE_SECONDS * WORDS_PER_SECOND)
    prompt = f"""We are writing the script of a narrated video, one part at a time.
Video title: {p['title']}
What it's about: {p['storyline']['logline']}
Audience: {p['audience'] or 'high-school students'}
Tone of the writing: {tone(p)}
The whole outline:
{outline}

Now write ONLY part {index + 1}, "{beat['title']}": {beat['summary']}
Write {count} scenes for this part. They continue straight on from part {index} and lead into part {index + 2}.
{scene_rules(p, language_name(p['language']), words, picture_style(p))}"""
    schema = {**SCENES_SCHEMA, "properties": {"scenes": {**SCENES_SCHEMA["properties"]["scenes"], "items": scene_schema(p)}}}
    out = chat_json(prompt, schema)
    return [scene_fields(p, s) for s in out["scenes"]]


def edit_storyline(p: dict, instruction: str) -> dict:
    current = json.dumps({"title": p["title"], **p["storyline"]}, ensure_ascii=False, indent=1)
    prompt = f"""Here is the plan for a narrated video, as JSON:
{current}

Change it like this: {instruction}

Keep everything the request does not ask to change. Answer with the whole updated plan."""
    out = chat_json(prompt, STORYLINE_SCHEMA, temperature=0.5)
    return {"title": out["title"].strip(), "logline": out["logline"].strip(),
            "beats": [{"title": b["title"].strip(), "summary": b["summary"].strip()} for b in out["beats"]]}


def edit_scene(p: dict, scene: dict, before: str, after: str, instruction: str) -> dict:
    from . import cast
    current = {k: scene.get(k, "") for k in SCENE_SCHEMA["required"]}
    if cast.names(p):   # shown to the model the way it answers: turns
        current["narration"] = [{"speaker": who or "narrator", "text": text}
                                for who, text in cast.lines(scene.get("narration", ""), cast.names(p))]
    current = json.dumps(current, ensure_ascii=False, indent=1)
    prompt = f"""This is one scene of a narrated video called "{p['title']}". Tone of the writing: {tone(p)}.
The narration just before it: {before or '(this is the first scene)'}
The narration just after it: {after or '(this is the last scene)'}

The scene, as JSON:
{current}

Change it like this: {instruction}

Keep everything the request does not ask to change. The narration must still flow from the scene before
and into the scene after.
{scene_rules(p, language_name(p['language']), 'the same number of', picture_style(p, (scene.get('style') or '').strip() or None))}"""
    out = chat_json(prompt, scene_schema(p), temperature=0.6)
    return scene_fields(p, out)


def models() -> list:
    s = settings()
    r = requests.get(s["ollama_url"].rstrip("/") + "/api/tags", timeout=5)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]


def plan_acting(scene: dict, lines: list, pieces: list, speakers: list | None = None) -> list:
    """Who in the picture moves, how and on which word, for the acted-out animation (app/acting.py).
    lines are the narration's caption lines (speakers, if given, who says each: "" for the narrator);
    pieces the subjects cut out of the picture. Returns the checked moves; raises LLMError if Ollama can't
    be reached."""
    from . import acting
    out = chat_json(acting.prompt(lines, scene.get("picture", ""), pieces, speakers), acting.schema(len(pieces)),
                    temperature=0.5)
    return acting.check(out.get("moves"), lines, len(pieces))
