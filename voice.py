"""Generate one WAV per scene, keeping one narrator for the entire video."""
import os
from performance import CUES, gemini
from pathlib import Path
import urllib.request
import wave

CACHE = Path("models")
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/"


def model(base, name):
    CACHE.mkdir(exist_ok=True)
    path = CACHE / name
    if not path.exists():
        temp = path.with_suffix(".part")
        with urllib.request.urlopen(base + name, timeout=120) as response, temp.open("wb") as out:
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
        temp.replace(path)
    return str(path)


def kokoro(lines, arc=None):
    import soundfile
    from kokoro_onnx import Kokoro

    engine = Kokoro(model(KOKORO, "kokoro-v1.0.onnx"), model(KOKORO, "voices-v1.0.bin"))
    for i, line in enumerate(lines):
        samples, rate = engine.create(line, voice=os.getenv("VOICE") or "am_michael",
                                      speed=CUES[arc[i]][0] if arc else 1.05, lang="en-us")
        soundfile.write(f"voice{i}.wav", samples, rate)


def piper(lines, arc=None):
    from piper.config import SynthesisConfig
    from piper import PiperVoice

    name = "en_US-lessac-medium.onnx"
    model(PIPER, name + ".json")
    engine = PiperVoice.load(model(PIPER, name))
    for i, line in enumerate(lines):
        with wave.open(f"voice{i}.wav", "wb") as output:
            engine.synthesize_wav(line, output, syn_config=SynthesisConfig(
                length_scale=1 / CUES[arc[i]][0] if arc else 1.0))


def narrate(lines, arc=None):
    engines = (kokoro, piper)
    if arc:
        if len(arc) != len(lines):
            raise ValueError("Missing scene direction")
        if os.environ.get("TTS_ENGINE") == "gemini":
            engines = (gemini, kokoro, piper)
    for engine in engines:
        try:
            engine(lines, arc)
            for i in range(len(lines)):
                with wave.open(f"voice{i}.wav") as f:
                    if f.getnframes() < f.getframerate() // 4:
                        raise ValueError("Missing speech")
            print("Narration engine", engine.__name__)
            return engine.__name__
        except Exception as error:
            print("Narration failed", engine.__name__, type(error).__name__, str(error)[:180])
    raise RuntimeError("All voice engines failed. Upload cancelled.")
