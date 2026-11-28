"""Edit a talking-head video in the kinetic-type template style.

Style taken from examples/kinetic-type-railway: flat green field, heavy
condensed caps in dark teal, a pink underline stroke, and a logo lockup at the
end. Each shot opens on a green word card; the words are placeholders.
"""

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

SOURCE = "out/kinetic-head/source.mp4"
OUT = Path("out/kinetic-head/frames")
FPS = 24
GREEN = (0, 189, 109)
INK = (0, 74, 68)
PINK = (246, 200, 214)
WHITE = (255, 255, 255)
CARD_SECONDS = 0.9

# (source start, duration, word)
SEGMENTS = [
    (0.5, 2.2, "THE IDEA"),
    (14.0, 2.2, "THE WHY"),
    (31.0, 2.2, "THE HOW"),
    (52.0, 2.2, "THE DETAIL"),
    (78.0, 2.2, "THE WORK"),
    (104.0, 2.2, "THE POINT"),
    (136.0, 2.6, "OMNIFRAME"),
]

def font(size, black=True):
    names = ["ariblk.ttf", "arialbd.ttf", "arial.ttf"] if black else ["arial.ttf"]
    for name in names:
        path = Path("C:/Windows/Fonts") / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def word_card(word, size=(1280, 720)):
    width, height = size
    image = Image.new("RGB", size, GREEN)
    draw = ImageDraw.Draw(image)
    face = font(int(height * 0.16))
    box = draw.textbbox((0, 0), word, font=face)
    draw.text(((width - (box[2] - box[0])) / 2 - box[0], height * 0.44), word, font=face, fill=INK)
    bar = int(width * 0.22)
    draw.rectangle([(width - bar) / 2, height * 0.62, (width + bar) / 2, height * 0.62 + 8], fill=PINK)
    return image


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in OUT.glob("f*.png"):
        stale.unlink()
    cards = []
    frames = []
    for index, (start, duration, word) in enumerate(SEGMENTS):
        folder = OUT / ("shot%d" % index)
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % start, "-t", "%.3f" % duration,
            "-i", SOURCE, "-r", str(FPS), "-vf", "scale=1280:720",
            str(folder / "f%05d.png"),
        ], check=True)
        shots = sorted(folder.glob("f*.png"))
        card_frames = int(CARD_SECONDS * FPS)
        for position, path in enumerate(shots):
            if position < card_frames:
                frames.append(word_card(word))
                continue
            with Image.open(path) as source:
                shot = source.convert("RGB")
            shot = ImageEnhance.Contrast(shot).enhance(1.05)
            frames.append(shot)
    for number, image in enumerate(frames):
        image.save(OUT / ("f%05d.png" % number))
    print("frames", len(frames), "seconds", round(len(frames) / float(FPS), 2))

def cut_audio():
    work = Path("out/kinetic-head/audio")
    work.mkdir(parents=True, exist_ok=True)
    target = work / "edited.m4a"
    args = ["ffmpeg", "-y", "-v", "error"]
    for start, duration, word in SEGMENTS:
        args += ["-ss", "%.3f" % start, "-t", "%.3f" % duration, "-i", SOURCE]
    count = len(SEGMENTS)
    chains = []
    labels = []
    for index in range(count):
        chains.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a%d]" % (index, index))
        labels.append("[a%d]" % index)
    graph = ";".join(chains) + ";" + "".join(labels) + "concat=n=%d:v=0:a=1[out]" % count
    args += ["-filter_complex", graph, "-map", "[out]", "-c:a", "aac", "-b:a", "160k", str(target)]
    subprocess.run(args, check=True)
    return target


def encode(audio):
    sys.path.insert(0, "src")
    from omniframe.engines.compositor import Compositor

    pictures = sorted(OUT.glob("f*.png"))
    silent = Path("out/kinetic-head/kinetic-head-silent.mp4")
    Compositor().frames_to_video(pictures, str(silent), fps=FPS, preset="h264")
    final = Path("out/kinetic-head/kinetic-head-edited.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(silent), "-i", str(audio),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(final),
    ], check=True)
    print("edited", final, round(final.stat().st_size / 1048576.0, 2), "MB")


build()
encode(cut_audio())
