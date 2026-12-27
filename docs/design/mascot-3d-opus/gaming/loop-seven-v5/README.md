# Seven parries v5 · continuous pass

[Loop](loop.webp) · [Timing sheet](sheet.png) · [Blender scene](seven.blend)

120 frames at 20 fps, six seconds, 616 × 480. One camera. F120 duplicates F00 for interpolation and is omitted from the WebP. The same 120 PNGs can play in four seconds at 30 fps. The sheet samples nine frames per exchange. Its centre column marks each first touch.

| Frame | Attacker | Bee |
| --- | --- | --- |
| F18 | Shomen from overhead | Lift through the crossing |
| F30 | High side cut at the head | Roll the guard up and out |
| F44–46 | Diagonal from the upper right | Slide out along the blade and release |
| F54 | Drag low, turn the hips and sweep level | Brace and roll out of the sweep |
| F63 | Recoil back and up in one circle, then cut diagonally | Receive on the way down |
| F72 | Draw to hip and thrust | Sweep the point up and away |
| F86–89 | Big overhead cut, then press | Brace, slide and push off by F92 |

[partner.py](partner.py) stages the approved sketch at 1.5 output frames per sketch frame. The attacker leads with the right hand. The glove pads sit on opposite sides of a rigid grip so both remain visible through the open guard.

Contact slides out along the bee blade from 64% at F44 to 76% at F45 and 97% at F46. The bee finishes the downward parry before lifting again. At F47 the attacker's blade separates **above** the bee blade. At F48 it passes below with the point 49.7 px beyond the free end. Both hands continue down and back through F49. The guard travels right through **454, 466, 474, 491, 508, 520 px** and down through **242, 262, 292, 302, 313, 322 px**.

The wrist rolls during the slide so the bevel stays on one side through F50–51. The point lifts before and after the fourth contact while the hands sweep level. From F50 to F54 the projected blade measures **154, 104, 83, 105, 196 px** and turns 46.6° in 3D from F53 into contact. The return arc measures **196, 117, 101, 88, 166, 194 px** from F54 to F59. Soft exposure trails follow the moving steel. During the F68–72 thrust both the grip and point advance every frame.

[seven.py](seven.py) keeps the bee's left hand at the guard and the right at the butt. The first two follow-throughs reach 71° and 72° with the original arm lengths and fixed wing roots. The high roll stays below vertical to clear the large head. The sweep passes higher on the bee than a human waist cut. The attacker's tip comes close to the right edge at F50. The hands still overlap in the end-on views. Tilting the point up exposes 400 pixels of the rear glove at both F52 and F57, previously 339 and 375. The front glove shows 337 and 341 pixels. Poses are baked with additional half-frame keys for blade clearance. Interpolation is linear between keys, so acceleration is not mathematically continuous there.

## Validation

[check.py](check.py) reads the saved scene. The bee occupies 44.42% of frame width at F00. Physical blade-to-grip ratios at the guard are 2.94 for the bee and 3.44 for the attacker. The checker measures both gloves by ray casting against the body, arms, other glove, weapon and spray at all 120 displayed frames. The minimum visible areas are 306 and 312 pixels. [compare.py](compare.py) checks scale against v4 at equal fractions of playback time. The blade, guard and hilt keep the stage-one dimensions.

[sweep.py](sweep.py) finds the touching facets within 0.0003 scene units. First contacts land at 47.72–66.17% along the bee blade. The bee steel is in front at every shared pixel on all twelve loaded frames. The only permitted screen overlaps are within half a frame of each hit, including the slide (43.5, 46.5) and the bind (85.5, 89.5). Inside those windows the checker tests 3D mesh penetration at 1/64-frame steps. Outside them it bounds the entire projected motion, including the seam, with a conservative separation of 5.330 px. It also bounds blade heights above the deck and checks that a side change away from contact goes around the free end. The arm, glove and surface tests are discrete. The same sleeves fit throughout, with maximum trim separations of 0.064 and 0.062 scene units. Wrist bends peak at 29.22° and 29.83°.

The motion test reads the evaluated blade ends. Outside impact steps it caps 3D direction changes at 45.1°, screen direction changes at 75° and projected length changes at 105 px. The first motion control fails at F51–52 and F56–57 with 3D turns of 70.0° and 66.7° and screen turns of 170.1° and 139.9°. The revised maxima are 39.66°, 69.25° and 77.67 px.

The same test projects both hand positions and the guard from the saved rigid weapon. Consecutive non-impact steps may not reverse by over 20 px each on either axis. From F44 through F49 all three points must advance right and down at every displayed frame. The hand motion control fails at F46 with guard steps of +70.8 and −53.2 px horizontally.

The displayed-frame test includes all seven releases, contact frames and the seam. It measures which side of the bee's projected blade line the attacking tip lies on. On a side change, at least one of the two displayed frames must place that point at or beyond the free end along the line. Half-frame keys cannot satisfy this check. The previous scene failed F46–47, F53–54 and F54–55 by 88.9, 32.8 and 67.1 px. The new crossings at F47–48, F53–54 and F54–55 clear by 49.7, 9.9 and 8.6 px. The other five side changes also pass. Run `check.py -- --motion --file <previous.blend>` with a superseded scene to reproduce its failure.

## Rebuild

Run sequentially here with Blender 5.2.6 and Python with Pillow. [build.py](build.py) opens [F32](../poses-v2/F32.blend) and writes a separate scene.

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$o = Join-Path (git rev-parse --show-toplevel) '.local/eyes/seven5-astra/flowframes'
& $b @a -P build.py
& $b @a -P check.py
& $b @a -P compare.py
& $b @a seven.blend -P render.py -- $o
python -B pack.py $o
python -B pack.py $o --30fps    # optional, writes loop-30.webp alongside the PNGs
```

These controls should each exit 1. They check v4 tip contacts and in-memory damage to the rig, moving guard, trail timing and impact star.

```powershell
& $b @a -P check.py -- --contacts --file ../loop-seven-v4/seven.blend
& $b @a -P check.py -- --bad
& $b @a -P check.py -- --static
& $b @a -P check.py -- --trail
& $b @a -P check.py -- --rays
```
