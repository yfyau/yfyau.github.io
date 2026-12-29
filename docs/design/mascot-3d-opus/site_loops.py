"""Build the homepage off-duty loops and stills from the accepted renders (run from the repo root)."""
from PIL import Image, ImageSequence

SRC = "docs/design/mascot-3d-opus/"
OUT = "public/v2/mascot/"
SIZE = 768
QUALITY = {"parry": 68}


def square_parry(frame):
    # Keep both fighters' full width; extend the flat sky and floor rows to make a square.
    frame = frame.crop((30, 0, frame.width, frame.height))  # the blade reaches the right edge
    w, h = frame.size
    top = int((w - h) * 0.7)
    out = Image.new("RGB", (w, w))
    out.paste(frame.crop((0, 0, w, 1)).resize((w, top)), (0, 0))
    out.paste(frame, (0, top))
    out.paste(frame.crop((0, h - 1, w, h)).resize((w, w - top - h)), (0, top + h))
    return out


# name: (source, transform, frame used for the reduced-motion still)
LOOPS = {
    "snowboard-carve": ("snowboard/carve/final4/carve.webp", None, 0),
    "parry": ("gaming/swordsman-v9-final/hd/loop-hd-fast2.webp", square_parry, 42),
    "latte": ("barista/pour.webp", None, -1),
}

for name, (source, transform, still) in LOOPS.items():
    frames, durations = [], []
    for frame in ImageSequence.Iterator(Image.open(SRC + source)):
        frame.load()
        durations.append(frame.info["duration"])
        rgb = frame.convert("RGB")
        if transform:
            rgb = transform(rgb)
        frames.append(rgb.resize((SIZE, SIZE), Image.LANCZOS))
    frames[0].save(OUT + f"bee-{name}-loop.webp", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, quality=QUALITY.get(name, 80), method=4)
    frames[still].save(OUT + f"bee-{name}-still.webp", quality=88, method=6)
    print(name, len(frames), "frames", sum(durations), "ms")
