"""Performance cues are separate from on-screen and spoken text."""
import base64
import json
import os
import time
import urllib.error
import numpy as np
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


DEFAULT_MODEL = "gemini-3.8-flash-lite-tts"


def request_audio(req):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=100) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            # Never log server text, request headers, or project identifiers.
            body = exc.read(65536).decode(errors="replace").lower()
            scope = next((label for label, tokens in (
                ("daily", ("perday", "per_day", "per day")),
                ("minute", ("perminute", "per_minute", "per minute")),
            ) if any(t in body for t in tokens)), "unknown")
            zero = "limit: 0" in body or '"quotavalue": "0"' in body
            print(f"Gemini HTTP {exc.code}, attempt {attempt+1}, quota window={scope}, zero limit={zero}", flush=True)
            if exc.code not in (408,429,500,502,503,504) or zero or scope=="daily" or attempt==2:
                raise RuntimeError(f"Gemini HTTP {exc.code}") from None
            hint = exc.headers.get("Retry-After","")
            delay = max(10 * 2**attempt, int(hint) if hint.isdigit() else 0)
            if delay > 90:
                raise RuntimeError("Retry window exceeds video budget") from None
            time.sleep(delay)


def split_audio(pcm, lines):
    """Find quiet gaps that best match the relative length of every sentence."""
    samples = np.frombuffer(pcm, dtype="<i2")
    if not 6000*len(lines) <= len(samples) <= 54*24000:
        raise ValueError("Unexpected recording length")
    # Measure 10 ms windows. Use the centers of runs of at least 60 ms.
    blocks = samples[:len(samples)//240*240].reshape(-1,240).astype(float)
    rms = np.sqrt(np.mean(blocks**2,axis=1))
    quiet = rms < max(40, np.percentile(rms,95)*.035)
    edges = np.flatnonzero(np.diff(np.r_[False,quiet,False].astype(int)))
    gaps = [(int((a+b)//2),int(b-a)) for a,b in edges.reshape(-1,2)
            if a and b<len(rms) and b-a>=6]
    weights = [len(line.split()) + len(line)/5 for line in lines]
    paths = {0:(0,[])}
    for i, weight in enumerate(weights):
        expected = len(rms)*weight/sum(weights)
        options = gaps if i<len(lines)-1 else [(len(rms),40)]
        candidates = {}
        for end, width in options:
            for start,(score,cuts) in paths.items():
                length = end-start
                if not max(25,expected*.4) <= length <= expected*2.2:
                    continue
                cost = score + ((length-expected)/expected)**2 + .15*max(0,1-width/40)
                if end not in candidates or cost<candidates[end][0]:
                    candidates[end] = cost,cuts+[end]
        paths = candidates
    if not paths:
        raise ValueError("No reliable scene breaks in recording")
    cuts = paths[len(rms)][1]
    chunks = np.split(samples,[n*240 for n in cuts[:-1]])
    if any(np.max(np.abs(chunk.astype(float)))<150 for chunk in chunks):
        raise ValueError("Silent scene")
    return chunks


def gemini(lines, arc):
    key = os.environ.get("GEMINI_TTS_KEY")
    if not key:
        raise ValueError("Missing GEMINI_TTS_KEY")
    model = os.getenv("TTS_MODEL") or DEFAULT_MODEL
    if model == "gemini-2.5-flash-preview-tts":
        model = DEFAULT_MODEL
    if model not in (DEFAULT_MODEL,"gemini-3.8-flash-tts"):
        raise ValueError("Choose a Gemini 3.8 TTS model")
    print("Gemini speech model", model, flush=True)
    content = [{"type":"text", "text":line + (" <short pause>" if i<len(lines)-1 else ""),
                "annotations":[{"type":"speech_metadata","style":CUES[arc[i]][2]}]}
               for i,line in enumerate(lines)]
    payload = {"model":model, "input":[{"type":"user_input","content":content}],
               "response_format":{"type":"audio","mime_type":"audio/l16","sample_rate":24000},
               "generation_config":{"speech_config":[{"voice":os.getenv("TTS_VOICE") or "Charon"}]}}
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                                 json.dumps(payload).encode(), {"Content-Type":"application/json","x-goog-api-key":key})
    result = request_audio(req)
    parts = [p for step in result["steps"] if step["type"]=="model_output"
             for p in step["content"] if p["type"]=="audio"]
    if not parts or any(not p.get("mime_type","audio/l16").lower().startswith("audio/l16") for p in parts):
        raise ValueError("Expected PCM audio")
    pcm = b"".join(base64.b64decode(p["data"],validate=True) for p in parts)
    for i,chunk in enumerate(split_audio(pcm,lines)):
        with wave.open(f"voice{i}.wav","wb") as out:
            out.setparams((1,2,24000,0,"NONE","NONE"))
            out.writeframes(chunk.tobytes())
