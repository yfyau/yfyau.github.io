"""Build the homepage off-duty loops and stills from the accepted renders (run from the repo root)."""
from PIL import Image, ImageSequence

SRC = "docs/design/mascot-3d-opus/"
OUT = "public/v2/mascot/"
W, H = 924, 693  # 4:3, the shape of the interest card
QUALITY = {"parry": 68}


def trim(frame):
    # Wider than 4:3 is needed: take an equal sliver off the top and bottom, never the sides.
    cut = (frame.height - frame.width * H // W) // 2
    return frame.crop((0, cut, frame.width, cut + frame.width * H // W))


def widen(frame):
    # Square scenes: keep the whole frame and continue the backdrop sideways.
    frame = frame.resize((H, H), Image.LANCZOS)
    left = (W - H) // 2
    out = Image.new("RGB", (W, H))
    out.paste(frame.crop((0, 0, 1, H)).resize((left, H)), (0, 0))
    out.paste(frame, (left, 0))
    out.paste(frame.crop((H - 1, 0, H, H)).resize((W - left - H, H)), (left + H, 0))
    return out


# name: (source, transform, frame used for the reduced-motion still)
LOOPS = {
    "snowboard-carve": ("snowboard/carve/final5-backdrop/carve-wide.webp", trim, 0),
    "parry": ("gaming/swordsman-v11-plaid/hd/loop-hd.webp", trim, 42),
    "latte": ("barista/pour.webp", widen, -1),
}

for name, (source, transform, still) in LOOPS.items():
    frames, durations = [], []
    for frame in ImageSequence.Iterator(Image.open(SRC + source)):
        frame.load()
        durations.append(frame.info["duration"])
        rgb = frame.convert("RGB")
        if transform:
            rgb = transform(rgb)
        frames.append(rgb if rgb.size == (W, H) else rgb.resize((W, H), Image.LANCZOS))
    frames[0].save(OUT + f"bee-{name}-loop.webp", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, quality=QUALITY.get(name, 80), method=4)
    frames[still].save(OUT + f"bee-{name}-still.webp", quality=88, method=6)
    print(name, len(frames), "frames", sum(durations), "ms")
