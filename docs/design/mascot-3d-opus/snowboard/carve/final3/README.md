# Carving snowboard bee, third pass: plaid jacket, board in view, calmer wings

The loop of `../final2/` with the five changes the owner asked for, made 2026-12-25 with Blender 5.2.6 LTS from the stills the owner approved.
`../final/` and `../final2/` are the versions before and are unchanged; their READMEs explain the movement, the snow and the poses.

| File | What it is |
| --- | --- |
| `carve.webp` | The loop: 960 x 960, 80 frames, 20 frames a second, 4 s, repeats forever, white background |
| `stills/` | The approved stills. Made before the last fixes: the loop has a clean plaid seam at the sleeves and wings set slightly differently at the root |
| `carve_ride.blend` | The animated scene, frames 0 to 79 |
| `carve_ride_build.py` | Builds `carve_ride.blend` from `../../snowboard.blend`, which it only reads |
| `carve_ride_check.py` | Measures every frame |
| `carve_measure.py` | Prints palm gaps, free hand, weight, overlaps and framing of single frames |

## Changes against `../final2/`

- Board: `HEAD` now gives the heading by hand. Between the turns (frames 36 to 50) the nose points 25 to 33 degrees away from the camera, before it was
  up to 5. The camera, and his place in frames 24 and 63, are the same.
- Wings: one size all through (`SIZE`), and their flat side no longer turns edge-on to the camera (`face_twist()`). `SETTLED` holds small corrections
  that take the roots out of helmet and jacket.
- Shoulders: `round_shoulders()` spreads the bend over more cloth and smooths what is left.
- Front arm: stays beside hip and knee on the way into the toe side.
- Jacket: the red and black check of the barista's apron, twice as large (`CHECK`), laid out on the rest shape and stored as UV, so it moves with the cloth.
  Body and sleeves are separate cloths; the shader cuts the seam between them. Hem and cuffs end in a red band, against the dark trousers and mitts.

## Rebuild

PowerShell, from the repository root. The first line overwrites `carve_ride.blend`; `$out` is an empty folder outside the repository.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus"; $c = "$d/snowboard/carve/final3"

& $bl -b --factory-startup --python-exit-code 1 -P $c/carve_ride_build.py
& $bl -b $c/carve_ride.blend --python-exit-code 1 -P $c/carve_ride_check.py
& $bl -b $c/carve_ride.blend --python-exit-code 1 -P $d/barista/barista_render.py -- $out --frames all --samples 80
& $bl -b --factory-startup -P $c/carve_ride_build.py -- --frames $out --mp4 carve.mp4
```

The last line packs three loops into an MP4. `carve.webp` was packed from the same frames with Pillow (50 ms a frame, quality 80).
`-- --part 0/6` to `5/6` on the check shares the frames between six runs.

`WINGS` and `SETTLED` fit these poses only. After a change of pose, `-- --settle FILE.npy --wing WingUp.L` on the build (ten minutes for each wing) makes new
numbers for `SETTLED`. The numbers here were then smoothed and touched up by hand: turned up to 11 degrees about their length to keep the width of the approved
stills, near upper wing lifted by 0.027 around frame 10, far lower wing left alone from frame 40 to 77.

## Limits

- Accepted overlap, listed in the check as KNOWN: the back of the helmet lies up to 0.08 in the jacket collar in frames 17 to 33. It comes from the approved
  pose of the head and cannot be seen.
- Around frames 24 to 32 the board is still seen nearly from its end; the approved pose of frame 24 fixes its direction there.
- The palm lies flat, but its heel hovers 0.04 to 0.05 over the snow plane; the spray covers it.
- A few grains of snow land on the deck around frames 5 to 9 and 38 to 41.
- Made for this camera. Leg bones stretch in the long poses. There is no motion blur.
