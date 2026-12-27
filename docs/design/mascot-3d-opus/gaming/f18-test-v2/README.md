# F18 guard, second try: natural arms

The owner said the arms of the [first still](../f18-test/) looked broken. This is the same two-hand guard with new arms. 2026-12-26, Blender 5.2.6.

![before and after](before-after.png)

`f18.png` is the full frame, `grip.png` the close-ups.

## What was wrong

The hands were held low, close to a deep belly, so both elbows folded **upwards** and both wrists bent back: a Z shape.
The mesh had not collapsed: at its thinnest it was still 92% of the T-pose.

| | Limit | First still, L / R | This still, L / R | Accepted barista arms |
| --- | --- | --- | --- | --- |
| Elbow below the shoulder-wrist line | above 0 | -.25 / -.11 | .02 / .03 | .01 to .09 |
| Elbow bend | 60 | 82 / 82 | 30 / 42 | 24 to 54 |
| Wrist bend | 30 | 58 / 54 | 27 / 27 | 21 to 56 |
| Twist, upper arm to hand | 60 | 71 / 5 | 55 / 0 | 18 to 57 |

## What changed

- The sword is at chin height and the chest is turned 36 degrees, so the arms reach forward and up in a gentle curve.
- New short sleeves follow each arm out of the coat, with an opening that fits it.
- The hilt is longer: .51 of it is bare between the fists (it was .14). Shorter hilts bent the wrists past the limit.
- Left hand at the guard, right hand at the butt, blade to screen right. Bone lengths, wings and all base meshes except the approved fist arms are unchanged.

## Still off

- The long hilt under the mouth can look a little like a flute.
- The left upper arm is rolled 90 degrees in its shoulder, the most the search allowed. It does not show on a round arm, but it will matter for motion.
- The blade points about 26 degrees away from us, so it looks short. The head is tipped back.
- The sleeve meets the coat with a visible seam. The sleeves are placed for this still only and will not follow an animation.

No one-hand variant was made, because the two-hand grip meets the limits.

## Checks

`f18_check.py`: 21 of 21 pass. With `-- --bad` all 21 fail. On the first still, 7 fail: every arm check and the sleeve fit.
Two checks changed since the first still: only the blade and guard must stay outside the head outline (the hands now cover the chin,
so a new check keeps them off glasses, nose and mouth), and arm visibility starts where the longer sleeve ends.

## Rebuild (PowerShell, repository root)

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-opus/gaming/f18-test-v2"; $o = "$PWD\.local\eyes\f18v2\final"
& $bl -b --factory-startup --python-exit-code 1 -P $d/f18_build.py
& $bl -b $d/f18.blend --python-exit-code 1 -P $d/f18_check.py
& $bl -b $d/f18.blend --python-exit-code 1 -P $d/f18_render.py -- $o --samples 128
Copy-Item $o/main.png $d/f18.png; python -B $d/f18_render.py $o $d/grip.png
```

`armlook.py` measures the arms in any scene with the bee. `f18_solve.py` searched for `pose.json` (search, then `--refine`); give `--out`, or it overwrites it.
It needs `../f18-test/f18_solve.py` and `../blockout/`.
