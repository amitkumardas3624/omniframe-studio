"""Edit a normal talking-head video with the OmniFrame pipeline.

The edit is a real one, not a trim:
  * a hook card in our own type before the first word of the source,
  * jump cuts on a beat grid, so the dead air between takes is dropped,
  * a punch-in on some shots,
  * a lower third naming the channel on the first live shot,
  * a light grade so the cut looks produced rather than raw,
  * an end card with our mark.
Every frame is written by this script; the audio is cut to the same beats and
muxed back afterwards, so the result is a real edit of the original, not a
re-encode of the same timeline.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

SOURCE = "out/ref/normal-Ei0C_QlWFac.mp4"
OUT = Path("out/edit/frames")
FPS = 24
BG = (10, 14, 23)
ACCENT = (0, 212, 170)
FG = (232, 234, 237)

# (source start, duration) - the jump cuts, on a 2 second grid.
SEGMENTS = [
    (0.6, 1.9),
    (3.1, 1.9),
    (5.6, 1.9),
    (8.2, 2.1),
    (10.9, 2.1),
    (13.4, 2.1),
    (16.0, 2.3),
]
# Shots that get a punch in, by segment index.
PUNCH = {2: 1.10, 4: 1.14, 6: 1.08}
HOOK_SECONDS = 1.8
END_SECONDS = 2.6


def font(size, black=True):
    names = ["ariblk.ttf", "arialbd.ttf", "arial.ttf"] if black else ["arial.ttf", "ariali.ttf"]
    for name in names:
        path = Path("C:/Windows/Fonts") / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def centered(draw, text, y, face, fill, width):
    box = draw.textbbox((0, 0), text, font=face)
    draw.text(((width - (box[2] - box[0])) / 2 - box[0], y), text, font=face, fill=fill)


def hook_card(width, height):
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, 26, height], fill=ACCENT)
    centered(draw, "TALKING HEAD,", 210, font(86), FG, width)
    centered(draw, "EDITED", 300, font(86), ACCENT, width)
    centered(draw, "cut on the beat with OmniFrame Studio", 430, font(30, False), (140, 152, 165), width)
    return image


def end_card(width, height):
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([width / 2 - 62, 210, width / 2 + 62, 334], radius=18, fill=ACCENT)
    draw.polygon([(width / 2 - 18, 244), (width / 2 + 24, 272), (width / 2 - 18, 300)], fill=BG)
    centered(draw, "OmniFrame Studio", 372, font(58), FG, width)
    centered(draw, "frame accurate - agent driven", 452, font(28, False), (140, 152, 165), width)
    return image


def lower_third(image):
    draw = ImageDraw.Draw(image)
    draw.rectangle([70, 540, 70 + 22, 540 + 92], fill=ACCENT)
    draw.text((112, 552), "OMNIFRAME STUDIO", font=font(34), fill=FG)
    draw.text((112, 592), "talking head, cut on the beat", font=font(22, False), fill=(170, 180, 190))
    return image

def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in OUT.glob("f*.png"):
        stale.unlink()

    # 1. pull the source segments out as frame sequences
    shot_dirs = []
    for index, (start, duration) in enumerate(SEGMENTS):
        target = OUT / f"shot{index}"
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{duration:.3f}",
            "-i", SOURCE, "-r", str(FPS), "-vf", "scale=1280:720",
            str(target / "f%05d.png"),
        ], check=True)
        shot_dirs.append(sorted(target.glob("f*.png")))
    print("segments", [len(frames) for frames in shot_dirs])

    # 2. lay the cut together, with the cards around the live shots
    frames = []

    hook = []
    for _ in range(int(HOOK_SECONDS * FPS)):
        hook.append("HOOK")
    tail = []
    for _ in range(int(END_SECONDS * FPS)):
        tail.append("END")

    plan = hook
    for index, frames_in in enumerate(shot_dirs):
        plan.extend([("SHOT", index, path) for path in frames_in])
    plan.extend(tail)

    for step in plan:
        if step == "HOOK":
            frames.append(hook_card(1280, 720))
            continue
        if step == "END":
            frames.append(end_card(1280, 720))
            continue
        kind, index, path = step
        with Image.open(path) as source:
            shot = source.convert("RGB")
        scale = PUNCH.get(index, 1.0)
        if scale > 1.0:
            crop_width = int(1280 / scale)
            crop_height = int(720 / scale)
            left = (1280 - crop_width) // 2
            top = int((720 - crop_height) * 0.28)
            shot = shot.crop((left, top, left + crop_width, top + crop_height))
            shot = shot.resize((1280, 720), Image.LANCZOS)
        shot = ImageEnhance.Contrast(shot).enhance(1.06)
        shot = ImageEnhance.Color(shot).enhance(1.10)
        if kind == "SHOT" and index == 0 and len(frames) % FPS < 18:
            shot = lower_third(shot)
        frames.append(shot)

    for number, image in enumerate(frames):
        image.save(OUT / f"f{number:05d}.png")
    print("frames", len(frames), "seconds", round(len(frames) / float(FPS), 2))

def cut_audio_one_pass():
    """Cut the audio to the same beats as the picture, in one pass."""

    work = Path("out/edit/audio")
    work.mkdir(parents=True, exist_ok=True)
    target = work / "edited.m4a"

    args = ["ffmpeg", "-y", "-v", "error"]
    args += ["-f", "lavfi", "-t", f"{HOOK_SECONDS:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    for start, duration in SEGMENTS:
        args += ["-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", SOURCE]
    args += ["-f", "lavfi", "-t", f"{END_SECONDS:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]

    count = len(SEGMENTS) + 2
    chains = []
    labels = []
    for index in range(count):
        chains.append(f"[{index}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a{index}]")
        labels.append(f"[a{index}]")
    graph = ";".join(chains) + ";" + "".join(labels) + f"concat=n={count}:v=0:a=1[out]"

    args += ["-filter_complex", graph, "-map", "[out]", "-c:a", "aac", "-b:a", "160k", str(target)]
    subprocess.run(args, check=True)
    print("audio", target, round(target.stat().st_size / 1048576.0, 2), "MB")
    return target


def encode_and_mux(audio):
    sys.path.insert(0, "src")
    from omniframe.engines.compositor import Compositor

    frames = sorted(OUT.glob("f*.png"))
    silent = Path("out/edit/normal-edited-silent.mp4")
    silent.parent.mkdir(parents=True, exist_ok=True)
    Compositor().frames_to_video(frames, str(silent), fps=FPS, preset="h264")
    final = Path("out/edit/normal-edited.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(silent), "-i", str(audio),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(final),
    ], check=True)
    print("edited", final, round(final.stat().st_size / 1048576.0, 2), "MB")
    return final


audio = cut_audio_one_pass()
encode_and_mux(audio)
