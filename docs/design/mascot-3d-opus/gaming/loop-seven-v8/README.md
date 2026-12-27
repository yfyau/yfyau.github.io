# Seven parries v8

[Motion preview](loop.webp) · [Contact and transition sheet](sheet.png) · [Scene](seven.blend)

Rough pass at 505 × 393, 20 fps and 8.6 seconds. Frame 172 closes the loop and is omitted from playback. The seven first contacts remain at 18, 28, 39, 66, 73, 80 and 112.

The opponent advances on the lead foot and collects the rear foot, reversing that order to retreat. The feet stay anchored between steps. The jump loads through F103, leaves the deck after F104, lands front foot first at F111 and compresses through F113. The torso is fitted to the available reach of both arms and legs. The knees pivot clear of the deck and the lower gaiter caps end inside the boots. The sword keeps the v7 contact path, with revised links around F61, F69 and F82.

The bee retains the recoil. At F113 the head settles closer to the chest. During the four guard rolls the hands lower together by 0.041 scene units and the guard rolls 22° off its old edge-on orientation. The blade still passes over the rims. The roll measures about 3.1 px across the middle of the blade at preview size, tapering toward the point.

## Rebuild

Use Blender 5.2.6, Python with Pillow, and the adjacent v5 helpers, v6 renderer and v7 base. Set `$b` to Blender and `$o` to an absolute scratch directory.

```powershell
$a = @('-b','--factory-startup','-t','2','--python-exit-code','1')
& $b @a -P build.py
& $b @a -P check.py
& $b @a seven.blend -P ../loop-seven-v6/render.py -- $o
python -B pack.py $o
```

The checker samples displayed poses, F72.5 and the closing key. It compares camera and unchanged attack transforms against v7, measures planted sole drift, jump and landing, limb lengths, blade turn angles, contacts, recoil, neck mesh overlap and guard width. It checks the blade midpoint at preview scale. It does not certify all subframes. For a negative control, append `-- --file ../loop-seven-v7/seven.blend` to the check command.
