# Carving snowboard bee, fourth pass: round shoulders, base wings

Made 2026-12-25 from `../final3/carve_ride.blend`, which is only read. Poses, camera, plaid and snow are final3's. The loop is 80 frames at 20 fps, 4 s.

| File | What it is |
| --- | --- |
| `carve.webp` | The loop, 960 x 960, rendered at 80 samples |
| `carve_ride.blend` | The scene, frames 0 to 79 |
| `jacket_build.py` | Builds the jacket on final3's scene: new mesh, laid frame by frame, stored as shape keys |
| `base_wings.py` | Puts the base character's wings on and turns them; `wing_turns.json` holds the chosen turns |
| `carve_ride_check.py` | Checks the saved scene, all 80 frames |
| `stills/` | Shoulder before/after, and `base-wings/`: the stills the owner approved, before the flutter |
| `wing_options.py`, `shoulder_sheet.py` | History: wing options A, B, C (dropped by the owner; `stills/wing-*.png`) and the sheet maker |

Cause of the old shoulder bumps: the jacket was one thick tube cut with the arms out and bent by bone weights over a short stretch, so shoulder and elbow became
corners, and the hood was a ring as wide as the shoulders. Now the sleeve follows a smooth curve through shoulder, elbow and wrist, the hood is a small round
roll, and both are laid onto one rounded shape in every frame.

## Wing rule (owner, 2026-12-25)

Every scene uses the base wings. They may rotate; the root stays where it is on the body, and width and length are never stretched.
Here the roots lie in the jacket and the wings come out through the cloth. The flutter is rotation only: 16 beats a loop, 4 degrees up and down with 2.5 of roll.

## Rebuild

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"; $c = "docs/design/mascot-3d-opus/snowboard/carve"; $out = "<empty folder outside the repository>"
& $bl -b $c/final3/carve_ride.blend --python-exit-code 1 -P $c/final4/jacket_build.py      # seven minutes
& $bl -b $c/final4/carve_ride.blend --python-exit-code 1 -P $c/final4/base_wings.py        # keys wing_turns.json and the flutter
0..7 | ForEach-Object { & $bl -b $c/final4/carve_ride.blend --python-exit-code 1 -P $c/final4/carve_ride_check.py -- --part $_/8 }
& $bl -b $c/final4/carve_ride.blend --python-exit-code 1 -P $c/../../barista/barista_render.py -- $out --frames all --samples 80
& $bl -b --factory-startup -P $c/final3/carve_ride_build.py -- --frames $out --mp4 "<file>.mp4"      # three loops
```

`carve.webp` is packed from the frames with Pillow, 50 ms a frame, quality 80. After a pose change choose the wing turns again first:
`base_wings.py -- --search $out/N.npz --part N/8` for N = 0 to 7, then `base_wings.py -- --use $out`.

## What the check asserts

In every frame, against `bee-base.blend`: wing scale 1, wing roots in their place on the chest, wings drawn unstretched; and once, the same wing points, faces and
material. The old test for a gap between wing and jacket is gone. Trying a 2% stretch, a root moved by .01, one moved wing point, a wing left unturned and trousers
swollen through the jacket each made it fail. The trousers reported .021 outside the jacket in frame 9 were a false alarm: those points lie inside the jacket, under a
sleeve face buried in the body. The test now skips points inside the cloth.

## Known overlaps

No rotation solves these. The check prints them as KNOWN and fails on anything deeper or in another frame (exact frames in the script). Depths in scene units.

| Wing | In | Deepest | Frames |
| --- | --- | --- | --- |
| upper left | head | .201 (16) | 10-34, 61, 62, 65-67 |
| upper left | helmet | .073 (67) | 1, 6-27, 29-32, 36, 41, 46, 47, 50-52, 56, 57, 60-72, 76, 77 |
| lower left | trousers | .330 (24, 29) | 13-35 |
| lower left | helmet | .042 (17, 21) | 16-22 |
| upper right | head | .059 (21) | 17-31 |
| upper right | helmet | .037 (26) | 22-27 |

- Most of it is hidden, not all: the camera sees the edge where the upper left wing meets helmet or head in frames 20-32, 63, 64 and 66, and where the lower left
  wing meets the helmet in 21 and 22. The root of the lower left wing is in view in frames 21-24. In the picture it reads as a wing passing behind the head.
- The far wings are hidden behind head and body through much of the toe side.
- The upper left wing turns from broad to narrow within frames 21 to 25.
- A small gap of daylight shows between neck, chin and collar around frames 50-60; the smaller hood no longer covers it.
- The jacket's shape keys hold whole frames only; frame 80 is not stored.
