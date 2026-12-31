"""Build the site's off-duty videos and the coding still and loop from their masters (Windows, from the repo root).

    python -B docs/design/mascot-3d-opus/site_videos.py OUT_DIR          everything
    python -B docs/design/mascot-3d-opus/site_videos.py OUT_DIR coding   only the coding still and loop

Writes bee-{latte,snowboard-carve,parry}-loop.mp4, bee-coding-still.webp and bee-coding-loop.webp to
OUT_DIR, with scratch frames in OUT_DIR/work. Compare them before copying them over public/v2/mascot/.
It never reads public/, so rebuilding does not recompress an earlier result.
The other stills come from site_loops.py; this script does not touch them.

Needs Python with Pillow, and for the videos Blender for its built-in FFmpeg (set BLENDER to use another
copy). Accepted 2026-12-31 with Pillow 12.2.0 and Blender 5.2.6 LTS. The same versions rebuild the WebPs
byte for byte, and the MP4s except for the encoding time Blender writes into them.
"""
import hashlib
import io
import json
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 924, 692  # H.264 needs even sides, so the videos drop the last row of the 693px stills.

# The coding still and loop come from the accepted v9 render: 90 transparent 1440px frames at 25 fps,
# made by coding/v9/hd/render.py. The checksum covers all of them in order.
CODING_FRAMES = os.path.join(HERE, "coding", "v9", "hd", "frames")
CODING_SHA256 = "c16384596388308d46d1ac53db5ac01942f70b903e0142a9d384a877f5a77b97"
CODING_SIZE, CODING_SCALE = 1088, 1.05  # The page shows 544 CSS px. The scale is on top of 1088 / 1440.
CODING_SHIFT = (-22, -30)  # Puts the desk and the bee where the previous picture had them.
OUTLINE_ROWS = 550  # Of the scaled frame: the bee above the desk, with no floor shadow.
FRAME_MS = 40
# Moving areas in 1440px render coordinates. Everything else is frame 0 throughout.
HEAD_AREA = [(330, 50), (980, 50), (980, 600), (868, 612), (770, 690), (420, 690), (330, 560)]
HANDS_AREA = [(480, 700), (770, 690), (868, 612), (990, 640), (1010, 800), (640, 860), (480, 780)]
FAR_HAND_AREA = [(795, 640), (1010, 640), (1010, 800), (795, 760)]
EYES_AREA = [(588, 445), (875, 430), (875, 560), (588, 560)]
# The head only drifts by about a pixel per tenth of a second, and each new head costs 18 KB, so it is
# held: (first frame, frame shown, never one with closed eyes). Hands and the blink play every frame.
HEAD_HOLDS = [(0, 0), (3, 6), (13, 16), (20, 25), (30, 32), (35, 37), (40, 42), (45, 47),
              (50, 52), (54, 55), (57, 58), (61, 66), (69, 70), (72, 73), (76, 78), (87, 88)]
BLINK = range(61, 66)


def write_frames(work):
    from PIL import Image, ImageSequence

    # Share the sources and framing with site_loops.py, but stop before the part that writes files.
    with open(os.path.join(HERE, "site_loops.py")) as f:
        code = f.read()
    site = {}
    exec(code[:code.index("\nfor name")], site)

    jobs = []
    for name, (source, transform, _still) in site["LOOPS"].items():
        folder = os.path.join(work, name)
        os.makedirs(folder, exist_ok=True)
        durations = []
        for i, frame in enumerate(ImageSequence.Iterator(Image.open(site["SRC"] + source))):
            frame.load()
            durations.append(frame.info["duration"])
            rgb = transform(frame.convert("RGB"))
            if rgb.size != (site["W"], site["H"]):
                rgb = rgb.resize((site["W"], site["H"]), Image.LANCZOS)
            rgb.crop((0, 0, W, H)).save(os.path.join(folder, f"{i:04d}.png"))
        fps, timeline = video_timeline(durations)
        jobs.append({"name": name, "fps": fps, "timeline": timeline})
        print(name, len(durations), "frames", sum(durations), "ms ->", len(timeline), "at", fps, "fps")
    with open(os.path.join(work, "jobs.json"), "w") as f:
        json.dump(jobs, f)
    return [job["name"] for job in jobs]


