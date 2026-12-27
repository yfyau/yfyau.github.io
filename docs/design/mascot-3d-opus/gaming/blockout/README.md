# Parry (concept B): blockout

Rough poses and timing for the approved [storyboard](../concept/storyboard.png) and [motion plan](../concept/motion.md).
80 frames, 20 fps, one fixed camera. Clothes, bridge, blades and light are placeholders. Built 2026-12-25 with
Blender 5.2.6. **Waiting for the owner's approval of poses, camera and the arm departure below. No full render.**

| File | What it is |
| --- | --- |
| `stills/` | F00, F18, F32, F40, F76 at 640 px, 24 samples |
| `blockout.blend` | The scene, keyed on every frame |
| `solve.py`, `keys.json` | Search for a hilt place both arms can reach, and the four solved poses (F76 = F00) |
| `blockout_build.py` | Builds the scene: timing curves, arms and legs solved per frame, both swords, rough clothes and set |
| `check.py` | Measures all 80 posed frames; `-- --bad` spoils the scene and every check must fail |
| `sheet.py` | Pose sheet, frame strips and WebP (Pillow) |

## Rebuild

PowerShell, from the repository root.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus/gaming/blockout"; $o = "$PWD\.local\gaming-b"
& $bl -b --factory-startup --python-exit-code 1 -P $d/blockout_build.py
& $bl -b $d/blockout.blend --python-exit-code 1 -P $d/check.py
& $bl -b $d/blockout.blend --python-exit-code 1 -P $d/../../barista/barista_render.py -- $o/loop --frames all --samples 16 --size 480
python -B $d/sheet.py webp $o/loop $o/rough.webp 480
```

`solve.py` rewrites `keys.json`; run it only to search for new poses (about 2 minutes).

## Departures from the base model (need owner approval)

- **Both arms are re-meshed** with the barista scene's closed fist, because the base finger curl crosses itself.
  Bone lengths, joints and radii are the base's. The finger bones no longer move anything.
- Everything else is the base: head, hair, glasses, body, legs, shoes and the four wing meshes. Two gaze shape keys
  are added to the eyes. Wings only rotate about their fixed roots.

## How the grip works

- His left hand is by the guard, his right by the pommel, 0.45 units apart, as in the storyboard. The hands never slide along
  the hilt. The right hand rolls 50 degrees round it between READY and LOAD, and back on the return.
- The chest does the reaching: it turns about 24 degrees to his right in READY and 37 to his left in CLASH (with the hips).
  Arms use up to 95% of their length, so the elbows stay bent.

## Weak points and differences from the storyboard

- **READY / RETURN hold the sword higher**, at the chest instead of the belt. The belly is too deep and the arms too
  short to reach down in front of it. His forearms are mostly hidden behind the fists.
- **His left wings are almost hidden from F26 to F36**, because the turned chest carries their roots behind him.
- **LOAD is a mild crouch.** The legs are only 0.6 units long, and the stance is narrower than drawn.
- The left forearm twists up to 150 degrees and the wrists bend up to about 70. It looks fine in black at this size; inspect it in the full render.
- The own blade passes 0.022 picture widths from the head outline at F32, the tightest spot.
- Up to 5% of a wing's points sit inside the back of the head (F78), hidden from the camera.
- The silver blade is pale against the hills. The sash tails are stiff, and there are no ginkgo leaves yet.

## Checked

`check.py`, all 80 frames, 11 of 11 passed; with `--bad`, 0 of 11. Grip: fist pressed at most 0.032 into the hilt (radius
0.052) and no gap on at least five of eight sides. The press limit, 0.04, was set after measuring, between this and the bad case (0.052).
Shoe drift 0, wing scale and root error 0. Blade distance: F31 0.103, F32 0.001, F33 0.000, F34 0.079.
The check does not cover arms or clothes cutting into each other. The seam F79 to F00 changes no more than its neighbours.
