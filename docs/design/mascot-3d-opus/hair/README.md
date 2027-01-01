# Coding v9 hair stills

Run from docs/design/mascot-3d-opus in PowerShell, one process at a time. These commands regenerate only the pairs and the comparison.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
& $bl -b barista/barista.blend -t 2 --python-exit-code 1 -P hair/stills.py
& $bl --factory-startup -b gaming/loop-seven-v9/seven.blend -t 2 --python-exit-code 1 -P hair/stills.py
& $bl -b snowboard/carve/final4/carve_ride.blend -t 2 --python-exit-code 1 -P hair/stills.py
python hair/compare.py
```

For a later loop use apply.py once in memory before frame iteration. It appends the Hair object from coding/v9/typing.blend and assigns its mesh (including crease data, head weights and material) to the scene's existing rigged Hair. No resizing or added thickness. The donor object stays outside the scene. Use a fresh frame destination and include apply.py and typing.blend in any new render signature. The old plaid and alpine drivers skip existing frames. Adapt their output destinations before use, preserving the old receipts. The stills.py boss and snow functions show how to reuse their scene setup separately from output.

Checked every hair vertex against the posed head transform on latte 0/32/64/94/99, boss 0/51/137/211 and carve 0/21/40/60/79. Maximum component error below 0.000004 scene units. Boss and carve before images match the archived frames within one RGB code value. helmet.py samples every 47th hair vertex against the helmet, seats, head and goggle frame at all 80 poses. This measures possible exposure, not shaded pixel coverage. The small dark fringe below the helmet is barely distinguishable in the still.

Estimated Blender time alone on this machine, sequential with two CPU threads and OptiX:

- Latte 100 frames at 960 square, 80 samples. No historical full render log found. latte.log measures 10.8 and 9.9 seconds on frame 94, suggesting 16.5 to 18 minutes if representative.
- Boss 212 frames at 1232 x 960. gaming/swordsman-v11-plaid/hd/render.log records 212 saves in 39m33.5s.
- Snowboard 80 frames at 924 x 720. snowboard/carve/final5-backdrop/alpine.log records frames 1 to 79 in 15m25.8s, about 15m38s for 80.

No animation or encoding was run.
