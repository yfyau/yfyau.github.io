# Carving snowboard bee, the loop (Blender)

The bee from `../../snowboard.blend` riding linked carves: one toe-side and one heel-side turn in a seamless loop of 4 s.
Built 2026-12-25 with Blender 5.2.6 LTS. No imported meshes or textures. Movement and camera follow the reference the owner
chose ("up-unweighted with extension"); the last rough version is `../rough/rough4_build.py`.

| File | What it is |
| --- | --- |
| `carve.webp` | The loop: 960 x 960, 80 frames, 20 frames a second, repeats forever, white background |
| `carve_ride.blend` | The animated scene, frames 0 to 79 |
| `carve_ride_build.py` | Builds `carve_ride.blend` from `../../snowboard.blend`, which it only reads |
| `carve_ride_check.py` | Measures every frame: overlaps, clothes, snow contact, framing, seam, blink, snow |

## Rebuild

PowerShell, from the repository root. The first line overwrites `carve_ride.blend`; `$out` is an empty folder outside the
repository for the 80 frames.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus"; $c = "$d/snowboard/carve/final"

& $bl -b --factory-startup --python-exit-code 1 -P $c/carve_ride_build.py
& $bl -b $c/carve_ride.blend --python-exit-code 1 -P $c/carve_ride_check.py
& $bl -b $c/carve_ride.blend --python-exit-code 1 -P $d/barista/barista_render.py -- $out --frames all --samples 80
& $bl -b --factory-startup -P $c/carve_ride_build.py -- --frames $out --mp4 carve.mp4
```

The last line packs three loops into an MP4. `carve.webp` was packed from the same frames with Pillow (50 ms a frame,
quality 80); `../../../barista/encode.py` expects 100 frames and does not fit this loop.

For quick looks use `-- --out other.blend --preview DIR --at 0,24,64` on the build. `-- --part 0/4` to `3/4` on the check
shares the frames between four runs.

The build imports helpers from `../rough/rough_build.py`, `../../ride_build.py`, `../../snowboard_build.py` and
`../../../barista/barista_build.py`, so changes there can affect it.

## Movement

- `KEY` holds the poses, `LOOK` who turns when. Tall at 0 and 2 s (the edge changes), stretched out at about 1.1 and 3.1 s.
- The head starts turning about 0.3 s before each edge change; chest and hips follow. Nothing in the pose knows where the
  camera is.
- The board follows a path of constant speed, and its cutting edge stays on that path. The camera stands still and the snow
  slides past.
- Every channel is a function of frame / 80, so frame 80 equals frame 0 and is not rendered. He blinks once, at frame 44.
- Antennae and wings follow the head and chest late. Small extra turns, stored in `WINGS`,
  keep each wing off helmet, jacket, mitts and snow. They fit these poses only: after changing `KEY` or `LOOK`, run the build
  with `-- --refit FILE.npz` (ten minutes), put the numbers in `WINGS` and run the check; about 25 frames then needed a touch
  of 4 to 8 degrees by hand.
- `layer_clothes()` keeps the jacket outside the trousers and lets the collar give way to the head.

## Snow

Geometry nodes, the grains of `ride_build.py`. The wall is born along the cutting edge and grows with the edge angle: on the
toe side from the nose half of the board, on the heel side mostly from the tail. A low hand drags up a little of its own.

## Limits

- Made for this camera. The lights turn with it.
- Leg bones grow up to 1.35 times in the stretched poses.
- At the steepest edge the boots reach up to 0.17 below the snow surface, into the groove the board cuts.
- The powder crumbs of the still are left out; on a moving board they looked like noise.
- There is no motion blur.
