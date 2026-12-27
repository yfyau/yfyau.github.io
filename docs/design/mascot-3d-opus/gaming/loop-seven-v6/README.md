# Seven parries v6

[Loop](loop.webp) · [Contact sheet](sheet.png) · [Blender scene](seven.blend)

The 505 × 393 motion preview plays 172 exposures at 20 fps (8.6 seconds). F172 duplicates F000 in the scene and is omitted from playback. All motion uses the existing v5 character and bridge assets. The attacker is uniformly scaled to 0.858 of v5, about 20% larger than the matched-height guard study. The bee measures 82% of the opening opponent silhouette from deck to hat, excluding antennae.

| Frames | Attack | Guard |
| --- | --- | --- |
| 18–19 | Overhead | High, give down |
| 28–29 | High side | High, turn up |
| 39–40 | Diagonal | Ride down, roll around the tip |
| 66–67 | Horizontal sweep | Slope down |
| 73–74 | Circling cut | Slope down |
| 80–81 | Thrust | Slope, then lift |
| 112–122 | Jump and press | High, yield and push out |

The bee holds a fixed stance and keeps the left hand at the guard. The grip drops from cheek to chin height as the blade lifts. The guard rolls edge-on between the pupils at F13, F42, F106 and F129. The blade can overlap the rims and antennae in projection. The attacker turns into depth during the drag, drops from above on cut five, advances over F77–81 on cut six and turns the final lowered blade away in depth to separate the projected blades. The feet track a smoothed hip path and can slide. F133–152 holds the lowered weapons before the reset.

The projected angles on the two held frames are 26.7° and 27.4° for the sweep, 48.8° and 43.6° for the descending cut, and 25.6° and 27.8° for the thrust. The checker requires at least 25° on every contact and checks that the bee point extends visibly past the other sword on those three exchanges.

## Rebuild

Run in this directory with Blender 5.2.6 and Python with Pillow. Set `$b` to Blender and `$o` to an absolute scratch directory. The build opens the v5 file and imports its rig and partner helpers. It saves only the v6 scene.

```powershell
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
& $b @a -P build.py
& $b @a -P check.py
& $b @a seven.blend -P render.py -- $o
python -B pack.py $o
```

The checker samples each displayed frame and the closing key. It tests the two blade meshes within 0.0003 scene units at contact, camera separation elsewhere, tip clearance on side changes, head and body collisions, grip, joint angles, wings and seam. The maximum wrist and elbow bends are 28.1° and 53.6°. The minimum projected gap away from contact is 4.59 px at the 616 px scene width. Neither blade crosses a pupil on a displayed frame. These checks do not certify continuous subframe clearance. Append `-- --spoil` to the check command for a failing in-memory blade offset control.