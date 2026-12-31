"""Build the site's off-duty videos and coding loop from their masters (Windows, from the repo root).

    python -B docs/design/mascot-3d-opus/site_videos.py OUT_DIR

Writes bee-{latte,snowboard-carve,parry}-loop.mp4 and bee-coding-loop.webp to OUT_DIR, with
scratch frames in OUT_DIR/work. Compare them before copying them over public/v2/mascot/.
It never reads public/, so rebuilding does not recompress an earlier result.
The stills still come from site_loops.py; this script does not touch them.

Needs Python with Pillow, and Blender for its built-in FFmpeg (set BLENDER to use another copy).
Accepted 2026-12-31 with Pillow 12.2.0 and Blender 5.2.6 LTS. The same versions rebuild the WebP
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

# The approved 1254px typing loop, by git blob: public/ now holds the smaller copy made from it.
CODING_BLOB = "05f6e37f9349bb65d72139f7bec8382cc303d8c3"
CODING_SHA256 = "df8918db7f82752abe8a7468c14571ba7e7384e30c96797188a4abc4251936da"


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


def write_coding_loop(path):
    from PIL import Image, ImageSequence

    source = subprocess.run(["git", "cat-file", "blob", CODING_BLOB], check=True, capture_output=True).stdout
    assert hashlib.sha256(source).hexdigest() == CODING_SHA256
    frames, durations = [], []
    for frame in ImageSequence.Iterator(Image.open(io.BytesIO(source))):
        frame.load()
        durations.append(frame.info["duration"])
        # Resize premultiplied so transparent edges do not pick up a dark fringe.
        small = frame.convert("RGBA").convert("RGBa").resize((1088, 1088), Image.LANCZOS)
        frames.append(small.convert("RGBA"))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=90,
                   alpha_quality=90, method=6, allow_mixed=True, minimize_size=True)


def main(out):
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
    results.append(os.path.join(out, "bee-coding-loop.webp"))
    write_coding_loop(results[-1])
    for path in results:
        with open(path, "rb") as f:
            data = f.read()
        print(os.path.basename(path), len(data), "bytes", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    if "bpy" in sys.modules:
        encode_in_blender(sys.argv[sys.argv.index("--") + 1])
    elif len(sys.argv) == 2:
        main(os.path.abspath(sys.argv[1]))
    else:
        sys.exit(__doc__)
