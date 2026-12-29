import datetime
import json
import os
import subprocess
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from voice import narrate
import mythology
from history import Ledger, next_episode
from games import HOOKS, generate_game, render_game
from PIL import Image, ImageDraw, ImageFont

env = os.environ
day = datetime.datetime.now(datetime.timezone.utc).date()
sample = {"title": "Why retries can charge you twice", "lines": [
    "Your payment timed out. Did the store get your money?",
    "The bank may have approved it before the connection dropped.",
    "Trying again could create a second charge.",
    "Instead, give each purchase a unique key.",
    "Reuse that same key every time you retry.",
    "A server that supports this can return the original result.",
    "That's called idempotency. One purchase, one charge."]}


def post(url, data, headers):
    request = urllib.request.Request(url, data, headers)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def generate(custom_prompt=None):
    provider = env.get("AI_PROVIDER") or "gemini"
    base, default = {
        "litellm": ("https://lite-llm-js.vercel.app/v1", "gemini-3.5-flash"),
        "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash"),
        "grok": ("https://api.x.ai/v1", "grok-3-mini"),
        "openrouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    }[provider]
    topics = (env.get("TOPICS") or "software engineering|test automation|database design|developer productivity").split("|")
    topic = topics[day.toordinal() % len(topics)]
    prompt = f"""Write one original English educational Short about {topic}.
    Use {day} as a variation seed. Choose one narrow evergreen lesson.
    Start with a question, give a concrete example and a useful takeaway.
    Avoid unverifiable claims, unsafe advice, promotions and invented statistics.
    Return only JSON with title (under 85 characters) and lines (6 to 8 spoken
    sentences, 6 to 12 words each, maximum 75 characters each). Plain English
    text only, spell out symbols. No stage directions or markdown."""
    prompt = custom_prompt or prompt
    payload = {"model": env.get("AI_MODEL") or default,
               "messages": [{"role": "user", "content": prompt}]}
    headers = {"Content-Type": "application/json"}
    if provider == "litellm":
        headers["X-Model-Name"] = payload["model"]
        headers["Authorization"] = "Bearer " + env["LITELLM_KEY"]
    else:
        headers["Authorization"] = "Bearer " + env["AI_KEY"]
    result = post(base + "/chat/completions", json.dumps(payload).encode(), headers)
    raw = result["choices"][0]["message"]["content"].strip()
    return json.loads(raw.removeprefix("```json").removeprefix("```").removesuffix("```"))


def retell(lines, tradition):
    result = generate(f"""Retell this {tradition} traditional narrative in natural spoken English.
    Preserve each scene's meaning, order and named figures. Keep attribution and variants.
    No new facts, dialogue, invented motives or claims about historical events.
    Start with a vivid question. Return only JSON with a short title and exactly six
    lines in an array called lines. Each line under 85 characters. Source scenes:
    {json.dumps(lines)}""")
    validate(result)
    if len(result["lines"]) != 6 or any(len(s.split())<3 for s in result["lines"]):
        raise ValueError("Expected six complete mythology scenes")
    return result["lines"]


def validate(script):
    lines = script["lines"]
    title = script["title"]
    if not isinstance(lines, list) or not 6 <= len(lines) <= 8:
        raise ValueError("Expected 6 to 8 sentences")
    for s in [title, *lines]:
        if not isinstance(s, str) or not s.strip() or len(s) > 90 or not s.isprintable() or set("<>") & set(s):
            raise ValueError("Invalid title or sentence")


