# Seven parries, v9 rough pass

The loop runs for 10.6 seconds at 20 fps. Display frames 0 through 211. Frame 212 closes the loop. The seven impacts are 26, 42, 58, 95, 114, 136 and 167. The last one binds through 178.

- **loop.webp** shows the 506 x 394 side view. **face.webp** enlarges that render, so its effective detail is limited by the rough pass.
- **sheet.png** pairs wind-ups with contacts. **cut4.png** adds a reverse angle below the side-view crops because the right hand disappears behind the torso during the wind-up.
- **motion.js** and **cut4-approved.html** are the supplied sketch and reference.

## Reproduce

Run in this folder with Blender 5.2.6, Node and Python with Pillow. Each Blender invocation finishes before the next starts. Keep the sibling projects in their original locations.

```powershell
$blender = "$env:LOCALAPPDATA/Programs/blender-portable/blender-5.2.6-windows-x64/blender.exe"
$opts = @('-b','--factory-startup','-t','2','--python-exit-code','1')
& $blender @opts -P build.py
& $blender @opts seven.blend -P check.py
& $blender @opts seven.blend -P render.py -- frames
& $blender @opts seven.blend -P reverse.py
python pack.py
```

Append `-- --spoil` to the check command for the in-memory negative control. It must exit nonzero.

## Retarget and limits

The attacker samples the approved polar hand coordinates and blade plane. The solver uses the rig lengths and grip separation, searches hand-space neighbourhoods, then chooses continuous elbow directions over the whole loop. The sword edge turns over during the low draw. The two hands keep their original stations. Foot anchors follow the pelvis, including the jump and return. Missing reach fails the build.

The fourth cut keeps the right-hip draw. Local coat folds respond to hand pressure. The waist moves back on F88–100 and F109–142, with extra clearance for the thrust. The low sweep lifts clear of the deck. F114 uses a rising bee guard and a five-degree attacker angle correction. The bee uses retimed v8 guards, a two-frame eye lead, impact squint and mouth compression, guard breathing and a two-cycle antenna spring. Blinks fall around F71 and F195.

Checks use evaluated meshes on display frames, including the yielding coat against the blade. For hands and forearms the body core is a proxy at 69% of the undeformed coat's horizontal radii. The mannequin has no separate skin under the robe. Blade contact requires no overlap and overlap after a 0.0005-unit depth displacement. The blade sweep samples saved transform curves at 128 intervals per frame. Sampling cannot prove continuous collision freedom. The projected blade can briefly overlap the bee's glasses as the guard rises. The blade looks very short around F68 when directed along the view.

Elbow direction differs by over one degree from the sketch pole on F1–143, 145–184, 186–188 and 190–205 for the rear hand, and F1–39, 41–62, 64–189 and 191–206 for the lead hand. Coat folds are measurable on F54–63, 68–83, 91–94, 98–102, 113–118, 124–130 and 207–212. The minimum allowed interior elbow angle is 35 degrees.

## Review fixes

The bee samples integer v8 poses, aligns quaternion signs and slerps. In particular, F134 and F135 sample 79.36 and 79.68 in v8. The blade heel gets up to 0.032 units of additional glove clearance along the hilt during transitions. The new beecheck.py pass samples the blade against every bee mesh at quarter frames and measures the blade axes and both hand bones for sudden steps and reversals. It checks their height above the deck.

A gradual 0.18-unit lift across F74–105 replaces the 0.70-unit bob at the sweep. F88–97 retains a small depth shift and a narrower stance. The rear shoulder withdraws during the thrust. These torso changes are subtracted from the local grip coordinates to preserve the world grip path. At impact, the eyes narrow by 59% and mouth width contracts by 54%. The expression stays near peak for six frames. Head breathing travel is 0.148 units peak to peak.

## Whole-loop motion check

Run check.py with `-- --motion-only` to isolate the continuity audit. Before the second fix this test failed at F91 with 68.06 degrees of rear upper-arm rotation and 71.84 degrees of forearm rotation. The upper-arm test also caught the lead arm near the third contact and the rear arm on F91–96.

The solver rejects transitions over 34.95 degrees in torso space for either segment. It checks the upper arm from 32% of its length out to the elbow, with a 0.075-unit inner radius against the tapered torso proxy. The visible sleeve is wider and may touch the coat. Sleeve rotation follows the arm by parallel transport. A symmetric filter smooths the bee's leg recoil.

The independent check measures both arm segments against a 35-degree limit. It scans animated object transforms and all bee pose bones for rotations over 75 degrees or translation second differences above 1.65 scene units per frame squared. Shape keys and visibility channels are outside that transform test.
