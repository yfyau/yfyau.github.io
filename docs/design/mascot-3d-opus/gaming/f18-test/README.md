# F18 guard: can the real model hold the sword two-handed?

One still, 2026-12-25, Blender 5.2.6. Yes, he can hold it with both hands, but **not in the hand order of the brief**.
Here his **left** hand is under the guard and his **right** hand is at the butt.

![still](f18.png)

`grip.png` has the close-ups: scene camera, top, his right, his left front.

## Why the hands are swapped

With the blade towards screen right and his face to us, the right-hand-at-guard grip crosses the arms. They are too short and the
belly is too deep: the best grip found still misses by about 1 unit (a forearm is .49), and by .33 with the blade raised 60 degrees.
It is a search result, not a proof. Run `reach.py` for the numbers. Two grips came out clean:

1. Left hand at the guard, blade to screen right (**this still**; the first blockout also had the left hand in front).
2. Right hand at the guard, blade to screen **left**: the mirror image, so the whole storyboard would flip. Not built.

**The owner needs to choose.**

## Other differences from the concept

- The hilt is at upper-belly height, not at the cheek. Drafts got it just under the chin, but the left upper arm was then hidden.
- The chest is turned only about 5 degrees. More turn hid an arm. The head does the turning, and is tipped up and to the side.
- The stance is wide but the lunge is mild. The legs are .60 long and mostly inside the belly.
- The camera is lower and about 18 degrees further round to his left than in the blockout.
- The hilt is longer: fists .68 apart, with .14 of bare hilt between them. It is lighter blue so the gap shows.

## Model

Whole base model, bone lengths and wing roots unchanged. Both arms are the re-meshed closed-fist arms (approved for this test).
Coat, sash, bridge and light are the blockout placeholders.

## Checks

`f18_check.py`: 13 of 13 pass; `-- --bad` spoils the scene and all 13 fail; `-- --bad --strict` exits 1.
"13 of 13" does not cover the hand order: that prints as `DIFFERS FROM BRIEF`.

- Arms may sit at most .03 inside head or body. Measured: .023 (right arm in the body). The first .20 of each arm at the shoulder is not counted.
- Fingers press .032 into the hilt (radius .052, limit .04).
- Every slice of each arm from sleeve to fist is at least 38% visible (limit 25%). The shoulder joints are under the sleeves.

Still doubtful: the right arm cuts into the rough coat (not a check, only a note), so real sleeves need fitting. The left wrist bends 66 degrees.
Moving into and out of this pose is untested.

## Rebuild (PowerShell, repository root)

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus/gaming/f18-test"; $o = "$PWD\.local\eyes\f18\final"
& $bl -b --factory-startup --python-exit-code 1 -P $d/f18_build.py
& $bl -b $d/f18.blend --python-exit-code 1 -P $d/f18_check.py
& $bl -b $d/f18.blend --python-exit-code 1 -P $d/f18_render.py -- $o --samples 128
Copy-Item $o/main.png $d/f18.png; python -B $d/f18_render.py $o $d/grip.png
```

`pose.json` is the pose. It came from `f18_solve.py` (random search, then `--refine`, then the hilt set level by hand), so a new search gives a
different pose and overwrites it unless `--out` is given.
