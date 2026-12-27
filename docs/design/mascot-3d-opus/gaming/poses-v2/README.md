# One deflect · stills

![Five colour frames and silhouettes](sheet.png)

Blender 5.2.6, Cycles, 960², 16 samples. All five scenes start from the [accepted F18](../f18-test-v2/f18.blend). F18 is re-lit and re-rendered in this folder. Its largest bone or sword matrix difference from the original is 0.0000005. Silhouettes show the bee, costume and own sword.

[Compare with Barista and Carve frame 26](consistency.png). The character keeps the base materials, with the Barista key, fill, rim and Standard colour transform. A low amber softbox adds sunset light. The indigo vest has woven cloth and inset stitching, the knotted sash has banded hems, and the steel has distinct polished facets and a honeycomb guard. The oak grain, hazy hills and pleated ginkgo leaves are rendered in the scene. In the side-by-side the face and eyes read closest to Barista. The wings keep the pale gloss visible in Carve. The sunset gives a stronger warm edge and the bridge adds more background detail.

The blade keeps the same transform in the left palm. The right hand uses the original open mesh at F00/F56 and the approved closed fist on the pommel at F18/F32/F40.

| Frame | Hip z | Ankle span in plan | Chest yaw | Action and limits |
| --- | ---: | ---: | ---: | --- |
| F00 | .814 | .995 | −35° | The chest turns opposite to the storyboard to keep the left grip. The sword crosses in front to trail left, .226 above the deck. The guard arm is foreshortened. |
| F18 | .560 | 1.782 | 36° | Original guard, including the level grip below the mouth. |
| F32 | .417 | 1.706 | 46° | Both soles planted. Spine tilted 36° right, head pitched 18° down, hilt 1.592 lower than F18. Both forearms show. The 38° blade is steeper than the sketch. |
| F40 | .913 | .913 | 39° | Weight on the left shoe, right sole .364 above the bridge. The 53° blade remains lower than drawn. The guard clears the face by .024 picture widths, up from .008. The rear fist still overlaps the chin in projection. |
| F56 | .502 | 1.383 | −40° | The torso turns opposite to the storyboard. This loses the deep forward crouch and low reaching hand. The sword sweeps across the front. The raised open hand, blade and shorter tails separate vertically but still share the left side. |

The short legs disappear into the belly before the drawn lunges are reached. Weight is a visual cue. No balance simulation or animation was run.

## Checks

Reopened all five scenes and passed 218 checks. The in-memory corruption run failed all five scenes on shifted grip, wing root and wrist bend, exiting 1. The F18 arm limits apply to both arms in each. Left fist to guard .022, rear fist to butt .070 when gripping. F32 contact gap below .001 by blade sweep, F40 gap .073 picture widths. Inspected the hands at 2× and traced both arms from overhead. Close margins include the F00 left upper arm (.029 inside the body against .030) and F32 left arm turn (49.64° against 50°). The F32 blade and guard clear the face by .005 picture widths. The coat touches the arms near the sleeve seams.

One weighted sleeve pair fits all five **poses**. F18 retains both original upper-wing/head intersections. The other four pass the added wing clearance tests. All four wings are present with locked roots. Some are occluded from this camera. Motion still needs checks between poses, especially the left shoulder roll, right grip change and sash. The two right-hand meshes have different topology.

## Reproduce from the repo root

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$d = 'docs/design/mascot-3d-opus/gaming/poses-v2'
$o = "$PWD\.local\eyes\poses\rebuild"
New-Item -ItemType Directory -Force -Path $o | Out-Null
& $b @a -P $d/poses_check.py
& $b @a -P $d/poses_check.py -- --bad   # expect exit 1, in-memory damage only
& $b @a -P $d/poses_build.py -- F00,F18,F32,F40,F56 --dir $o
& $b @a -P $d/poses_check.py -- --dir $o
& $b @a -P $d/poses_render.py -- $o --dir $o --views still,top,sil --samples 16
python -B $d/poses_render.py $o "$o/sheet.png"   # Pillow, Arial Bold. Also writes consistency.png
```

The JSON files store the solved settings. Rebuilding needs the adjacent F18, blockout, barista and base assets. The inspection camera and silhouette material exist only during rendering.
