# One deflect · rough motion study

[Loop](loop.webp) · [Every fourth frame](sheet.png) · [Blender scene](loop.blend)

Cycles, 480 × 480, 3 samples, 20 fps. WebP size 1,452,424 bytes. F00–79 play once in four seconds. F80 duplicates F00 for interpolation and is excluded from playback. F00 breathes into a two-step catch, the torso sinks under the descending blade, F32–33 hold contact, F40 throws the strike clear, and the rear hand opens into F56. The flick includes a short hop. Planted shoes hold their position and orientation.

The five [approved scenes](../poses-v2/) supply the exact bone and sword transforms. The left palm carries the guard throughout. The right hand keeps its axial position at the butt on F18–40 and rolls around the shaft as the approved poses require. A finger shape key wraps the open mesh onto the approved fist before the topology change. Both sleeves use the same weights throughout. The tails share a resampled profile, with a delayed wave driven from the knot. The wings only rotate at their original anchors.

## Checks and limits

Reopened the saved scene and measured every integer frame, including F80. Maximum error against the five source poses was 0.000001 across bone and sword matrices. No frames exceeded the F18 arm limits. Peaks were 52.61° elbow, 29.46° wrist, 59.44° twist, 49.64° centreline turn in 0.20 units, 14.74° crease and 0.067 trim gap. Thickness stayed between 0.949 and 1.008 of rest. The upper arm approached the body limit at F05 (0.02954 inside, limit 0.030). Both grips and paired grounded shoe samples drifted at most 0.000002 units. The tightest face clearance for the blade and guard was 0.0045 picture widths at F32–33.

F18 retains the original intersections between both upper wings and the back of the skull. The wings beat quickly around that pose. The right fist passes close to the cheek in projection at the catch and release. The fastest sword turn is about 46° into F14. The right hand changes topology at F17 and F43, so this is a baked sample-by-sample study. Checks cover the integer frames and sampled mesh clearances. No subframe or fabric simulation was run. The in-memory F26 corruption test exited 1 on hilt, wrist and wing failures.

## Rebuild

From this directory with Blender 5.2.6 and Python with Pillow. The saved offsets keep the build deterministic. To regenerate those parameters, run the optional bounded fit before the build.

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$o = Join-Path (git rev-parse --show-toplevel) ".local/eyes/loop-astra/frames"
# & $b @a -P fit.py
& $b @a -P build.py
& $b @a -P check.py
& $b @a -P check.py -- --bad  # expected exit 1, in-memory changes only
& $b @a loop.blend -P ../../barista/barista_render.py -- $o --frames all --samples 3 --size 480
python -B pack.py $o
```
