"""Render a narrated 16:9 SaaS explainer from the captured Three.js app."""
import argparse
from dataclasses import dataclass
from pathlib import Path
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = (1280, 720)
FPS = 24
INK = "#0b1720"
MINT = "#98fac6"
WHITE = "#edf7f5"
MUTED = "#a7bec0"
EDGE = "#355460"
FONT = "/usr/share/fonts/truetype/dejavu/"


@dataclass(frozen=True)
class Shot:
    title: tuple
    voice: str
    mode: str
    feature: str


SHOTS = (
    Shot(("See the route.", "Know the ETA."),
         "A vehicle dot tells you where it is. Borough Signal shows where it is going, and when it could arrive.",
         "hero", "NYC FLEET TRACKING"),
    Shot(("Pick a borough.", "Play the delivery."),
         "Choose a New York borough and route. Start the replay, then follow the vehicle as it moves through the city.",
         "replay", "INTERACTIVE THREE D REPLAY"),
    Shot(("Real roads.", "Simulated trips."),
         "New York City open data provides the street geometry. Borough Signal adds six thousand synthetic trips and two hundred forty thousand GPS observations.",
         "data", "DATASET PREVIEW"),
    Shot(("From route replay", "to a live map."),
         "Rust serves the position stream. Three J S draws the scene. A fitted model estimates the travel time before the trip starts.",
         "stack", "HOW IT WORKS"),
    Shot(("14.9 seconds", "average ETA error."),
         "On held-out simulated trips, average error fell from nearly twenty nine seconds to under fifteen. The release includes the notebook and model.",
         "metrics", "HELD-OUT SIMULATION"),
    Shot(("What would your", "fleet look like?"),
         "Try the Borough Signal demo. Need a tracking dashboard or an arrival time prototype for your fleet? Work with Zubair.",
         "outro", "WORK WITH ZUBAIR"),
)


def call(*command):
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)


def font(size, kind="bold"):
    files = {"bold": "DejaVuSans-Bold.ttf", "regular": "DejaVuSans.ttf", "mono": "DejaVuSansMono.ttf"}
    return ImageFont.truetype(FONT + files[kind], size)


def background():
    image = Image.new("RGB", SIZE)
    draw = ImageDraw.Draw(image)
    for y in range(SIZE[1]):
        t = y / SIZE[1]
        draw.line((0,y,SIZE[0],y),fill=(int(12+7*t),int(24+13*t),int(34+13*t)))
    for x in range(40,SIZE[0],56):
        for y in range(30,SIZE[1],56):
            draw.ellipse((x,y,x+1,y+1),fill="#29434c")
    return image


def framed(canvas, shot, box, radius=12):
    left, top, width, height = box
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((left-5,top-5,left+width+5,top+height+5), radius=radius+3, fill="#0a1119", outline=EDGE, width=2)
    copy = ImageOps.fit(shot,(width,height),Image.Resampling.LANCZOS)
    mask = Image.new("L",(width,height))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,width-1,height-1),radius=radius,fill=255)
    canvas.paste(copy,(left,top),mask)


def timestamp(seconds):
    millis = round(seconds * 1000)
    return f"{millis//3600000:02d}:{millis//60000%60:02d}:{millis//1000%60:02d},{millis%1000:03d}"


