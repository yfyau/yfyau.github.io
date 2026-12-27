# Seven parries v7

[Loop](loop.webp) · [Impact sheet](sheet.png) · [Scene](seven.blend)

172 frames at 20 fps, 505 × 393. The first contact stays in the v6 pose at F18, 28, 39, 66, 73, 80 and 112. The torso compresses and retreats, the head peaks one frame later, and the rear shoe steps before the front. The seventh bind has the deepest compression. The step and recoil curves are keyed in playback frames after the flow v8 time warp.

The hips tilt back and turn to keep both short legs in reach. The chest carries the wings and tips the sword into the impact. Each shoe lifts again before returning. The seventh recovery is longer to follow the sustained bind. During sustained contacts a depth adjustment keeps the curved edges together. The v6 attacker, camera and brief edge-on guard rolls are retained.

At the 616 px reference width the chest midpoint travels 9.7–11.9 px back and 5.9–7.3 px down on the first five impacts. The thrust moves 9.1 px back and 3.2 px down. The final bind moves 12.6 px back and 10.6 px down.

## Rebuild

From this directory, set `$b` to Blender 5.2.6 and `$o` to an absolute scratch directory. Packing needs Python with Pillow.

```powershell
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
& $b @a -P build.py
& $b @a -P check.py
& $b @a seven.blend -P ../loop-seven-v6/render.py -- $o
python -B pack.py $o
```

The checker compares the saved scene with v6 at every displayed sample, the F72.5 turn and the duplicate closing key. It tests recoil timing, shoe plants, rig lengths, wing motion, grip, blade contact and clearance. It does not certify continuous motion between samples. To test rejection of a stationary bee, append `-- --file ../loop-seven-v6/seven.blend` to the check command.
