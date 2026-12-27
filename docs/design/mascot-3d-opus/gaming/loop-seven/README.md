# Seven parries · rough motion study

[Loop](loop.webp) · [Each hit ±1 frame](sheet.png) · [Scene](seven.blend)

480 × 480, 20 fps, three Cycles samples, 1,497,860 bytes. Play F00–79. F80 is the seam key. The locked camera frames the bee on the left. Both fists stay closed, left at the guard. The opponent winds up for hits on F12, 20, 29, 36, 42, 48 and 57. The blades stay loaded through F59. The bee slides 0.265 units, recovers one foot at a time and blinks on F73.

## Checks and limits

The check reopens the saved scene and measures all 81 integer samples. It checks both grips, the opposing arm and sword, contact within 0.0003 units, flash timing, face clearance, wing roots, footwork, arm limits and matching visible geometry across the seam. Shifting both hilts and a wing root and twisting the wrist on F26 in memory triggered exit 1.

Peak elbow 51.57°, wrist 28.42°, twist 21.44°, turn 47.38°, crease 8.42°. Thickness spans 0.954–1.008 of rest. One sleeve setup works throughout. Right upper arm penetration reaches 0.0292 against the 0.030 limit at F36. The far forearm is foreshortened. The incoming tip passes within four pixels of the face at F18. Fast arcs have no motion blur. No subframe collision test.

## Rebuild

Run sequentially here with Blender 5.2.6 and Python with Pillow. Keep the sibling modelling folders, including [F32](../poses-v2/F32.blend), for the original meshes, rig and set. The saved [guard fit](guard.json) makes fitting optional.

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$o = Join-Path (git rev-parse --show-toplevel) ".local/eyes/seven-astra/frames"
# & $b @a ../poses-v2/F32.blend -P fit.py
& $b @a -P build.py
& $b @a -P check.py
& $b @a -P check.py -- --bad  # expected exit 1
& $b @a seven.blend -P ../../barista/barista_render.py -- $o --frames all --samples 3 --size 480
python -B pack.py $o
```