def video_timeline(durations):
    """Frame rate, and the source frame to show at each video frame."""
    if len(set(durations)) == 1 and 1000 % durations[0] == 0:
        return 1000 // durations[0], list(range(len(durations)))
    # Variable timing: sample the source at 60 fps by its running time.
    fps, timeline, ends, src = 60, [], [], 0
    for d in durations:
        ends.append((ends[-1] if ends else 0) + d)
    for k in range(round(ends[-1] * fps / 1000)):
        while src < len(ends) - 1 and (k + 0.5) * 1000 / fps >= ends[src]:
            src += 1
        timeline.append(src)
    return fps, timeline


def encode_in_blender(work):
    import bpy

    with open(os.path.join(work, "jobs.json")) as f:
        jobs = json.load(f)
    for job in jobs:
        files = [f"{i:04d}.png" for i in job["timeline"]]
        scene = bpy.data.scenes.new(job["name"])
        strips = scene.sequence_editor_create().strips
        strip = strips.new_image(job["name"], os.path.join(work, job["name"], files[0]), 1, 1)
        for name in files[1:]:
            strip.elements.append(name)
        strip.frame_final_duration = len(files)
        scene.frame_start, scene.frame_end = 1, len(files)
        scene.view_settings.view_transform = "Standard"
        render = scene.render
        render.fps = job["fps"]
        render.resolution_x, render.resolution_y, render.resolution_percentage = W, H, 100
        render.image_settings.media_type = "VIDEO"
        render.image_settings.file_format = "FFMPEG"
        ffmpeg = render.ffmpeg
        ffmpeg.format, ffmpeg.codec, ffmpeg.audio_codec = "MPEG4", "H264", "NONE"
        ffmpeg.constant_rate_factor, ffmpeg.ffmpeg_preset, ffmpeg.gopsize = "HIGH", "BEST", 250
        render.filepath = os.path.join(work, job["name"] + ".mp4")
        bpy.ops.render.render(animation=True, scene=scene.name)


def boxes(data, start, end):
    while start < end:
        size, kind = struct.unpack(">I4s", data[start:start + 8])
        head = 8
        if size == 1:
            size, head = struct.unpack(">Q", data[start + 8:start + 16])[0], 16
        elif size == 0:
            size = end - start
        yield kind, start, head, size
        start += size


def shift_offsets(moov, start, end, by):
    for kind, at, head, size in boxes(moov, start, end):
        if kind in (b"moov", b"trak", b"mdia", b"minf", b"stbl"):
            shift_offsets(moov, at + head, at + size, by)
        elif kind in (b"stco", b"co64"):
            fmt, width = (">I", 4) if kind == b"stco" else (">Q", 8)
            count = struct.unpack(">I", moov[at + head + 4:at + head + 8])[0]
            for p in range(at + head + 8, at + head + 8 + count * width, width):
                moov[p:p + width] = struct.pack(fmt, struct.unpack(fmt, moov[p:p + width])[0] + by)


def faststart(data):
    """Move the index (moov) before the frames (mdat), so playback can start while downloading."""
    top = {kind: (at, size) for kind, at, _, size in boxes(data, 0, len(data))}
    (moov_at, moov_size), (mdat_at, _) = top[b"moov"], top[b"mdat"]
    if moov_at < mdat_at:
        return data
    assert moov_at + moov_size == len(data), "expected moov to be the last box"
    moov = bytearray(data[moov_at:])
    shift_offsets(moov, 0, len(moov), moov_size)
    return data[:mdat_at] + bytes(moov) + data[mdat_at:moov_at]


