# Bee mascot: base character model (Blender)

A reusable, rigged 3D model of the bee, built from scratch in Python to match
`../mascot-3d-2026-09-18/01-structure-v8-t-pose.png` (the "sheet"). No imported
meshes, textures or other external files. Built 2026-12-23 with Blender 5.2.6 LTS.

On 2026-12-24 the owner chose a cuter face, so it now departs from the sheet on purpose: big round
eyes, coral blush, a narrower and deeper smile, a smaller and warmer nose, short arched brows,
glasses wire 20% thinner, a slightly warmer yellow, and dark brown-black hair and limbs. The options
he chose from are in `eye-options/`. The numbers are in `bee_traces.py` (`EYE`, `BROW`, `MOUTH`, `NOSE`, `BLUSH`).

## Files

| File | What it is |
| --- | --- |
| `bee-base.blend` | The model: T-pose, rigged, with materials, lights and camera |
| `turntable.png` | Front, left, back, three-quarter |
| `side-by-side.png` | The sheet's four views above mine, same scale |
| `posed.png` | Rig test: waving, head tilted, other arm relaxed |
| `bee_traces.py` | Points measured on the sheet (hairline, creases, eyes, brows, wings and so on) |
| `bee_build.py`, `bee_rig.py` | Build the model; add the armature, weights and poses |
| `bee_render.py` | Render views, poses and close-ups |
| `check.py` | Reopen the `.blend` and check it |
| `make_sheets.py`, `compare.py` | Assemble the PNG sheets; sheet / render / overlay comparison |

## Rebuild

PowerShell, from the repository root. The build overwrites `bee-base.blend`, so
save scene work under another name. The sheets need Python with Pillow.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus"
$out = "$PWD\.local\mascot-opus\final"
New-Item -ItemType Directory -Force $out | Out-Null

& $bl -b --factory-startup --python-exit-code 1 -P $d/bee_build.py
& $bl -b $d/bee-base.blend --python-exit-code 1 -P $d/check.py
& $bl -b $d/bee-base.blend --python-exit-code 1 -P $d/bee_render.py -- $out --samples 200 --scale 2
& $bl -b $d/bee-base.blend --python-exit-code 1 -P $d/bee_render.py -- $out --views posed:0:.05:2.68:5.4:6.1 --samples 200 --scale 2.2 --pose wave
python -B $d/make_sheets.py $out
```

Drafts: `--samples 24 --scale 1`. Extra crops: `--views name:yaw:x:z:width:height`.
Close-up of a bone: `--views "@hand.L:20:10:1.6"` (yaw, elevation, size).

## Using it

- For a new scene, append the `Bee` collection from `bee-base.blend` (File > Append >
  Collection). `Studio` holds the camera, lights and floor.
- The bee faces -Y, its own left is +X, and one unit is 100 px on the sheet.
- Pose the `BeeRig` armature (45 bones, FK): `root`, `hips`, `chest`, `head`,
  `antenna1-2`, `upperarm`, `forearm`, `hand`, two bones for each of the five
  digits, `WingUp`, `WingLo`, `thigh`, `shin`, `foot` (all `.L`/`.R`), `stinger`.
- Eyes close with the `blink` shape key (`--blink 1` in the renderer). A driver sets `blink arc` from it
  to keep the lids above the round face halfway; do not key that one.
- For another gaze, make a shape key from `build_eye(shift, size, lid)`, as `look_keys()` does in `barista/`.
- `wave` and `test` poses are in `pose()` in `bee_rig.py`; add new ones there.
- Face, hair and glasses follow `head`. Stripes are mesh material bands, so they
  do not slide when the body moves.

## How it was made

- Perspective cameras were fitted to the sheet's four views, and its features
  were traced and projected onto the model.
- The skull is a reshaped sphere. The hair is one sculpted cap: traced hairline,
  with about 40 traced creases cut in by displacement.
- Arms and hands are blended round cones meshed as one surface. The body is
  lofted from the silhouette. The wings are thin inflated shells.
- Cycles, soft area lights, with floor shadows rendered separately and blended in.

## Remaining differences

Weaker than the sheet:

- **Hair**: closest at the hairline, weakest inside it. Locks are simpler and
  softer at the front and crown; the back has deeper folds and fewer fine
  strands. In profile the first temple tuft sits about 10 px too far forward,
  the hair above it is a smooth, slightly faceted patch instead of flowing strands,
  and the cap is 3-6 px too big at the top and rear.
- **Face**: different on purpose, see the top. The forehead highlight is slightly more lemon.
- **Glasses**: smaller hinges, a longer side arm in profile, no lens reflections.
- **Wings**: softer highlights, slight grain; shorter in front, larger behind.
- **Stinger**: smaller in profile, and visible from behind, where the sheet has none.
- **Collar**: thinner. It shows as a dark band beside the neck when the head tilts (see `posed.png`).
- **Shoes**: more of the top is visible, and the far shoe sticks out in profile.
  Contact shadows are fainter, so the feet look less grounded.
- **Hands**: gaps between fingers are slightly longer, so the fingers can bend.
- **Blacks**: browner on purpose, and slightly flatter.

Where the sheet's views disagree with each other, one 3D model cannot match them all:

- Profile: the sheet hides the far hand and points the near one at the viewer,
  which does not fit the head's angle. Mine shows both hands.
- Profile: the near antenna ball is at least 25 px further back on mine.
- Three-quarter: the sheet's face is rolled about 2 degrees, so my
  hairline is a few pixels off. My far wings also show slightly.
- Front: the sheet's antennae are uneven. Mine are symmetrical.

Limits for animation:

- No IK, control shapes or facial rig beyond the blink. Smile and brows are fixed.
- 296,353 vertices: fine for stills, heavy for web or real-time use.
- Only `wave`, `test` and the blink were checked. In `wave` the relaxed arm rests
  0.05 units into the body, and in `test` 0.09. Seated, gripping and snowboard
  poses are untested.
