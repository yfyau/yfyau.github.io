# Jason Bee · Coding portrait

Open [compare.html](compare.html) directly from this checkout. The left column reads the existing files in [public/v2/mascot](../../../public/v2/mascot/). The right column reads this pilot. Both columns use the same square display size. The two WebPs run on their own clocks. Use **Show v1 on left** to replace the originals with the byte-preserved [first still](still-v1.png) and [first loop](typing-v1.webp). At wide viewport sizes each image is capped at 544 CSS pixels. Open the files directly to inspect full resolution.

- [jason-bee.blend](jason-bee.blend) contains the scene and animation. Frame 1 is the rest pose.
- [still.png](still.png) is the transparent 1792 × 1792 portrait.
- [turntable.png](turntable.png) shows front, profile, rear and three-quarter views in reading order, on white. The camera orbits the entire setup, so the stool legs line up behind the boots and rail in front view.
- [typing.webp](typing.webp) is a transparent 960 × 960 loop, 60 frames at 30 fps, 2,000 ms, **351,680 bytes**.

## Reproduce from the repository root

Tested in PowerShell with portable Blender 5.2.6 LTS, an RTX 3060 12 GB, Python 3.11 and Pillow 12.2.0. Blender supplies NumPy. No network, project packages or add-ons beyond bundled Cycles are needed. Set the Blender path if the portable folder differs. These commands regenerate the outputs in place, including the saved scene. Keep manual edits in a separate copy.

```powershell
$bl = "$env:LOCALAPPDATA\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe"
$d = "docs/design/mascot-3d-2026-12-23"
& $bl -b --factory-startup --python-exit-code 1 -P "$d/build.py" -- still
& $bl -b --factory-startup --python-exit-code 1 -P "$d/build.py" -- views
& $bl -b "$d/jason-bee.blend" --python-exit-code 1 -P "$d/check.py"
& $bl -b "$d/jason-bee.blend" --python-exit-code 1 -P "$d/animate.py"
python -B "$d/encode.py"
```

Each command should return zero before continuing. Use `-- build` in place of `-- still` to save just the scene, or `-- test 4` to preview frame 4 at 1088 px without saving the scene. Intermediate renders and the timeline go to `.local/bee23/`. The scripts select OptiX on this machine. Wall times here include Blender startup and vary with GPU load.

| Stage | Settings | Time |
| --- | --- | ---: |
| Build, save and still | 80 samples, orthographic 49° azimuth, 10° elevation | 20.0 s |
| Rebuild and render four views | 1000 px each, 32 samples, 14° elevation | 19.8 s |
| Reopen and check | 60 animation frames and endpoint | 1.8 s |
| Reopen and render motion | 36 samples, 23 distinct poses | 83.2 s |
| Assemble sheet, encode and decode loop | Pillow, WebP quality 87, method 5 | 2.3 s |

Cycles uses fixed sampling, denoising, five area lights, a soft world fill, transparent film and Khronos PBR Neutral. The saved scene is set up for the high-resolution still. Use the animation script for the smaller loop.

## Changes in the second pilot

- Thirty separately swept locks cover a smooth undercoat. Rounded fringe sections part above the glasses. Shorter locks span the crown without meeting at one pole.
- Four translucent wings extend back from mirrored sockets on the jacket. The pale glints are soft material responses to surface orientation, with no floating highlight geometry. The rectangular desk, legs, seat supports and foot rail are symmetric. A transparent ground material fades out around the eight leg footprints and the seat. This is a procedural contact shadow. Moving the furniture requires moving the matching shadow centers in [build.py](build.py).
- The trackpad and space bar face the bee. The thumbs land on the space bar, the little fingers on the adjacent row and the other digits on the home row. A raised jacket hem clears the thighs. The folded collar wraps the back of the neck and the edging forms closed curves.
- Both pupils have the same local offset toward the laptop. The cheeks warm gradually near the eyes. Upper and lower eyelids and the lash move over fixed eye surfaces using shape keys.
- The cuffs stay planted. Each **07 • Wrist** pivot and its glove's **Reach** and **Curl** keys combine a small wrist movement with finger flexion. The two stroke shapes reverse which fingertips rise highest. Five digits rise together on each hand with alternating three- and four-frame ascents. The keys themselves stay still. The 30-frame hand phrase repeats twice, with a single blink in the second phrase.

[animate.py](animate.py) caches repeating animated transforms and shape-key values rounded to six decimals. [encode.py](encode.py) keeps stationary surroundings from the first render and blends in moving hand and eye regions with feathered edges. All moving parts come from Blender renders. Revisit the cache and regions if changing the camera, lighting, timing or rig.

## Verification and limits

[check.py](check.py) reopens the saved scene in Blender. It evaluates the deformed meshes at every frame, finds contact vertices inside ten key footprints at rest, checks simultaneous lift and tests that no glove vertex drops below key height. It compares all object transforms and shape keys across frames 1 and 61. The endpoint is excluded from playback. It checks keyboard orientation, wing symmetry and socket attachment, mirrored furniture supports and selected surface pairs for intersection. These include the jacket and its edging against the legs, the jacket and cuffs against the desk, the cuffs against the laptop base, and the wings against the head. These are targeted checks. The character is assembled from overlapping sculpted pieces and has no general collision solver.

I inspected the final four views and the 1792 px still. I compared the coding portraits at 1088 and 544 px, and checked the September three-quarter study against the new proportions. I inspected decoded hand crops for frames 1–30 and 60 and blink crops for frames 34–42. I saw no visible hand penetration or clipping in the sampled views. The encoder decoded all 60 frames and checked transparency at the corner, repeat and duration. Headless Chrome opened the comparison from disk at 1280 × 1540 with equal 544 px image columns. The original v1 files were copied before regeneration and verified by SHA-256.

## What still reads differently

At 544 px the current illustration still has a clearer silhouette around the hands and feet. In the pilot the symmetric swept-back wings on the far side are hidden in the portrait. The laptop hides part of the far hand, and the nearer table legs cover parts of the stool and shoes. The two black chest bands are visible but the lower band has less space above the hands. The wider gloves close the bright gap between the fingers at rest. A small warm reflection remains on the deck below the raised wrist.

At full size the front locks are longer and the nape more regular than in the approved study. The hair, glove finish and facial shading are smoother than in the current art. The far pupil looks narrower from this angle. The pilot has a stronger blue jacket, a longer skirt and a darker keyboard. The wrists and fingers articulate more locally than v1, though the repeated phrase still looks rehearsed. No individual key depressions, independent finger controls or breathing motion were added.

**Added after the v2 review:** heavier lids and raised lower lids make the expression read tired or sideways, unlike the calm focus of the current art; brow and smile ends stay blunt; the sleeve corners are sharp in front view; the wings still look more solid than the reference. Verdict: v2 loses to the current art at 544 px; the site keeps the current art.

## Provenance

The owner supplied the character design. Visual references include the existing coding still and loop and the [approved September baseline](../mascot-3d-2026-09-18/jason-bee-approved-baseline.png). The scripts author the geometry, materials, lighting and rig directly in Blender. The references are linked for comparison only. There are no downloaded assets, embedded artwork or added project dependencies. No new license or redistribution rights are asserted here.
