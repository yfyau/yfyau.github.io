# Seven parries v2

[4 s loop](loop.webp) · [Each contact ±2 frames](sheet.png) · [Blender scene](seven.blend)

F00–79 play at 20 fps. The WebP is 1,137,536 bytes at 480 × 480, three Cycles samples. F80 repeats F00. Both fists stay locked, left at the guard. Knees and shoulders drive the lift. The point overshoots for one frame before release. On the jumping cut the blades stay loaded through F59 and both shoes slide 0.265 units. The bee steps back into guard and blinks on F73.

### What moves

Distances are straight-line displacements on the 480 px render from two frames before each contact to the hit. Angles measure the projected rise at the blade base. The two hand columns give the bee's grip centres and the opposing sword hand.

| Hit | Tip (px) | Up (px) | Angle change | Bee L / R (px) | Opponent (px) |
|---|---:|---:|---:|---:|---:|
| F12 | 120.1 | 112.1 | +25° | 19.4 / 5.1 | 52.1 |
| F20 | 87.9 | 83.4 | +18° | 16.5 / 5.4 | 53.4 |
| F29 | 129.5 | 119.2 | +27° | 20.0 / 5.1 | 46.6 |
| F36 | 92.8 | 87.8 | +19° | 17.1 / 5.4 | 50.2 |
| F42 | 114.9 | 107.8 | +24° | 19.0 / 5.2 | 64.2 |
| F48 | 87.5 | 83.4 | +18° | 16.1 / 5.0 | 35.6 |
| F57 | 174.8 | 162.1 | +37° | 26.0 / 5.1 | 46.5 |

### Sword proportions

Minimum blade-to-hilt ratios from evaluated mesh endpoints. Guard measurements use the forward lip. The stricter measurement counts the gold collar as part of the hilt.

| Sword | Guard 3D | Guard on screen | Collar 3D | Collar on screen |
|---|---:|---:|---:|---:|
| Bee | 3.90 | 3.38 | 3.54 | 3.06 |
| Attacker | 3.95 | 3.83 | 3.32 | 3.22 |

Fist spacing fell from 1.05 to 0.96. Tighter fits tested broke arm clearance or wrist limits. The view is wider to hold both long blades. The right hand travels less than the left and torso tilt carries much of the arc.

The attacker’s pommel passes close to the cowl at F46. The nearest incoming steel stays 44 px from the bee’s head. The grip midpoint stays at least 29 px below the mouth.

### Reproduce

Run sequentially here with Blender 5.2.6 and Python with Pillow. The build reuses [F32](../poses-v2/F32.blend) and its modelling dependencies. The checker reopens the saved scene and samples every integer frame including the seam. No subframe test. Both in-memory controls exited 1. The frozen sword registered 0 px and 0° at F12. The F26 corruption broke the wing root, both weapons and the wrist limit.

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$o = Join-Path (git rev-parse --show-toplevel) ".local/eyes/seven2-astra/frames"
& $b @a -P build.py
& $b @a -P check.py
& $b @a -P check.py -- --static   # frozen katana
& $b @a -P check.py -- --bad      # damaged F26
& $b @a seven.blend -P ../../barista/barista_render.py -- $o --frames all --samples 3 --size 480
python -B pack.py $o
```
