"""Vertical mythology films with timed typography over licensed footage."""
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import urllib.request
import wave

from PIL import Image, ImageDraw, ImageFont
from legends import CATALOG
from voice import narrate
from performance import cues, CUES

MEDIA = json.loads(Path(__file__).with_name("media.json").read_text())
MODES = ("rotate", "mythology", "mythology_rotate", "story", "myth_quiz", "compare")
GOLD = "#ffda8a"
KEYS = list(CATALOG)
PAIRS = [
    ("Amaterasu","Ra","When the sun goes missing", "One tale asks how light returned. The other asks how it returns every day."),
    ("Odin","Prometheus","The cost of knowledge", "One sacrifices for wisdom. The other suffers for sharing fire."),
    ("Krishna","Noah","Two shelters from a storm", "A hill overhead or an ark afloat. Both stories make room for animals."),
    ("Chang","Orpheus","Two journeys that divide a couple", "One journey leads to the moon. The other almost reaches daylight."),
    ("Sun_Wukong","Thor","Where the world ends", "One hero tests the limits of a hand. The other hooks a serpent that circles the world."),
]


SUMMARIES = {
    "Amaterasu": "In the Japanese Kojiki, Amaterasu hides in a cave. Laughter draws her out and daylight returns.",
    "Ra": "In Egypt's Amduat, Ra sails through the underworld. His companions help him past a serpent before dawn.",
    "Odin": "In the Prose Edda, Odin pledges an eye for a drink from a well of wisdom. The price is his own sight in that eye.",
    "Prometheus": "In Hesiod's poems, Prometheus steals fire for mortals. Zeus has him bound in chains.",
    "Krishna": "In the Bhagavata Purana, Krishna holds up a hill. The herders and their cattle shelter from the storm.",
    "Noah": "In Genesis, Noah weathers the flood in an ark. He sends out birds to see if the waters have receded.",
    "Chang": "In Chinese tradition, Chang'e takes an elixir. She ascends to the moon, far from her husband.",
    "Orpheus": "In Ovid, Orpheus leads his wife out of the underworld. One backward glance separates them again.",
    "Sun_Wukong": "In Journey to the West, the Monkey King leaps. He discovers he never left the Buddha's hand.",
    "Thor": "In a Norse tale, Thor hooks the world serpent. His companion cuts the line before Thor can strike.",
}


