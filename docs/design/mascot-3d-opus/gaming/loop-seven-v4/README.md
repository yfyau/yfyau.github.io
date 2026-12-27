# Seven parries v4

[Loop](loop.webp) · [Contact sheet](sheet.png) · [Blender scene](seven.blend)

The 754 × 480 WebP runs for four seconds at 20 fps (2,157,508 bytes). The shot uses a fixed camera and a tighter horizontal field of view. The swordsman stands closer, with a narrower stance and the scarf tails angled away from camera. The right leaf now drifts higher to clear the repositioned guard. The two overhead windups stay inside the frame. This pass preserves both character models, the fixed wing roots, and both swords.

## Compared with v3

[compare.py](compare.py) measures all 80 corresponding frames from the saved scenes. Height runs from the lowest sole to the highest point of the head, hair or antennae. Sword length runs from the pommel to the tip, measured in pixels and divided by bee height before comparing versions.

- Compare at equal display width. F00 bee height goes from 270.92 / 768 = 35.28% of frame width in v3 to 315.41 / 754 = 41.83% here, an 18.59% increase. The earlier 864 px framing gave only 36.51%. Across all matched frames, the new width-normalized ratio averages 1.188× (1.185–1.198×). The standing opponent measures 351.39 px or 46.60% of width.
- Relative sword length averages 0.795× v3 (0.786–0.801×). In raw pixels it averages 0.928× because the shot moved closer. At F00 it runs 366 px, down from 395 px.
- The bee's blade measures 4.20 units, down from 5.75. With the grip unchanged, the blade measures 2.60× the hilt in 3D and about 2.36× at its shortest on screen from the forward guard lip. Measured from the gold collar instead, those minima are 2.56× and 2.32×. The opposing sword stays above 3.13× on screen from its guard.
- The v3 fists are 0.96 units apart. Directly shortening the wrap to a spacing of 0.90 pushed both wrist bends past 30°. I retained the approved grip and tested those spacings with the existing elbow poles and hand orientations. I did not redesign the arms.

## Two-handed grip

The closer stance previously hid the rear glove in the coat. I moved the grip forward during the pulls and pivoted the two low stops at F20 and F48 around the bee blade. The sword and glove models, arm lengths, camera and bee motion are unchanged. I rendered the 27 affected frames again, including the trails and sparks. F58 needed one further render. Its sparks now pass behind the grip along the same camera rays, raising front glove visibility from 33.6% to 97.6%.

[check.py](check.py) casts rays through pixel centres over each fist and thumb. It tests the coat, belt, collar, hood and hat separately from the arms, sword, sparks and other glove. Each glove must show more than 300 pixels and more than half its projected area. No torso occlusion or glove intersection with the torso is allowed. The check also limits the frame-to-frame rotation of each elbow around the shoulder-to-hand axis to under 30° after accounting for the change in reach. These are displayed-frame checks, including F79 to F00.

- The earlier v4 scene fails the occlusion, intersection and elbow checks. Rear glove visibility went from 29.5% to 64.4% at F18, 23.1% to 92.2% at F33, zero to 94.3% at F34 and 3.9% to 86.3% at F46. The far elbow turn at F46 dropped from 40.4° to 7.8°.
- All 80 frames clear the torso. The smallest visible areas are 374 px for the rear glove and 423 px for the front. The lowest visible fractions are 55.0% and 57.1% at F27, where the wrists and guard overlap the gloves in projection. Peak elbow turns are 26.6° near and 15.4° far.
- The F34 blade-to-antenna gap increased from 7.89 to 21.26 px in the saved camera projection. The check requires over 12 px there.

## Flash

A compact white disk replaces the four-point reflection. The orange sparks fan out to either side of the projected blade tip. [check.py](check.py) measures the white radius and each spark’s direction from the evaluated meshes at all seven impacts. The largest white radius is 10.98 px. The closest spark leaves at 29.0° to the tangent of the point. The previous 864 px shot fails both the width and white-ray tests. Its F57 ray reached 62.54 px from the contact.

## Clearance

The contacts are F12, F20, F29, F36, F42, F48 and F57, with the last held through F59. Each contact owns the open interval half a frame either side of its displayed time. The long bind owns (56.5, 59.5). All window boundaries count as separated. The flash and sparks follow the new contact points. The original beat, slide and blink timings are unchanged.

[check.py](check.py) projects both complete weapons, including tips, guards and handles. [sweep.py](sweep.py) samples the saved animation every eighth frame and bounds the motion between samples using the positive-depth control hulls of the projected vertices. This works because the saved location and quaternion channels are piecewise linear. It checks the interval from F79 to F80, then compares the rendered geometry at F80 and F00 for the seam.

- The same 5 px spacing check rejects v3. Projected blade edges actually cross on F13, F15–17, F21, F30–33, F37, F43, F45, F49 and F60. Another five whole frames fail the clearance threshold.
- v4 passes with at least 15.030 px on non-contact whole frames (F33), a conservative lower bound of 7.788 px including interpolation (F42.5), and 17.450 px between a hilt and the opposing weapon during contact. The smallest conservative margin from a sword to the image border is 2.19 px. An additional quarter-frame spot check of wings, antennae, boots, clothing, hat and leaves found the tightest margin at the swordsman’s coat hem (5.84 px at F12).
- Contact allows the tip to meet the opposing flat. The new check rejects any part of the bee blade that pokes above the dark spine. It encloses the projected motion of each spine segment and the full bee blade, splitting intervals until the clearance is proven. The continuous lower bound across the seven contact windows is 3.129 px. At 1/64-frame sample points the smallest measured tip clearance is 7.002 px.
- Running the new check against the saved, pre-fix v4 scene failed on all seven stops. The old F57, F58 and F59 tips protruded by 4.55, 6.18 and 3.31 px respectively. They now stop 8.19, 7.53 and 8.31 px below the spine. The point also stayed inside the lower edge of the flat at every 1/64-frame sample from F57 to F59. Those measurements exclude the glow and sparks.
- The 3D test samples blade surfaces every 1/64 frame within contact windows. It found no penetration. At each loaded whole frame, moving the opposing blade inward by 0.0003 units produces contact.
- I inspected the grips in all 80 decoded frames and compared all seven impact flashes after WebP encoding. F55–56 is still a fast reversal. The flash briefly covers the contact edge. The full check passes including the seam. The static sword, misplaced trail, broken rig and long white ray controls all fail as intended. The encoded size, frame count, timing and repeat flag were verified locally. No site integration or device playback test was run.

## Rebuild

Run sequentially from this directory using Blender 5.2.6 and Python with Pillow. The build reads [F32](../poses-v2/F32.blend) and its shared modelling helpers.

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$o = Join-Path (git rev-parse --show-toplevel) '.local/eyes/seven4-astra/gate'
& $b @a -P build.py
& $b @a -P check.py
& $b @a -P check.py -- --hands    # grip and elbow checks without the full surface pass
& $b @a -P compare.py
& $b @a -P check.py -- --spacing --file ../loop-seven-v3/seven.blend  # expected exit 1
& $b @a -P check.py -- --static   # expected exit 1
& $b @a -P check.py -- --bad      # expected exit 1
& $b @a -P check.py -- --trail    # expected exit 1
& $b @a -P check.py -- --rays     # expected exit 1
& $b @a seven.blend -P render.py -- $o
python -B pack.py $o
```
