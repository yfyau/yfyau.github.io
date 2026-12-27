# Deep carve (Blender still)

The snowboard bee in a deep toe-side carve, hand on the snow. A still for the owner to approve the pose; no animation.
Built 2026-12-24 with Blender 5.2.6 LTS from `../../bee-base.blend` and the shapes in `../snowboard_build.py`, both only read.
No imported meshes or textures.

| File | What it is |
| --- | --- |
| `still.png` | The still, 1600 x 1600, white background |
| `compare.png` | The upright riding still (left) beside this one |
| `carve.blend` | The scene, one frame |
| `carve_build.py` | Builds the scene; every pose number is in `P_` at the top |
| `carve_check.py` | Measures overlaps, stance, boots, edge angle, hand contact, clearance and cropping |

## Rebuild

PowerShell, from the repository root. The build overwrites `carve.blend`.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus"

& $bl -b --factory-startup --python-exit-code 1 -P $d/snowboard/carve/carve_build.py
& $bl -b $d/snowboard/carve/carve.blend --python-exit-code 1 -P $d/snowboard/carve/carve_check.py
& $bl -b $d/snowboard/carve/carve.blend --python-exit-code 1 -P $d/barista/barista_render.py -- $d/snowboard/carve --name still --size 1600 --samples 256
```

Drafts: `-- --draft --out other.blend --set az=40,el=8`. `--pose-only` prints the pose numbers without modelling anything.

## Pose

- Toe-side, because he rides to picture right with his left foot in front: only this side shows deck, boots, chest and
  face together. Heel-side would show the base of the board and hide the boots.
- Board 58 degrees on edge. Hips lean 60 and chest 53 degrees from vertical; the head comes back up to 31.
- Hips 1.38 above the snow; knees bent 100 (front) and 99 (back), against 73 and 79 in the riding scene. Stance +12 / -12, as in the riding scene.
- The chest opens 25 degrees towards the nose. The back hand trails its fingertips in the snow, the front arm is thrown out and up.
- The face turns 17 degrees from the camera towards the travel, and the eyes go a little further.
- He travels 30 degrees towards the viewer. Camera 12 degrees above the snow, rolled 4 degrees, close, so the near hand and the nose of the board look large.

## Different from the riding scene

- Jacket and trousers are modelled again round this pose. The torso follows hips and chest, the hem laps over the
  thighs, the sleeve folds are rounder, and the cuffs end higher on the shins.
- Arms are 1.48 times the base length (riding: 1.34), and the neck is 0.10 longer, so that hand and helmet have room.
- Upper wings are swept back and all four roots sit about 0.28 lower on the back, still close together:
  the helmet comes down behind when he looks up.
- Open grin, brows dipped towards the nose, upper lids slightly lower.
- Softer reflection on the lens, and the rim light no longer glints on the goggles. The board bends a little more.
- New snow: a surface with the carved line and its arc, a wall thrown from under the base, powder at the edge and at the hand.

## Check

The overlap test and limits are those of `../snowboard_check.py`, with more pairs. It also wants knees bent over 90, hips under
1.44, the board at 55 to 65 degrees and the face at least 15 degrees towards the travel. Two things to know:

- That script wants the shoulders within 6 degrees of the board. Here the chest is meant to open, so the range is 10 to 35.
- The trouser cuffs are modelled over the ankle straps. That overlap is 0.16 and 0.19 in the riding scene; the limit for this pair here is 0.20.

## Limits

- Made for this one camera. The snow is a fixed shape, and its surface fades out inside the picture.
- Not tested for movement: the clothes fit this pose, and bending them far from it will show.
- His right wings are hidden behind the helmet from this camera.
