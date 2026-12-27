# Eye shapes and art polish: previews only

**History.** On 2026-12-24 the owner chose eye B and every polish item, with a red and black check apron
instead of sage. They are now built into `../bee_build.py` and `../barista/barista_build.py`. The scripts here
were written for the earlier model and are not expected to run on the new one; the pictures are the record.

Nothing here changes the model. Both scripts read `../barista/barista.blend`, change it in memory and never save it.
They need Python with Pillow, and the portable Blender 5.2.6 (or set `BLENDER` to its path).

```powershell
python -B docs/design/mascot-3d-opus/eye-options/eye_options.py   # compare.png, --keep-full adds compare-full.png
python -B docs/design/mascot-3d-opus/eye-options/polish.py        # polish.png
```

Drafts: `--samples 48 --out other.png`. Half-closed or closed eyes: `eye_options.py --blink 0.5 --out other.png` (0 to 1).

## Eyes (`OPTIONS` in `eye_options.py`)

- **Now**: the current almond, unchanged.
- **A**: soft almond. Same width as now, about a fifth taller, round corners, larger iris, even lash with round ends.
- **B**: big round eye, larger iris tucked under the lid, one big catch-light.
- **C**: tall oval, iris fills most of the eye, two catch-lights, heaviest lash.

All three close into a smile-shaped line. Halfway through a blink the lash of C sinks into the face,
so C needs an extra in-between shape before it is animated.

## Polish (`CHANGES` in `polish.py`)

Leave any out with `--drop`, for example `--drop apron,biscuit`. `--eye A` or `--eye C` swaps the eyes.

- `eyes`: option B, looking slightly down
- `blush`: soft coral cheeks
- `mouth`: narrower, deeper smile
- `nose`: smaller, warmer button
- `brows`: shorter, even, gently arched, round at both ends
- `glasses`: wire 20% thinner, same size and shape
- `skin`: yellow a little warmer; hair and black parts dark brown-black
- `light`: larger, softer, warmer main light; stronger light from behind
- `backdrop`: warm peach paper with a pale disc behind the head
- `cup`: one sage band
- `biscuit`: a honeycomb biscuit on the empty saucer
- `apron`: sage green instead of cream