def episode(kind, date, topic="", rewrite=None):
    day = date.toordinal()
    index = day % 25
    rotating = kind in ("rotate", "mythology", "mythology_rotate")
    if rotating:
        # Each five-day block contains two tales, two challenges and a comparison.
        block, slot = divmod(index, 5)
        kind = ("story","myth_quiz","story","compare","myth_quiz")[slot]
        number = (2*block + (0,5,1,0,6)[slot]) % len(KEYS)
    else:
        number = day % len(KEYS)
    if kind == "compare":
        a,b,title,closing = PAIRS[index//5 if rotating else day % len(PAIRS)]
        keys = [a,b]
        first, second = CATALOG[a], CATALOG[b]
        lines = [title+".", *SUMMARIES[a].replace(". ", ".|").split("|"),
                 *SUMMARIES[b].replace(". ", ".|").split("|"),closing]
        media = [first[4].split()[0],a,first[4].split()[-1],b,second[4].split()[0],second[4].split()[-1]]
        label = first[0]+"  /  "+second[0]
    else:
        key = topic or KEYS[number]
        keys = [key]
        label, name, title, _, shots, original, question, options = CATALOG[key]
        lines, media = original.copy(), shots.split()
        if kind == "myth_quiz":
            choices = options.split("|")
            correct = choices[0]
            random.Random(day).shuffle(choices)
            title = f"{name} • {question}"
            lines = [f"A question about {name}.", question, "Choose one answer.",
                     correct+".", *original[1:]]
            media = [key,media[0],media[1],key,*media[1:]]
        elif rewrite:
            lines = rewrite(original, label)
    refs = [CATALOG[k][3] for k in keys]
    credits = []
    for k in dict.fromkeys(media):
        url = MEDIA[k]["url"]
        credits.append("Art: https://commons.wikimedia.org/wiki/File:"+url.rsplit("/",1)[1]
                       if k in CATALOG else "Footage: https://www.pexels.com/video/"+url.split("/")[-2]+"/")
    data = dict(title=title, lines=lines, media=media, tradition=label, format=kind,
                description=f"{label} traditions • {title}\n"+"\n".join(refs+credits))
    if kind == "myth_quiz":
        data.update(choices=choices, correct=correct)
    return data


def asset(key):
    entry = MEDIA[key]
    dest = Path(".media") / entry["sha256"]
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        with dest.open("rb") as cached:
            if hashlib.file_digest(cached,"sha256").hexdigest()==dest.name:
                return dest
    temp = dest.with_suffix(".part")
    for attempt in range(3):
        try:
            req = urllib.request.Request(entry["url"],headers={"User-Agent":"WorldLegendsShorts/1.0 (github.com/jatin7425/YouTube-channel-automation-)"})
            digest = hashlib.sha256()
            with urllib.request.urlopen(req, timeout=60) as response, temp.open("wb") as f:
                while chunk := response.read(1024*1024):
                    if f.tell() > 100_000_000:
                        raise ValueError("Oversized media")
                    digest.update(chunk)
                    f.write(chunk)
            if digest.hexdigest()!=dest.name:
                raise ValueError(f"Media changed for {key}. Review it before publishing.")
            temp.replace(dest)
            return dest
        except OSError:
            if attempt==2:
                raise


def overlay(data, i, text, countdown=None):
    canvas = Image.new("RGBA",(1080,1920))
    d = ImageDraw.Draw(canvas)
    for y in range(1920):
        opacity = max(0,1-y/550,(y-790)/575)
        d.line((0,y,1080,y),fill=(5,10,19,int(min(.96,opacity)*255)))
    def write(y,s,size,color="white",serif=False,x=498,width=858):
        face = "DejaVuSerif.ttf" if serif else "DejaVuSans-Bold.ttf"
        while True:
            font = ImageFont.truetype(face,size)
            if font.getlength(s)<=width:
                break
            size -= 1
        d.text((x,y),s,font=font,fill=color,anchor="mm",stroke_width=1,stroke_fill="#0e1320")
    write(169,"W O R L D    /    L E G E N D S",27,GOLD)
    write(238,data["tradition"].upper(),38)
    d.line((330,303,665,303),fill=GOLD,width=2)
    d.polygon([(498,291),(510,303),(498,315),(486,303)],GOLD)
    if "choices" in data and i in (1,2,3):
        d.rounded_rectangle((65,798,930,1475),28,(7,14,26,225))
        write(890,data["lines"][1],48,GOLD,True,width=814)
        for j,choice in enumerate(data["choices"]):
            y=1040+135*j
            win=i==3 and data["correct"]==choice
            d.rounded_rectangle((115,y-53,880,y+53),20,fill="#185443" if win else "#202b3b",
                                outline=GOLD if win else "#536275",width=3)
            write(y,"ABC"[j],39,GOLD,x=185)
            write(y,choice,46,x=525,width=580)
        if countdown:
            write(1415,str(countdown),50,GOLD)
    else:
        size = 76 if i==0 else 61
        while True:
            font=ImageFont.truetype("DejaVuSerif.ttf",size)
            rows=[""]
            for word in text.split():
                candidate=(rows[-1]+" "+word).strip()
                if font.getlength(candidate)>844:
                    rows.append(word)
                else:
                    rows[-1]=candidate
            if len(rows)<=3:
                break
            size-=2
        for j,row in enumerate(rows):
            write(1326+int((j-(len(rows)-1)/2)*size*1.25),row,size,
                  GOLD if j==len(rows)-1 else "white",True)
    n=len(data["lines"])
    for j in range(n):
        x=91+j*814//n
        d.rectangle((x,1540,x+814//n-10,1545),GOLD if j<=i else "#636672")
    return canvas


def ff(*args):
    subprocess.run(["ffmpeg","-v","error","-y",*map(str,args)],check=True)


def render(data):
    if len(data["lines"]) != len(data["media"]):
        raise ValueError("Scene and narration counts differ")
    arc = data["delivery"] = cues(data)
    data["narrator"] = narrate(data["lines"], arc)
    scenes=[]
    for i,(line,key) in enumerate(zip(data["lines"],data["media"],strict=True)):
        wav=f"voice{i}.wav"
        with wave.open(wav) as sound:
            seconds=sound.getnframes()/sound.getframerate()
        pause=4 if "choices" in data and i==2 else 0
        gap = 0 if data["narrator"] == "gemini" else CUES[arc[i]][1]
        frames=math.ceil((seconds+pause+gap)*24)
        source=asset(key)
        if key in CATALOG:
            inputs=["-i",source]
            video=(f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
                   f"zoompan=z='1+0.09*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
                   f"d={frames}:s=1080x1920:fps=24")
        else:
            inputs=["-stream_loop","-1","-i",source]
            video="fps=24,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
        graph=f"[0:v]{video},setsar=1,eq=saturation=0.86:contrast=1.04[v0];"
        inputs+=["-i",wav]
        for j in range(pause+1):
            name=f"layer{j}.png"
            overlay(data,i,line,5-j if j else None).save(name)
            inputs.extend(["-i",name])
            at=0 if not j else seconds+j-1
            graph+=f"[v{j}][{2+j}:v]overlay=enable='gte(t,{at})'[v{j+1}];"
        graph+=f"[v{pause+1}]fade=in:d=0.12,format=yuv420p[out]"
        scene=f"myth{i}.mp4"
        ff(*inputs,"-filter_complex",graph,"-map","[out]","-map","1:a","-af","apad",
           "-t",frames/24,"-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac",
           "-ar",48000,scene)
        scenes.append("file "+scene)
    Path("clips.txt").write_text("\n".join(scenes))
    ff("-f","concat","-i","clips.txt","-c:v","copy",
       "-af","highpass=f=75,acompressor=threshold=0.14:ratio=2:attack=15:release=160,"
             "loudnorm=I=-16:TP=-1.8:LRA=8",
       "-c:a","aac","-ar",48000,"-b:a","160k","-movflags","+faststart","short.mp4")
