"""Seeded, self-scored Shorts. No text model or stock footage required."""
import math
import random
import subprocess
import wave
from array import array
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from voice import narrate

HOOKS = {
    "scramble": "Unscramble each word. Use the hint!",
    "sequence": "Find the next number in each pattern.",
    "difference": "Compare both pictures. Which shape changed?",
    "code": "Can you predict what Python prints?",
    "emoji": "Find the odd face in each round. Ready?",
    "math": "Three sums. Can you beat the clock?",
    "trivia": "Three questions. Can you get all three right?",
    "memory": "Remember the glowing tiles. One will disappear.",
    "reaction": "Pause when the ball is inside the target.",
}
TITLES = {"scramble":"Unscramble it", "sequence":"Next number?",
          "difference":"Spot the change", "code":"Python output","emoji": "Spot the odd face", "math": "Mental math sprint",
          "trivia": "Quick trivia", "memory": "Which tile vanished?",
          "reaction": "Pause on target"}
OUTRO = "How many did you get out of three?"

# Correct choice first. Each tier supplies one question.
BANK = [
    [("Which planet has rings?", "Saturn", "Venus", "Mars"),
     ("Largest ocean?", "Pacific", "Atlantic", "Indian"),
     ("How many sides in a hexagon?", "Six", "Seven", "Eight"),
     ("Which animal is a mammal?", "Dolphin", "Shark", "Tuna"),
     ("Capital of Japan?", "Tokyo", "Osaka", "Seoul")],
    [("Which metal has the symbol Fe?", "Iron", "Gold", "Silver"),
     ("Who wrote Hamlet?", "Shakespeare", "Dickens", "Austen"),
     ("Which is a prime number?", "29", "39", "49"),
     ("What measures air pressure?", "Barometer", "Compass", "Hygrometer"),
     ("Which gas dominates Earth's air?", "Nitrogen", "Oxygen", "Argon")],
    [("Which moon orbits Saturn?", "Titan", "Europa", "Phobos"),
     ("Capital of Mongolia?", "Ulaanbaatar", "Astana", "Bishkek"),
     ("Which element is number 74?", "Tungsten", "Platinum", "Osmium"),
     ("Which is a noble gas?", "Xenon", "Ozone", "Chlorine"),
     ("Which year was a leap year?", "2000", "1900", "2100")],
]


