"""Original instrumental bed and short scene accents. All assets mastered at -18 LUFS."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).with_name("audio")


def accents(data, offsets):
    used = set()
    for i, (media, cue, start) in enumerate(zip(data["media"],data["delivery"],offsets,strict=True)):
        if media == "fire":
            name = "fire"
        elif media == "lightning" or cue == "danger":
            name = "thunder"
        elif cue in ("wonder","answer"):
            name = "bell"
        elif cue == "action":
            name = "effects"
        else:
            continue
        if name not in used:
            yield name, start
            used.add(name)


def mix(data, durations):
    offsets = [sum(durations[:i]) for i in range(len(durations))]
    length = sum(durations)
    inputs = ["-f","concat","-i","clips.txt","-i",ROOT/"score.m4a"]
    filters = [
        "[0:a]highpass=f=75,acompressor=threshold=0.14:ratio=2:attack=15:release=160,"
        "loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,aformat=channel_layouts=mono,"
        "asplit=2[speech][key]",
        f"[1:a]atrim=duration={length},afade=in:d=0.35,afade=out:st={length-1.6}:d=1.6,"
        "volume=-12dB[bed]",
        "[bed][key]sidechaincompress=threshold=0.035:ratio=3:attack=25:release=380[ducked]"
    ]
    tracks = ["[speech]"]
    data["effects"] = list(accents(data,offsets))
    for i,(name, start) in enumerate(data["effects"],2):
        inputs.extend(["-i",ROOT/(name+".m4a")])
        seconds = min(length-start,3.5)
        filters.append(f"[{i}:a]atrim=duration={seconds},afade=out:st={max(0,seconds-.4)}:d=0.4,"
                       f"volume=-14dB,adelay={round(start*1000)}:all=1[fx{i}]")
        tracks.append(f"[fx{i}]")
    tracks.append("[ducked]")
    filters.append("".join(tracks)+f"amix=inputs={len(tracks)}:duration=first:normalize=0,"
                   "loudnorm=I=-16:TP=-1.8:LRA=8[master]")
    subprocess.run(["ffmpeg","-v","error","-y",*inputs,"-filter_complex",";".join(filters),
                    "-map","0:v","-map","[master]","-c:v","copy","-c:a","aac","-ar","48000",
                    "-b:a","160k","-movflags","+faststart","short.mp4"],check=True)
