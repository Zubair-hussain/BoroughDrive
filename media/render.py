"""Render a silent 1080p product film using screenshots captured by tests/browser.py."""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = (1920, 1080)
FPS = 24
RED = "#cf2439"
INK = "#171c26"
MUTED = "#51596a"
STUDIO = "#f7f7f6"
DARK = "#111520"
FONT_ROOT = Path("/usr/share/fonts/truetype/liberation")

# Shot bounds also define the timing of the optional transcript captions.
SHOTS = (
    ("traffic-hero", 96, "BoroughSignal. NYC fleet navigation."),
    ("traffic", 168, "Traffic view shows the vehicle, nearby simulated traffic and the planned lane."),
    ("drive", 132, "City view follows the same vehicle through a 3D streetscape."),
    ("view", 108, "Route view shows the full trip and the remaining distance."),
    ("end", 96, "Explore BoroughSignal at zubairhussain.xyz."),
)


@lru_cache
def font(size, bold=False):
    name = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
    return ImageFont.truetype(str(FONT_ROOT / name), size)


@lru_cache(maxsize=5)
def source(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def text(draw, point, value, size, color, bold=False, centered=False):
    draw.text(point, value, font=font(size, bold), fill=color, anchor="mt" if centered else "lt")


def nameplate(draw, x=82, y=66):
    draw.rounded_rectangle((x, y, x+42, y+42), radius=8, fill=RED)
    for x1, y1, x2, y2 in ((12,30,18,17), (19,32,25,12), (26,27,32,18)):
        draw.line((x+x1,y+y1,x+x2,y+y2), fill=STUDIO, width=3)
    text(draw, (x+55,y+8), "BoroughSignal", 28, INK, True)


def frame_app(image, path, left, top, width):
    height = width * 9 // 16
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((left-13,top-13,left+width+13,top+height+13),radius=23,fill="#252936")
    image.paste(source(path).resize((width,height), Image.Resampling.LANCZOS),(left,top))


def intro(path):
    image = Image.new("RGB", SIZE, STUDIO)
    scene = source(path).crop((59,250,1059,694))
    image.paste(ImageOps.fit(scene, (1920,775), Image.Resampling.LANCZOS, centering=(.5,.60)),(0,0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0,0,1920,5),fill=RED)
    draw.rectangle((82,844,138,851),fill=RED)
    text(draw,(80,878),"BoroughSignal",96,INK,True)
    text(draw,(1240,917),"NYC FLEET NAVIGATION",32,MUTED,True)
    return image


def feature(path, kind):
    light = kind == "traffic"
    image = Image.new("RGB", SIZE, STUDIO if light else DARK)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0,0,1920,5),fill=RED)
    frame_app(image, path, 555, 187, 1284)
    if light:
        nameplate(draw)
    label, headline, description = {
        "traffic": ("TRAFFIC VIEW", ("See the", "lane ahead."), ("Nearby vehicles", "and the planned path")),
        "drive": ("CITY VIEW", ("Follow", "every turn."), ("Named streets and", "a rotating 3D camera")),
        "view": ("ROUTE VIEW", ("See the", "whole trip."), ("Remaining distance", "and estimated arrival")),
    }[kind]
    text(draw, (82,341), label, 24, RED if light else "#ff7a86", True)
    ink = INK if light else "#f6f7fa"
    muted = MUTED if light else "#c2cbdb"
    for index,line in enumerate(headline):
        text(draw, (78,405+79*index), line, 78, ink, True)
    for index,line in enumerate(description):
        text(draw, (83,617+40*index), line, 31, muted)
    return image


def close():
    image = Image.new("RGB", SIZE, STUDIO)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0,0,1920,5),fill=RED)
    draw.rectangle((932,320,988,328),fill=RED)
    text(draw, (960,397), "BoroughSignal", 112, INK, True, centered=True)
    text(draw, (960,543), "3D fleet navigation", 43, MUTED, centered=True)
    draw.rounded_rectangle((747,644,1173,724),radius=8,fill="#222733")
    text(draw, (960,670), "zubairhussain.xyz", 33, STUDIO, True, centered=True)
    return image


def timestamp(frame):
    ms = (frame * 1000 + FPS // 2) // FPS
    return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"


def render(captures, output, captions):
    paths = {name: sorted(captures.glob(f"{name}-*.jpg")) for name in ("traffic","drive","view")}
    if any(len(items) < 2 for items in paths.values()):
        raise ValueError("Capture each camera with tests/browser.py --capture before rendering.")

    commands = [
        "ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
        "-s","1920x1080","-r",str(FPS),"-i","-","-an","-c:v","libx264","-threads","4",
        "-preset","fast","-crf","21","-pix_fmt","yuv420p","-movflags","+faststart",str(output),
    ]
    subtitles = []
    elapsed = 0
    with subprocess.Popen(commands, stdin=subprocess.PIPE) as encoder:
        for number,(kind,count,caption) in enumerate(SHOTS,1):
            if kind == "end":
                frames = [None]
            elif kind == "traffic-hero":
                frames = paths["traffic"][:32]
            elif kind == "traffic":
                frames = paths["traffic"][32:]
            else:
                frames = paths[kind]
            last = -1
            for frame in range(count):
                sample = frame * (len(frames)-1) // (count-1)
                if sample != last:
                    if kind == "end":
                        image = close()
                    elif kind == "traffic-hero":
                        image = intro(frames[sample])
                    else:
                        image = feature(frames[sample], kind)
                    encoded = image.tobytes()
                    last = sample
                encoder.stdin.write(encoded)
            subtitles.append(f"{number}\n{timestamp(elapsed)} --> {timestamp(elapsed+count)}\n{caption}\n")
            elapsed += count
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    captions.write_text("\n".join(subtitles))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--captions",type=Path,required=True)
    options = parser.parse_args()
    render(options.captures,options.out,options.captions)