def card(line, i, count):
    img = Image.new("RGB", (1080, 1920), "#10182c")
    d = ImageDraw.Draw(img)
    mint = "#68f2c5"
    def font(size):
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    for x in range(80, 1020, 40):
        for y in range(230, 1600, 40):
            d.point((x, y), "#475475")
    d.text((90, 270), "DAILY   /   NOTES", mint, font(34))
    d.text((90, 390), f"{i+1:02}", mint, font(155))
    for j in range(count):
        x = 90 + j * 840 // count
        d.rounded_rectangle((x, 625, x+840//count-14, 637), 6, mint if j <= i else "#354261")
    for size in range(84, 24, -2):
        face = font(size)
        rows = [""]
        for word in line.split():
            candidate = (rows[-1]+" "+word).strip()
            if rows[-1] and face.getlength(candidate) > 840:
                rows.append(word)
            else:
                rows[-1] = candidate
        if len(rows)*size*1.3 < 730 and all(face.getlength(r) <= 840 for r in rows):
            break
    else:
        raise ValueError("Caption too wide")
    for j, row in enumerate(rows):
        d.text((90, 740+j*size*1.3), row, mint if j == len(rows)-1 else "white", face)
    img.save("card.png")


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def render(lines):
    narrate(lines)
    clips = []
    for i, line in enumerate(lines):
        card(line, i, len(lines))
        ffmpeg("-i", f"voice{i}.wav", "-af",
               "apad=pad_dur=0.32", "speech.wav")
        name = f"scene{i}.mp4"
        ffmpeg("-loop", "1", "-framerate", "24", "-i", "card.png", "-i", "speech.wav",
               "-vf", "fade=in:d=0.14", "-c:v", "libx264", "-preset", "veryfast",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-shortest", name)
        clips.append("file " + name)
    Path("clips.txt").write_text("\n".join(clips))
    ffmpeg("-f", "concat", "-i", "clips.txt", "-c", "copy", "-movflags", "+faststart", "short.mp4")
    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", "short.mp4"]))
    if not 5 < duration <= 60:
        raise ValueError("Short outside 5–60 second range")


def youtube_credentials():
    raw = env.get("YT_CLIENT_JSON", "").strip()
    if raw:
        try:
            client = json.loads(raw)["installed"]
            values = client["client_id"], client["client_secret"]
        except (ValueError, KeyError, TypeError):
            raise ValueError("YT_CLIENT_JSON must contain the complete Desktop app JSON") from None
    else:
        values = env.get("YT_CLIENT_ID"), env.get("YT_CLIENT_SECRET")
    if not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError("Missing OAuth client ID or secret. Check YT_CLIENT_JSON")
    token = env.get("YT_REFRESH_TOKEN", "").strip()
    if not token:
        raise ValueError("Missing YT_REFRESH_TOKEN. Run authorize.py locally")
    return dict(client_id=values[0], client_secret=values[1], refresh_token=token)


def upload(script, privacy, ledger):
    form = urllib.parse.urlencode(dict(grant_type="refresh_token", **youtube_credentials()))
    token = post("https://oauth2.googleapis.com/token", form.encode(), {})["access_token"]
    metadata = {"snippet": {"title": script["title"]+" #Shorts", "categoryId": "24" if "game" in script else "27",
        "description": (script.get("description") or " ".join(script["lines"]))+"\n\nSynthetic narration."},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    boundary = uuid.uuid4().hex
    sep = b"--"+boundary.encode()
    body = (sep+b'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'
            +json.dumps(metadata).encode()+b"\r\n"+sep+b"\r\nContent-Type: video/mp4\r\n\r\n"
            +Path("short.mp4").read_bytes()+b"\r\n"+sep+b"--\r\n")
    ledger.reserve(script, privacy)
    result = post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=multipart&part=snippet,status",
                  body, {"Authorization": "Bearer "+token, "Content-Type": "multipart/related; boundary="+boundary})
    print("https://youtu.be/"+result["id"], result["status"]["privacyStatus"], flush=True)
    ledger.complete(script, result)


if __name__ == "__main__":
    mode = env.get("MODE", "demo")
    if mode not in ("demo", "preview", "private", "public"):
        raise ValueError("Unknown mode")
    publishing = mode in ("private", "public")
    ledger = Ledger() if publishing or env.get("GITHUB_ACTIONS") else None
    used = ledger.entries if ledger else {}
    kind = env.get("CONTENT") or "rotate"
    if kind == "games":
        kind = list(HOOKS)[day.toordinal() % len(HOOKS)]
    if kind in mythology.MODES:
        rewrite = retell if mode != "demo" and env.get("MYTH_AI") == "true" else None
        topic = env.get("MYTH_TOPIC", "")
        if topic and not publishing:
            data = mythology.episode(kind, day, topic, rewrite)
        else:
            data = next_episode(kind, day, topic, used, rewrite)
        print("Selected episode:",data["title"], flush=True)
        mythology.render(data)
    elif kind in ("education", "random facts"):
        data = sample if mode == "demo" else generate()
        validate(data)
        render(data["lines"])
    else:
        data = generate_game(kind, day.isoformat())
        render_game(data)
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error",
        "-show_streams", "-show_format", "-of", "json", "short.mp4"]))
    streams = {v["codec_type"]: v for v in probe["streams"]}
    video = streams["video"]
    if (video["width"], video["height"]) != (1080, 1920) or not 5 < float(
            probe["format"]["duration"]) <= 60 or abs(float(video["duration"]) -
            float(streams["audio"]["duration"])) > 1:
        raise ValueError("Invalid dimensions, duration or audio sync")
    Path("script.json").write_text(json.dumps(data, indent=2))
    if mode in ("private", "public"):
        upload(data, mode, ledger)