def frame(shot, progress, assets, base):
    canvas = base.copy()
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((53,42,88,77),radius=8,outline="#72ae9a",width=2)
    draw.text((62,45),"B",font=font(22),fill=MINT)
    draw.ellipse((78,48,82,52),fill=MINT)
    draw.text((103,48),"BoroughSignal",font=font(21),fill=WHITE)
    draw.text((54,139),shot.feature,font=font(14,"mono"),fill=MINT)
    title_y = 166
    if shot.mode == "replay":
        draw.text((53,99),"Pick a borough. Play the delivery.",font=font(43),fill=WHITE)
    else:
        for line in shot.title:
            draw.text((52,title_y),line,font=font(56 if shot.mode != "stack" else 52),
                      fill=WHITE if title_y == 166 else MINT)
            title_y += 66

    if shot.mode in {"hero", "outro"}:
        framed(canvas,assets["manhattan"],(607,153,620,340))
        if shot.mode == "hero":
            draw.text((54,354),"New York City",font=font(24),fill=WHITE)
            draw.text((55,392),"Five boroughs   /   One interactive pilot",font=font(16,"mono"),fill=MUTED)
        else:
            draw.rounded_rectangle((53,356,550,427),radius=11,fill=MINT)
            draw.text((75,374),"zubairhussain.xyz",font=font(31),fill=INK)
            draw.text((54,454),"Fleet dashboards and delivery ETA prototypes",font=font(19,"regular"),fill=MUTED)
    elif shot.mode == "replay":
        index = min(len(assets["replay"])-1,max(0,int(progress * len(assets["replay"]))))
        framed(canvas,assets["replay"][index],(64,183,1152,445))
    elif shot.mode == "data":
        for i,(value,label) in enumerate((("136,825","Normalized road parts"),("6,000","Synthetic trips"),("240,000","GPS-like observations"))):
            x = 54 + i * 396
            draw.rounded_rectangle((x,358,x+374,530),radius=14,fill="#132b36",outline=EDGE,width=2)
            draw.text((x+23,386),value,font=font(55),fill=MINT)
            draw.text((x+24,466),label,font=font(21,"regular"),fill=WHITE)
        draw.text((54,551),"Street geometry from NYC Open Data",font=font(17,"mono"),fill=MUTED)
    elif shot.mode == "stack":
        for i,(value,label) in enumerate((("Rust","Position stream"),("Three.js","3D street scene"),("ETA model","Predicted trip duration"))):
            x = 54 + i * 397
            draw.rounded_rectangle((x,356,x+375,518),radius=14,fill="#142b36",outline=EDGE,width=2)
            draw.text((x+22,386),value,font=font(35),fill=MINT)
            draw.text((x+23,454),label,font=font(21,"regular"),fill=WHITE)
    elif shot.mode == "metrics":
        for i,(label,value,color) in enumerate((("Route-median baseline",28.67,"#b3c1c5"),("BoroughSignal model",14.89,MINT))):
            y = 354 + i * 114
            draw.text((54,y),label,font=font(19,"regular"),fill=WHITE)
            draw.rounded_rectangle((54,y+36,886,y+60),radius=11,fill="#283e46")
            width = max(24,int(value/30*832*min(1,progress*3+.1)))
            draw.rounded_rectangle((54,y+36,54+width,y+60),radius=11,fill=color)
            draw.text((914,y+24),f"{value:.2f} s",font=font(32),fill=color)
        draw.text((54,590),"875 test trips  /  Both metrics on simulated trips",font=font(16,"mono"),fill=MUTED)
    draw.rectangle((53,672,1227,673),fill=EDGE)
    draw.rectangle((53,672,53+round(1174*progress),674),fill=MINT)
    return canvas


def render(captures, output, captions):
    base = background()
    screenshots = sorted(captures.glob("replay-*.png"))
    if len(screenshots) < 10:
        raise ValueError("Capture the Three.js replay before rendering")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        assets = {"manhattan": Image.open(captures/"manhattan.png").convert("RGB").crop((58,308,944,781)),
                  "replay": [Image.open(file).convert("RGB") for file in screenshots]}
        parts, cues, elapsed = [], [], 0.0
        for index, shot in enumerate(SHOTS):
            text_path = work / f"voice-{index}.txt"
            audio_path = work / f"voice-{index}.wav"
            text_path.write_text(shot.voice)
            call("ffmpeg","-loglevel","error","-y","-f","lavfi","-i",f"flite=textfile={text_path}:voice=slt",
                 "-ar","48000",str(audio_path))
            with wave.open(str(audio_path),"rb") as voice:
                speech_duration = voice.getnframes()/voice.getframerate()
            count = round((speech_duration+.85)*FPS)
            seconds = count/FPS
            part = work / f"part-{index}.mp4"
            encoder = subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                                        "-s","1280x720","-r",str(FPS),"-i","-","-i",str(audio_path),
                                        "-af","adelay=250:all=1,apad","-t",str(seconds),"-c:v","libx264",
                                        "-threads","2","-preset","fast","-crf","21","-pix_fmt","yuv420p",
                                        "-c:a","aac","-b:a","128k",str(part)],stdin=subprocess.PIPE)
            for position in range(count):
                image = frame(shot,position/max(1,count-1),assets,base)
                encoder.stdin.write(image.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("Video encoder failed")
            parts.append(f"file '{part}'")
            cues.append(f"{index+1}\n{timestamp(elapsed+.25)} --> {timestamp(elapsed+.25+speech_duration)}\n{shot.voice}\n")
            elapsed += seconds
        index_file = work / "segments.txt"
        index_file.write_text("\n".join(parts)+"\n")
        captions.write_text("\n".join(cues))
        call("ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",str(index_file),"-i",str(captions),
             "-c:v","copy","-c:a","copy","-c:s","mov_text","-metadata:s:s:0","language=eng","-movflags","+faststart",str(output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--captions",type=Path,required=True)
    options = parser.parse_args()
    render(options.captures,options.out,options.captions)