def coding_frames():
    """The 90 frames at page size and position, with the faint noise in the shadow and wings removed."""
    from PIL import Image, ImageChops, ImageFilter

    digest, frames = hashlib.sha256(), []
    size = round(CODING_SIZE * CODING_SCALE)
    # Fewer alpha levels make smaller files: steps of 3 in the wings, 16 levels on outlines above the desk.
    # The floor shadow keeps every level, as steps show there as rings; only its faintest edge fades out.
    wings = [min(255, round(a / 3) * 3) for a in range(256)]
    shadow = [max(0, a - 2) if a < 12 else a - 2 + (a - 12) // 12 if a < 36 else a for a in range(256)]
    outline = [round(a / 17) * 17 for a in range(256)]
    for i in range(90):
        with open(os.path.join(CODING_FRAMES, f"{i:02d}.png"), "rb") as f:
            data = f.read()
        digest.update(data)
        # Resize premultiplied so transparent edges do not pick up a dark fringe.
        *colour, alpha = Image.open(io.BytesIO(data)).convert("RGBa").resize((size, size), Image.LANCZOS).split()
        # Blender does not denoise alpha: smooth the grain inside the see-through wings, not their outline.
        inside = alpha.filter(ImageFilter.MinFilter(5)).point(lambda v: 255 * (v > 150))
        inside = ImageChops.multiply(inside, alpha.point(lambda v: 255 * (v < 254)))
        smooth = alpha.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.MedianFilter(9))
        alpha = Image.composite(smooth.point(wings), alpha.point(shadow), inside)
        above_desk = (0, 0, size, OUTLINE_ROWS)
        alpha.paste(alpha.crop(above_desk).point(outline), above_desk, ImageChops.invert(inside).crop(above_desk))
        small = Image.merge("RGBa", (*colour, alpha)).convert("RGBA")
        frame = Image.new("RGBA", (CODING_SIZE, CODING_SIZE))
        frame.paste(small, CODING_SHIFT)
        frames.append(frame)
    assert digest.hexdigest() == CODING_SHA256, "the coding frames changed: " + digest.hexdigest()
    return frames


def difference(a, b):
    from PIL import ImageChops

    bands = ImageChops.difference(a, b).split()
    most = bands[0]
    for band in bands[1:]:
        most = ImageChops.lighter(most, band)
    return most


def webp_chunks(image, quality):
    """The picture data of a still WebP (alpha and colour), to place in an animation."""
    out = io.BytesIO()
    image.save(out, "WEBP", quality=quality, alpha_quality=100, method=6)
    data, at, chunks = out.getvalue(), 12, b""
    while at < len(data):
        size = struct.unpack("<I", data[at + 4:at + 8])[0]
        end = at + 8 + size + size % 2
        if data[at:at + 4] in (b"ALPH", b"VP8 ", b"VP8L"):
            chunks += data[at:end]
        at = end
    return chunks


