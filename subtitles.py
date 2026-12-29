"""Align the known English script to speech with Wav2Vec2 CTC on CPU."""
import hashlib
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import urllib.request

import numpy as np
from PIL import ImageFont

URL = ("https://huggingface.co/Xenova/wav2vec2-base-960h/resolve/"
       "a19f851b3d42865797e410752b4c570c871e4825/onnx/model_quantized.onnx")
SHA = "cd5040c147381580ed73258143dd8e0c28e800a09e74ee42ee2b3e8cb4d760a3"
VOCAB = "____|ETAONIHSRDLUMWCFGYPBVK'XJQZ"


@lru_cache(maxsize=1)
def session():
    import onnxruntime as ort
    path = Path("models/align.onnx")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        temp = path.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=90) as response, temp.open("wb") as out:
            while chunk := response.read(1024*1024):
                out.write(chunk)
        if hashlib.sha256(temp.read_bytes()).hexdigest() != SHA:
            raise ValueError("Unexpected alignment model download")
        temp.replace(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Invalid cached alignment model")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def starts(scores, transcript):
    # Blank states between letters let repeated sounds consume separate frames.
    ids = np.zeros(2*len(transcript)+1, dtype=int)
    ids[1::2] = [VOCAB.index(c) for c in transcript]
    skip = (ids != 0) & (ids != np.roll(ids, 2))
    skip[:2] = False
    best = np.full(len(ids), -np.inf)
    best[0] = 0
    history = []
    for frame in scores:
        options = np.stack([best, np.r_[-np.inf,best[:-1]],
                            np.where(skip,np.roll(best,2),-np.inf)])
        history.append(options.argmax(axis=0))
        best = options.max(axis=0) + frame[ids]
    state = len(ids)-2 + best[-2:].argmax()
    if not np.isfinite(best[state]):
        raise ValueError("Script exceeds available speech frames")
    times = [0]*len(transcript)
    for i in reversed(range(len(history))):
        if state % 2:
            times[state//2] = i*.02
        state -= history[i][state]
    return [times[0]] + [times[i+1] for i,c in enumerate(transcript) if c=="|"]


def align(wav, words, duration):
    tokens = [re.sub("[^A-Z']", "", word.upper()) for word in words]
    try:
        if not all(tokens):
            raise ValueError("Non-alphabetic word")
        audio = subprocess.check_output(["ffmpeg","-v","error","-i",wav,"-ar","16000",
                                         "-ac","1","-f","f32le","-"])
        x = np.frombuffer(audio,dtype="<f4")
        x = (x-x.mean())/(x.std()+1e-7)
        scores = session().run(None,{"input_values":x[None,:]})[0][0]
        return starts(scores,"|".join(tokens)), "ctc"
    except Exception as error:
        print("Estimated caption timing:",type(error).__name__)
        weights = [max(2,len(w)) for w in words]
        return (np.cumsum([0]+weights[:-1])*duration/sum(weights)).tolist(), "estimated"


HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Voice,DejaVu Sans,83,&H00FFFFFF,&H00FFFFFF,&H00120C06,&H90000000,-1,0,0,0,100,100,0,0,1,4,2,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def clock(seconds):
    minutes, cs = divmod(round(seconds*100),6000)
    return f"0:{minutes:02}:{cs//100:02}.{cs%100:02}"


def captions(wav, text, duration):
    words = text.split()
    times, method = align(wav,words,duration)
    times[0] = 0
    font = ImageFont.truetype("DejaVuSans-Bold.ttf",72)
    output = [HEADER]
    a = 0
    while a < len(words):
        b = a+1
        while (b < len(words) and b-a<4 and words[b-1][-1] not in ".!?,"
               and font.getlength(" ".join(words[a:b+1]))<850):
            b += 1
        for i in range(a,b):
            row = []
            for j in range(a,b):
                word = re.sub(r"[{}\\]", "", words[j])
                row.append(r"{\c&H78D5FF&}"+word+r"{\r}" if j==i else word)
            end = times[i+1] if i+1<len(times) else duration
            size = min(83,int(83*850/max(1,font.getlength(" ".join(words[a:b])))))
            tags = r"{\pos(494,1320)\fs%d}" % size
            output.append(f"Dialogue: 0,{clock(times[i])},{clock(end)},Voice,,0,0,0,,"
                          + tags + " ".join(row).replace(r"{\r}",r"{\c&HFFFFFF&}")+"\n")
        a = b
    Path("scene.ass").write_text("".join(output))
    return {"method":method, "starts":times}
