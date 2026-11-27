"""Render a narrated 16:9 SaaS explainer from the captured Three.js app."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
from textwrap import wrap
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
EDGE = "#39465f"
FONT = "/usr/share/fonts/truetype/dejavu/"


@dataclass(frozen=True)
class Shot:
    title: tuple
    voice: str
    mode: str
    feature: str


SHOTS = (
    Shot(("See where your fleet is headed.",),
         "Meet Borough Signal. Replay a New York City delivery and follow the vehicle from street level.",
         "drive", "FLEET NAVIGATION"),
    Shot(("See the next turn before you reach it.",),
         "The highlighted lane marks the path ahead. As the vehicle moves, the turn card updates and the trip panel counts down the estimated arrival time.",
         "guidance", "TURN GUIDANCE"),
    Shot(("See the entire route.",),
         "Switch to route view to see the full trip. Both views follow the same vehicle.",
         "overview", "ROUTE OVERVIEW"),
    Shot(("NYC streets.", "Simulated fleet."),
         "The streets come from New York City Open Data. Traffic and the city scene are simulated. A trained model estimates trip duration.",
         "data", "DATA AND ETA"),
    Shot(("What would your", "fleet look like?"),
         "Try the offline demo. Need a fleet dashboard or a delivery time prototype? Work with Zubair.",
         "outro", "TRY THE DEMO"),
)

def call(*command):
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)


@lru_cache
def font(size, kind="bold"):
    files = {"bold": "DejaVuSans-Bold.ttf", "regular": "DejaVuSans.ttf", "mono": "DejaVuSansMono.ttf"}
    return ImageFont.truetype(FONT + files[kind], size)


def background():
    image = Image.new("RGB", SIZE)
    draw = ImageDraw.Draw(image)
    for y in range(SIZE[1]):
        ratio = y / SIZE[1]
        draw.line((0, y, SIZE[0], y), fill=(int(13+6*ratio), int(17+9*ratio), int(29+15*ratio)))
    return image


def framed(canvas, shot, box, radius=13):
    left, top, width, height = box
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((left-3, top-3, left+width+3, top+height+3), radius=radius+2, fill="#20293c", outline=EDGE)
    copy = ImageOps.fit(shot, (width,height), Image.Resampling.LANCZOS)
    mask = Image.new("L", (width,height))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,width-1,height-1), radius=radius, fill=255)
    canvas.paste(copy, (left,top), mask)


def timestamp(seconds):
    millis = round(seconds * 1000)
    return f"{millis//3600000:02d}:{millis//60000%60:02d}:{millis//1000%60:02d},{millis%1000:03d}"


def frame(shot, progress, assets, base):
    canvas = base.copy()
    draw = ImageDraw.Draw(canvas)
    if shot.mode in ("drive", "guidance", "overview"):
        # Actual browser footage fills the frame. Keep the caption below the dashboard.
        if shot.mode == "overview":
            still = assets["overview"]
        else:
            frames = assets["replay"]
            cut = max(12, len(frames)*2//5)
            start, stop = (0,cut) if shot.mode == "drive" else (cut,len(frames))
            still = frames[min(stop-1, start+int(progress*(stop-start)))]
        canvas.paste(still.resize(SIZE, Image.Resampling.LANCZOS), (0,0))
        draw.rounded_rectangle((49, 648, 1231, 701), radius=11, fill="#192238", outline=EDGE, width=1)
        draw.text((66, 658), shot.feature, font=font(11,"mono"), fill=MINT)
        draw.text((66, 672), shot.title[0], font=font(20), fill=WHITE)
        draw.rounded_rectangle((1046, 675, 1206, 678), radius=2, fill=EDGE)
        draw.rounded_rectangle((1046, 675, 1046+round(160*progress), 678), radius=1, fill=MINT)
        return canvas

    draw.rounded_rectangle((52, 44, 87, 79), radius=8, fill=MINT)
    for x,y,h in [(62,58,10),(68,54,16),(74,60,8)]:
        draw.line((x,y+h,x+4,y), fill=INK, width=3)
    draw.text((100, 50), "BoroughSignal", font=font(22), fill=WHITE)
    draw.text((53, 146), shot.feature, font=font(13,"mono"), fill=MINT)
    for i, line in enumerate(shot.title):
        draw.text((52, 170+i*64), line, font=font(55), fill=WHITE if not i else MINT)

    if shot.mode == "outro":
        framed(canvas, assets["closeup"], (609, 153, 618, 382))
        draw.rounded_rectangle((54,358,544,428), radius=10, fill=MINT)
        draw.text((72,376), "zubairhussain.xyz", font=font(30), fill=INK)
        draw.text((54,454), "Fleet dashboards and delivery ETA prototypes", font=font(18,"regular"), fill=MUTED)
    else:
        items = (("136,825", "NYC road parts"), ("6,000", "Simulated trips"), ("240,000", "GPS-like observations"))
        for i, (value,label) in enumerate(items):
            x = 53 + i*393
            draw.rounded_rectangle((x,351,x+375,534), radius=14, fill="#202a3f", outline=EDGE, width=2)
            draw.text((x+23,380), value, font=font(54), fill=MINT)
            draw.text((x+24,468), label, font=font(20,"regular"), fill=WHITE)
        draw.text((53,566), "Road geometry from NYC Open Data", font=font(17,"mono"), fill=MUTED)
    draw.rectangle((53,671,1227,672), fill=EDGE)
    draw.rectangle((53,671,53+round(1174*progress),673), fill=MINT)
    return canvas


def render(captures, output, captions):
    base = background()
    screenshots = sorted(captures.glob("replay-*.jpg"))
    if len(screenshots) < 10:
        raise ValueError("Capture the Three.js replay before rendering")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        replay = [Image.open(file).convert("RGB") for file in screenshots]
        closeup = replay[len(replay)//7].crop((59,198,1060,716))
        assets = {"closeup":closeup, "overview":Image.open(captures/"route-view.png").convert("RGB"),
                  "replay":replay}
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
                                        "-threads","2","-preset","fast","-crf","18","-pix_fmt","yuv420p",
                                        "-c:a","aac","-b:a","128k",str(part)],stdin=subprocess.PIPE)
            for position in range(count):
                image = frame(shot,position/max(1,count-1),assets,base)
                encoder.stdin.write(image.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("Video encoder failed")
            parts.append(f"file '{part}'")
            subtitle = "\n".join(wrap(shot.voice, 59))
            cues.append(f"{index+1}\n{timestamp(elapsed+.25)} --> {timestamp(elapsed+.25+speech_duration)}\n{subtitle}\n")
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