def write_animation(path, patches):
    """patches: (chunks, (left, top, right, bottom), milliseconds). Each replaces its rectangle of the picture."""
    u24 = lambda n: struct.pack("<I", n)[:3]
    chunk = lambda kind, data: kind + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)
    side = u24(CODING_SIZE - 1)
    body = chunk(b"VP8X", bytes([0x12, 0, 0, 0]) + side + side) + chunk(b"ANIM", bytes(6))
    for chunks, (x0, y0, x1, y1), ms in patches:
        body += chunk(b"ANMF", u24(x0 // 2) + u24(y0 // 2) + u24(x1 - x0 - 1) + u24(y1 - y0 - 1) + u24(ms)
                      + bytes([2]) + chunks)
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", len(body) + 4) + b"WEBP" + body)


def write_coding(still_path, loop_path):
    """Write the still, and the loop that starts with exactly the same picture data."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    frames = coding_frames()
    base = frames[0]
    moved = Image.new("L", base.size)
    for frame in frames[1:]:
        moved = ImageChops.lighter(moved, difference(base, frame))
    moved = moved.point(lambda v: 255 * (v > 5)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(9))

    def area(polygon, soft):
        k = CODING_SIZE * CODING_SCALE / 1440
        mask = Image.new("L", base.size)
        ImageDraw.Draw(mask).polygon([(x * k + CODING_SHIFT[0], y * k + CODING_SHIFT[1]) for x, y in polygon], fill=255)
        return mask.filter(ImageFilter.GaussianBlur(soft))

    soft_moved = moved.filter(ImageFilter.GaussianBlur(1.5))
    head, hands = (ImageChops.multiply(soft_moved, area(p, 3)) for p in (HEAD_AREA, HANDS_AREA))
    eyes, over_hands = area(EYES_AREA, 3), area(HANDS_AREA, 0)
    over_eyes = eyes.point(lambda v: 255 * (v > 0))
    full = Image.new("L", base.size, 255)
    far = area(FAR_HAND_AREA, 0).point(lambda v: 255 * (v > 127))
    near = ImageChops.invert(far)

    def even_box(box):
        return box[0] // 2 * 2, box[1] // 2 * 2, box[2], box[3]

    head_box = even_box(head.point(lambda v: 255 * (v > 8)).getbbox())
    first = webp_chunks(base, 90)
    base.save(still_path, quality=90, alpha_quality=100, method=6)
    patches, shown, holds = [(first, (0, 0, *base.size), FRAME_MS)], base, dict(HEAD_HOLDS)
    pose = holds[0]
    for i in range(1, 90):
        target, slots = shown, []
        if i in holds:
            pose = holds[i]
            # Replace the whole head: a moving outline has to become transparent again behind it.
            target = Image.composite(frames[pose], base, head)
            target = Image.composite(shown, target, over_hands)
            if i in BLINK:
                target = Image.composite(frames[i], target, eyes)
            slots.append((webp_chunks(target.crop(head_box), 70), head_box))
            shown = target
        want = Image.composite(Image.composite(frames[i], base, hands), shown, over_hands)
        # At most two updates share a frame's 40 ms.
        parts = [full] if slots else [far, near]
        if (i in BLINK or i - 1 in BLINK) and not slots:
            lids = frames[i] if i in BLINK else Image.composite(frames[pose], base, head)
            want = Image.composite(lids, want, eyes)
            parts = [ImageChops.invert(over_eyes), over_eyes]
        for part in parts:
            change = ImageChops.multiply(difference(want, shown), part)
            clear = change.point(lambda v: 255 * (v > 8))
            if not clear.getbbox():
                continue
            # Take in the slighter changes beside the clear ones, and replace the whole rectangle: sending
            # only the changed pixels left smudges on the gloves.
            nearby = ImageChops.multiply(clear.filter(ImageFilter.MaxFilter(13)), change.point(lambda v: 255 * (v > 2)))
            box = even_box(nearby.filter(ImageFilter.MaxFilter(3)).getbbox())
            patch = want.crop(box)
            shown = shown.copy()
            shown.paste(patch, box[:2])
            slots.append((webp_chunks(patch, 80), box))
        if not slots:
            last = patches[-1]
            patches[-1] = (*last[:2], last[2] + FRAME_MS)
        for chunks, box in slots:
            patches.append((chunks, box, FRAME_MS // len(slots)))
    assert sum(patch[2] for patch in patches) == 90 * FRAME_MS
    write_animation(loop_path, patches)


def build_videos(out):
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    names = write_frames(work)
    blender = os.environ.get("BLENDER") or os.path.expandvars(
        r"%LOCALAPPDATA%\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe")
    subprocess.run([blender, "-b", "--factory-startup", "-t", "2", "--python-exit-code", "1",
                    "-P", os.path.abspath(__file__), "--", work], check=True, stdout=subprocess.DEVNULL)
    results = []
    for name in names:
        with open(os.path.join(work, name + ".mp4"), "rb") as f:
            data = faststart(f.read())
        assert b"soun" not in data, name + " has an audio track"
        results.append(os.path.join(out, f"bee-{name}-loop.mp4"))
        with open(results[-1], "wb") as f:
            f.write(data)
    return results


def main(out, coding_only):
    os.makedirs(out, exist_ok=True)
    results = [] if coding_only else build_videos(out)
    coding = [os.path.join(out, f"bee-coding-{kind}.webp") for kind in ("still", "loop")]
    write_coding(*coding)
    results += coding
    for path in results:
        with open(path, "rb") as f:
            data = f.read()
        print(os.path.basename(path), len(data), "bytes", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    if "bpy" in sys.modules:
        encode_in_blender(sys.argv[sys.argv.index("--") + 1])
    elif len(sys.argv) == 2 or sys.argv[2:] == ["coding"]:
        main(os.path.abspath(sys.argv[1]), len(sys.argv) == 3)
    else:
        sys.exit(__doc__)
