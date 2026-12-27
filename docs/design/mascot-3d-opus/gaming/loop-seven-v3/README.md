# Seven parries v3

[Four-second loop](loop.webp) · [Seven contacts](sheet.png) · [Swordsman only](attacker.png) · [Blender scene](seven.blend)

The loop runs at 20 fps, 768 × 480, 1,915,292 bytes. A landscape frame keeps the bee large and leaves the full overhead draw in view. The bee opens at 27° with 18 px between the blades. Its left fist stays at the guard and the right anchors the butt. The new opponent wears a conical hat, split pleated trousers and a trailing scarf. Both hands follow separate points on the hilt. Elbows bend 52–135° from straight. The feet stay planted until the leap.

The only blade effect is a soft, translucent exposure. It follows the actual sweep for the contact frame and, if the preceding tip travel exceeds 85 px, one drive frame. Measured opacity peaks at 16.34% and fades to zero on all edges. The guard, windup and recovery have no blade effects. Each contact gets a single white flash and four frames of sparks. Blades stay loaded F57–59. The bee slides 0.265 units through F61, steps back by F71 and blinks at F73. F80 repeats F00.

### Motion at contact

Screen travel from two frames before each hit to the hit. Angle is measured at the bee's blade base. The last column tracks the opposing grip centre.

| Hit | Attack | Bee tip (px) | Up (px) | Angle | Bee L / R (px) | Attacker (px) |
|---|---|---:|---:|---:|---:|---:|
| F12 | Overhead | 154.9 | 137.4 | +23° | 27.7 / 8.0 | 93.5 |
| F20 | Side cut | 130.1 | 126.7 | +19° | 30.4 / 19.4 | 55.4 |
| F29 | Diagonal | 157.7 | 141.5 | +24° | 26.4 / 4.8 | 70.1 |
| F36 | Thrust | 143.4 | 135.8 | +21° | 30.5 / 15.9 | 87.0 |
| F42 | High cut | 147.7 | 128.7 | +22° | 25.9 / 6.1 | 72.1 |
| F48 | Low sweep | 123.4 | 121.2 | +18° | 30.0 / 20.8 | 53.8 |
| F57 | Leaping cut | 237.6 | 218.7 | +37° | 38.0 / 7.5 | 102.3 |

### Checks and limits

The bee's blade is 5.75 units, down 11.3% from 6.48. The opponent's blade was rebuilt at 3.79 units to suit the larger two-handed fighter. Minimum blade-to-hilt ratios use evaluated mesh endpoints. The stricter collar measurement includes the gold sleeve in the grip.

| Sword | Guard 3D | Guard on screen | Collar 3D | Collar on screen |
|---|---:|---:|---:|---:|
| Bee | 3.56 | 3.17 | 3.51 | 3.12 |
| Swordsman | 3.44 | 3.19 | 3.37 | 3.12 |

The checker reopened the saved scene and passed F00–80. All three in-memory negative controls returned 1. Showing the F12 exposure on the F10 windup failed the guard check. Freezing the katana gave zero travel and rotation on F12. Damaging F26 broke the wing root, hand, hilt and attacker grip checks. Only integer frames were evaluated.

Viewed four consecutive frames of each attack in isolation and in the duel. The two fists remain distinct. The side view stacks the forearms during the overhead draw. The low sweep and thrust are closer in silhouette than the high and low catches. The bee's short arms keep the rear hand relatively still on the diagonal beat.

### Reproduce

Run sequentially here with Blender 5.2.6 and Python with Pillow. The build reads [F32](../poses-v2/F32.blend) and the earlier rig helpers. Cycles uses three samples for the duel and two for the isolated character.

```powershell
$b = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
$o = Join-Path (git rev-parse --show-toplevel) ".local/eyes/seven3-astra"
& $b @a -P build.py
& $b @a -P check.py
& $b @a -P check.py -- --trail   # expected exit 1
& $b @a -P check.py -- --static  # expected exit 1
& $b @a -P check.py -- --bad     # expected exit 1
& $b @a seven.blend -P render.py -- "$o/attacker" --attacker
& $b @a seven.blend -P render.py -- "$o/frames"
python -B pack.py "$o/frames" "$o/attacker"
```