def generate_game(kind, seed):
    rng = random.Random(f"{seed}/{kind}")
    rounds = []
    for level in range(3):
        n = 4 + level
        if kind == "difference":
            size = 3+level
            item = dict(n=size, shapes=[rng.randrange(3) for _ in range(size*size)],
                        answer=rng.randrange(size*size))
        elif kind == "scramble":
            word, clue = rng.choice([
                [("MOON","Night sky"),("LION","Big cat"),("FROG","Pond jumper"),("KIWI","Fuzzy fruit")],
                [("PLANET","Orbits a star"),("ROCKET","Space launch"),("GUITAR","Six strings"),("BRIDGE","Cross a river")],
                [("ELEPHANT","Has a trunk"),("KEYBOARD","Typing tool"),("TROPICAL","Near the equator"),("MOUNTAIN","Climb to the peak")]
            ][level])
            shuffled = word
            while shuffled == word:
                shuffled = "".join(rng.sample(word,len(word)))
            item = dict(letters=shuffled,clue=clue,answer=word)
        elif kind == "emoji":
            item = dict(n=n, answer=rng.randrange(n*n), style=rng.randrange(3))
        elif kind == "memory":
            lit = rng.sample(range(n*n), 4 + level*2)
            item = dict(n=n, lit=lit, answer=rng.choice(lit))
        elif kind == "reaction":
            item = dict(target=rng.randint(155, 345), radius=52-11*level,
                        speed=145+85*level, phase=rng.randrange(310))
        else:
            if kind == "sequence":
                a,b = rng.randint(1,9), rng.randint(2,5)
                numbers = [[a+i*b for i in range(5)], [a*2**i for i in range(5)],
                           [a+b*i*(i+1)//2 for i in range(5)]][level]
                q = ", ".join(map(str,numbers[:-1])) + ", ?"
                choices = [str(numbers[-1]+v) for v in (0,-b,b)]
                rng.shuffle(choices)
                item = dict(question=q, choices=choices, answer=choices.index(str(numbers[-1])))
                rounds.append(item)
                continue
            if kind == "code":
                a,b = rng.randint(5,9), rng.randint(2,4)
                q,value = [(f"print({a} % {b})",a%b),
                           (f"print({a} // {b} * 2)",a//b*2),
                           (f"print(sum(range({b}, {a})))",sum(range(b,a)))][level]
                choices = [str(value+x) for x in (0,1,2)]
            elif kind == "math":
                a, b, c = rng.randint(6, 15), rng.randint(3, 9), rng.randint(2, 9)
                q, value = [(f"{a} + {b}", a+b), (f"{a} × {b}", a*b),
                            (f"{a} × {b} − {c}", a*b-c)][level]
                choices = [str(value+x) for x in [0, *rng.sample([-3,-2,-1,1,2,3], 2)]]
            else:
                q, *choices = rng.choice(BANK[level])
            correct = choices[0]
            rng.shuffle(choices)
            item = dict(question=q, choices=choices, answer=choices.index(correct))
        rounds.append(item)
    return dict(game=kind, seed=seed, rounds=rounds,
                title=f"{TITLES[kind]} | 3 rounds • {seed}",
                lines=[HOOKS[kind], "Score one point per round.", OUTRO])


@lru_cache(None)
def font(size):
    return ImageFont.truetype("DejaVuSans-Bold.ttf", size)


def label(d, y, text, size, color="white", x=253, width=420):
    while font(size).getlength(text) > width:
        size -= 1
    d.text((x, y), text, font=font(size), fill=color, anchor="mm")


INK, MINT, GOLD = "#101229", "#64ffd6", "#ffca54"
COLORS = [MINT, "#bb9bff", "#ff839d"]
FPS = 30


def face(d, x, y, r, style, odd):
    d.ellipse((x-r,y-r,x+r,y+r), GOLD, "#ff9939", 3)
    for sign in [-1, 1]:
        u, v = x+sign*r//3, y-r//4
        if odd and style == 0 and sign == 1:
            d.line((u-5,v,u+5,v), INK, 3)
        else:
            d.ellipse((u-3,v-4,u+3,v+4), INK)
    if odd and style == 1:
        d.ellipse((x-4,y+4,x+4,y+12), INK)
    elif odd and style == 2:
        d.line((x-r//3,y+8,x+r//3,y+8), INK, 3)
    else:
        d.arc((x-r//2,y-r//3,x+r//2,y+r//2), 15, 165, INK, 3)


def board(kind, level, item, stage):
    img = Image.new("RGB", (540,960), INK)
    d = ImageDraw.Draw(img)
    accent = COLORS[level]
    reveal = stage == "answer"
    for x in range(0,540,24):
        for y in range(0,960,24):
            d.point((x,y), "#37385a")
    label(d, 100, "P L A Y   /   0 3", 16, accent)
    for i in range(3):
        x = 51 + i*137
        d.rounded_rectangle((x,134,x+128,140),3,accent if i<=level else "#343655")
    label(d, 183, ["01   EASY","02   MEDIUM","03   HARD"][level], 22, accent)
    label(d, 242, TITLES[kind], 38)
    d.rounded_rectangle((38,292,468,722),32,"#212441", "#383e66", 2)
    hint = "One point if you got it!" if reveal else "Pick your answer"
    if kind == "difference":
        hint = "Look at both grids" if not reveal else "Here is the change"
        n = item["n"]
        step = 192//n
        for side in range(2):
            label(d,365,"AB"[side],26,accent,150+206*side)
            for i,shape in enumerate(item["shapes"]):
                x,y = 54+206*side+step//2+i%n*step,411+step//2+i//n*step
                r = step//2-6
                changed = i==item["answer"]
                shape = (shape+int(changed)*side)%3
                box = (x-r,y-r,x+r,y+r)
                if shape==0:
                    d.ellipse(box,GOLD)
                elif shape==1:
                    d.rectangle(box,"#ff839d")
                else:
                    d.polygon([(x,y-r),(x+r,y+r),(x-r,y+r)],MINT)
                if reveal and changed:
                    d.rectangle((x-r-5,y-r-5,x+r+5,y+r+5),outline="white",width=3)
    elif kind == "scramble":
        label(d,405,item["clue"],26,accent)
        label(d,506," ".join(item["letters"]),45,GOLD,width=382)
        label(d,620,item["answer"] if reveal else "_ "*len(item["letters"]),32,MINT)
        hint = "Did you solve it?" if reveal else "Use every letter once"
    elif kind in ("emoji","memory"):
        n = item["n"]
        step = 396//n
        if kind == "memory":
            hint = {"study":"Remember the lights", "play":"Which light went out?",
                    "answer":"The missing light"}[stage]
        else:
            hint = "Found it?" if reveal else "One face is different"
        for i in range(n*n):
            x, y = 55+step//2+i%n*step, 309+step//2+i//n*step
            r = step//2-5
            odd = i == item["answer"]
            if kind == "emoji":
                face(d,x,y,r-4,item["style"],odd)
            else:
                lit = i in item["lit"] and (not odd or stage != "play")
                d.rounded_rectangle((x-r,y-r,x+r,y+r),12,
                                    GOLD if lit else "#383c62")
            if odd and reveal:
                d.ellipse((x-r-4,y-r-4,x+r+4,y+r+4),outline=MINT,width=5)
    elif kind == "reaction":
        x, r = item["target"], item["radius"]
        label(d,386,"HOLD YOUR THUMB READY" if not reveal else "CHECK YOUR PAUSE",18,accent)
        d.rounded_rectangle((68,501,438,513),6,"#50557c")
        d.rounded_rectangle((x-r,450,x+r,564),16,"#145059",MINT,3)
        label(d,630,"Keep the whole ball inside",22)
        hint = "This position scores" if reveal else "Pause in the green zone"
    else:
        words = item["question"].split()
        rows = [""]
        for word in words:
            test = (rows[-1]+" "+word).strip()
            if font(27).getlength(test)>385:
                rows.append(word)
            else:
                rows[-1] = test
        for j,row in enumerate(rows):
            label(d,376+36*(j-(len(rows)-1)/2),row,46 if kind=="math" else 27,width=385)
        for i, choice in enumerate(item["choices"]):
            y = 476+i*83
            win = reveal and i==item["answer"]
            d.rounded_rectangle((64,y-33,442,y+33),17,MINT if win else "#393d65")
            label(d,y,"ABC"[i],23,INK if win else accent,97)
            label(d,y,choice,26,INK if win else "white",270,290)
    label(d,770,hint,24,accent)
    return img


def frame(base, kind, item, stage, t, duration):
    img = base.copy()
    d = ImageDraw.Draw(img)
    if kind == "reaction":
        x = 84+abs((item["phase"]+t*item["speed"])%676-338)
        if stage == "answer":
            x = item["target"]
        d.ellipse((x-17,490,x+17,524),GOLD,"white",3)
    if stage == "answer":
        label(d,835,"+1  IF CORRECT",19,MINT)
    else:
        d.rounded_rectangle((58,823,390,835),6,"#343655")
        d.rounded_rectangle((58,823,58+max(2,int(332*(1-t/duration))),835),5,GOLD)
        label(d,829,str(math.ceil(duration-t)),25,GOLD,429)
    return img


def render_game(data, voices=None):
    kind = data["game"]
    if voices is None:
        narrate([HOOKS[kind], OUTRO])
        voices = ["voice0.wav", "voice1.wav"]
    rate = 24000
    audio = array("h")
    cmd = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
           "-s","540x960","-r",str(FPS),"-i","-","-vf","scale=1080:1920",
           "-c:v","libx264","-preset","ultrafast","-crf","18","-pix_fmt","yuv420p","game.mp4"]

    def segment(seconds, picture, voice=None, frequency=None):
        start = len(audio)
        audio.extend(array("h",[0])*(rate*seconds))
        if voice:
            raw = subprocess.check_output(["ffmpeg","-loglevel","error","-i",voice,
                "-ar",str(rate),"-ac","1","-f","s16le","-"])
            speech = array("h",raw)
            if len(speech)>rate*seconds:
                raise ValueError("Voice exceeds available time")
            audio[start:start+len(speech)] = speech
        if frequency:
            for s in range(seconds if frequency==740 else 1):
                for i in range(3000):
                    audio[start+s*rate+i] = int(4200*math.sin(2*math.pi*frequency*i/rate)
                                                 *(1-i/3000)**3)
        static = None if callable(picture) else picture.tobytes()
        for f in range(seconds*FPS):
            proc.stdin.write(static or picture(f/FPS).tobytes())

    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        intro = Image.new("RGB",(540,960),INK)
        d = ImageDraw.Draw(intro)
        label(d,280,"T H R E E   R O U N D S",22,MINT)
        face(d,253,420,82,0,True)
        label(d,590,TITLES[kind],42)
        label(d,670,"Can you score 3 / 3?",26,GOLD)
        segment(4,intro,voices[0])
        for level,item in enumerate(data["rounds"]):
            stages = [("play",7-level),("answer",2)]
            if kind == "memory":
                stages.insert(0,("study",3))
            for stage,duration in stages:
                base = board(kind,level,item,stage)
                segment(duration,lambda t: frame(base,kind,item,stage,t,duration),
                        frequency=1190 if stage=="answer" else 740)
        end = Image.new("RGB",(540,960),INK)
        d = ImageDraw.Draw(end)
        label(d,310,"FINAL SCORE",26,MINT)
        label(d,444,"? / 3",102,GOLD)
        label(d,585,"How many did you get?",31)
        label(d,660,"Replay for another try",21,MINT)
        segment(4,end,voices[1])
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Game rendering failed")
    with wave.open("game.wav","wb") as output:
        output.setparams((1,2,rate,0,"NONE","NONE"))
        output.writeframes(audio.tobytes())
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i","game.mp4","-i","game.wav",
                    "-c:v","copy","-c:a","aac","-movflags","+faststart","short.mp4"],check=True)
