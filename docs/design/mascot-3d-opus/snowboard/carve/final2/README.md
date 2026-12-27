# Carving snowboard bee, second pass: the loop with both hands on the snow

The loop of `../final/` with deeper poses and a new camera, made 2026-12-25 with Blender 5.2.6 LTS from the two stills the owner approved.
`../final/` is the version before and is unchanged; its README explains the movement and the snow, which work the same way here.

| File | What it is |
| --- | --- |
| `carve.webp` | The loop: 960 x 960, 80 frames, 20 frames a second, 4 s, repeats forever, white background |
| `toe.png`, `heel.png` | The approved stills, frames 24 and 63. Made before the last fixes: the loop has a slightly shorter neck and more snow at the hands |
| `toe_r1.png`, `heel_r1.png` | The round before, with the camera at 86 and 28 degrees |
| `carve_ride.blend` | The animated scene, frames 0 to 79 |
| `carve_ride_build.py` | Builds `carve_ride.blend` from `../../snowboard.blend`, which it only reads |
| `carve_ride_check.py` | Measures every frame: the checks of `../final/`, and palms, free hands, snaps, and that the snow is there |
| `carve_measure.py` | Prints palm gaps, free hand, weight, overlaps and framing of single frames |

## Changes against `../final/`

- The hand that is down lies with its palm flat on the snow: the rear (right) hand on the toe side, frames 20 to 27, the front (left) hand on
  the heel side, frames 60 to 66. The arm keeps its length; the shoulder comes down to it. `DOWN` times the way there and back.
- The free hand rests on its own thigh (`REST_T`). On the way, both hands swing round the shoulder and never aim further than the arm reaches.
- Weight towards the nose: hips and head moved along the board. Heel side: hips low behind the board, trunk curled up, and he keeps sinking
  from 2.9 to 3.3 s. Toe side: chest opened to the nose, trunk nearly level, head tipped over.
- Wings folded back on the toe side, spread to the sides on the heel side (`FOLD`, timed by `TUCK`).
- Camera 108 degrees round and 18 up (was 78 and 25), so that shoulder, hip, knee and boot of the toe side lie across the picture. Distance,
  lens and aim are the same. The lights turn with it.
- Each hand throws up a small spray while it is down. The toe-side snow starts earlier.
- `mend_trousers()` closes a flap modelled into each trouser leg over the shin, which became a crease at the front knee.

## Rebuild

PowerShell, from the repository root. The first line overwrites `carve_ride.blend`; `$out` is an empty folder outside the repository.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus"; $c = "$d/snowboard/carve/final2"

& $bl -b --factory-startup --python-exit-code 1 -P $c/carve_ride_build.py
& $bl -b $c/carve_ride.blend --python-exit-code 1 -P $c/carve_ride_check.py
& $bl -b $c/carve_ride.blend --python-exit-code 1 -P $d/barista/barista_render.py -- $out --frames all --samples 80
& $bl -b --factory-startup -P $c/carve_ride_build.py -- --frames $out --mp4 carve.mp4
```

The last line packs three loops into an MP4. `carve.webp` was packed from the same frames with Pillow (50 ms a frame, quality 80).
`-- --part 0/6` to `5/6` on the check shares the frames between six runs.

`WINGS` fits these poses only. `-- --refit FILE.npz` on the build makes new numbers, but it turns the wings edge-on to the camera in the two
deepest poses. In the numbers here the refit is therefore faded out around frames 24 and 63, which keeps the wings of the approved stills.

## Limits

- Accepted overlaps, listed in the check as KNOWN with depth and frames. Also in the approved stills: back of the helmet and jacket collar up to
  0.08, wing roots in the jacket up to 0.07. New, from the shorter neck on the toe side: wing roots and back of the helmet 0.05.
- The wings turn edge-on to the camera for a few frames on the way into and out of the toe side (about 10 to 17 and 30 to 34).
- The palm lies flat, but its heel hovers 0.04 to 0.05 over the snow plane; the spray covers it.
- Made for this camera. Leg bones stretch in the long poses. There is no motion blur.
