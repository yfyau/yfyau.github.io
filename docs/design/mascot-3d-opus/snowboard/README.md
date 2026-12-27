# Snowboard bee (Blender)

The base bee from `../bee-base.blend` carving on a snowboard, matched to the 2D artwork
`public/v2/mascot/bee-snowboard.webp`. An accepted still, and a seamless riding loop made from it.
Built 2026-12-24 with Blender 5.2.6 LTS. No imported meshes or textures.

| File | What it is |
| --- | --- |
| `ride.webp` | The loop: 960 x 960, 100 frames, 5 s, repeats forever, white background |
| `ride.blend` | The animated scene, frames 0 to 99 |
| `ride_build.py` | Builds `ride.blend` from `snowboard.blend`, which it only reads |
| `ride_check.py` | Checks the still's pose, then every frame of the loop, the seam and the snow |
| `still.png` | The still, 1600 x 1600, white background |
| `compare.png` | The 2D artwork (left) beside the still |
| `before-after.png` | The first still (left) beside the current one |
| `snowboard.blend` | The scene of the still, one frame |
| `snowboard_build.py` | Builds the scene of the still |
| `snowboard_check.py` | Measures overlaps, contacts and rig binding |
| `compare.py` | Makes `compare.png` |

## Rebuild

PowerShell, from the repository root. The build overwrites `snowboard.blend`. `compare.py` needs Pillow.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus"

& $bl -b --factory-startup --python-exit-code 1 -P $d/snowboard/snowboard_build.py
& $bl -b $d/snowboard/snowboard.blend --python-exit-code 1 -P $d/snowboard/snowboard_check.py
& $bl -b $d/snowboard/snowboard.blend --python-exit-code 1 -P $d/barista/barista_render.py -- $d/snowboard --name still --size 1600 --samples 256
python -B $d/snowboard/compare.py
```

The loop, from the finished `snowboard.blend`. The first line overwrites `ride.blend`; `$out` is an empty folder outside
the repository for the 100 frames.

```powershell
& $bl -b --factory-startup --python-exit-code 1 -P $d/snowboard/ride_build.py
& $bl -b $d/snowboard/ride.blend --python-exit-code 1 -P $d/snowboard/ride_check.py
& $bl -b $d/snowboard/ride.blend --python-exit-code 1 -P $d/barista/barista_render.py -- $out --frames all --samples 80
python -B $d/barista/encode.py $out $d/snowboard/ride.webp
```

The check takes about 8 minutes on all frames; `-- --frames 0,20,40` picks some.

`-- --draft --out other.blend` on `snowboard_build.py` is faster and coarser. The scene uses the barista renderer, and
imports helpers, the arm solver and the lights from `barista_build.py`, so changes there can affect it.

## Pose

- Duck stance: front foot (his left, picture right) +12 degrees, back foot -12, measured from straight across the board.
  `TOES` sets it, and the check measures it on the finished boots.
- Knees stand over the toes, hips and shoulders stay in line with the board, arms are out over nose and tail with
  soft elbows, and the head turns about 16 degrees towards the nose.
- All four wings leave the jacket close together at the upper back (`ROOT`), as on the T-pose sheet. They are longer
  and rounder than in the base, or the helmet and sleeves would hide them.

## The loop

- Two turns in 5 seconds, one a little deeper. `carve(t)` drives everything; hips, chest, arms, head and antennae follow
  it one after the other. Wings beat four times a second.
- He looks to the nose during the deeper turn (frames 14 to 73, eyes first), then back at the viewer, and blinks once at about frame 80.
- Every channel is a function of frame / 100 with whole cycles, so frame 100 equals frame 0 and is not rendered.
- `Rider` (an empty) carries rig, board and bindings. `pose()` in `snowboard_build.py` sets the pose on every frame, so the
  boots stay in the bindings.
- Snow is geometry nodes, not a simulation. Each grain is born once per loop, follows its own fixed path to the tail and
  shrinks to nothing before it returns. More are born when the near edge digs in. `SPEED` sets how fast the snow passes.
- The still's fixed spray is left out of `ride.blend`.
- Frame -10 is hidden and holds the still's own pose, so `snowboard_check.py` runs on it unchanged. The ranges for the moving
  frames are in `RANGE` in `ride_check.py`.

## Limits

- `still.png` and `snowboard.blend` keep a fixed spray; only the loop has moving snow.
- Clothes are modelled round the riding pose and bound to the bones. The movement is kept small for that reason.
- There is no motion blur, and the powder crumbs on the deck ride along with the board.
- Leg and arm bones are longer than in the base, in these scenes only.
- Built to be seen from the front. The back is complete but plain.
- About 2.2 million vertices before the snow: for rendered images only.
