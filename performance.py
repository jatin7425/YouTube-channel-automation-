"""Performance cues are separate from on-screen and spoken text."""
import base64
import json
import os
import re
import urllib.request
import wave

# Rate multiplier, pause after the sentence, direction for expressive TTS.
CUES = {
    "hook": (1.01, .32, "Invite the listener closer with quiet urgency and genuine curiosity."),
    "setting": (.98, .18, "Tell this warmly and clearly, like a story by firelight."),
    "danger": (.94, .34, "Lower your voice with unease. Let the stakes sink in."),
    "action": (1.08, .12, "Gather momentum. Emphasize the action without shouting."),
    "suspense": (.93, .46, "Slow down as if you are about to reveal a secret."),
    "wonder": (.94, .45, "Land the ending with quiet awe. Let the last words breathe."),
    "loss": (.91, .51, "Deliver the ending with restrained sorrow and tenderness."),
    "question": (.96, .4, "Ask sincerely, as if waiting for one person's answer."),
    "quiz": (1.04, .08, "Sound playful and inviting. Give the listener a challenge."),
    "answer": (.96, .31, "Reveal the answer with a smile and crisp emphasis."),
}
ARCS = {
    "Amaterasu": "hook setting danger action suspense wonder",
    "Krishna": "hook setting danger action setting wonder",
    "Noah": "hook setting action danger suspense wonder",
    "Chang": "hook setting wonder suspense danger question",
    "Prometheus": "hook setting action suspense danger question",
    "Ra": "hook setting setting danger action wonder",
    "Sun_Wukong": "hook setting quiz action suspense answer",
    "Thor": "hook setting action danger suspense question",
    "Orpheus": "hook danger setting suspense action loss",
    "Odin": "hook setting wonder suspense danger question",
}


def cues(data):
    if data["format"] == "compare":
        return "hook setting wonder setting wonder wonder".split()
    key = next(k for k in data["media"] if k in ARCS)
    arc = ARCS[key].split()
    if "choices" in data:
        return ["quiz", "question", "quiz", "answer", *arc[1:]]
    return arc


def gemini(lines, arc):
    key = os.environ.get("GEMINI_TTS_KEY")
    if not key:
        raise ValueError("Set GEMINI_TTS_KEY to use Gemini narration")
    model = os.getenv("TTS_MODEL") or "gemini-2.5-flash-preview-tts"
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
        raise ValueError("Invalid speech model")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    voice = os.getenv("TTS_VOICE") or "Charon"
    for i, (line, cue) in enumerate(zip(lines, arc, strict=True)):
        prompt = ("Narrate in a natural, intimate English documentary voice. "
                  + CUES[cue][2] + " Speak only the following words, exactly as written:\n" + line)
        payload = {"contents": [{"parts": [{"text": prompt}]}],
                   "generationConfig": {"responseModalities": ["AUDIO"],
                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
        req = urllib.request.Request(url, json.dumps(payload).encode(),
                                     {"Content-Type": "application/json", "x-goog-api-key": key})
        with urllib.request.urlopen(req, timeout=75) as response:
            audio = json.load(response)["candidates"][0]["content"]["parts"][0]["inlineData"]
        pcm = base64.b64decode(audio["data"], validate=True)
        if not audio["mimeType"].lower().startswith("audio/l16") or not 12000 <= len(pcm) <= 480000:
            raise ValueError("Unexpected Gemini audio format or length")
        with wave.open(f"voice{i}.wav", "wb") as out:
            out.setparams((1,2,24000,0,"NONE","NONE"))
            out.writeframes(pcm)
