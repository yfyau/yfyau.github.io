---
name: bee-character-modeling
description: Use when planning, modelling, posing, animating or reviewing a Blender scene featuring this project's bee mascot, from concept approval to a checked still or loop.
---

# Bee character modelling

Follow the project task flow in `.bee-house/task.md` (done criteria, checks, review,
record). Ask before push or publish.

## Owner rules

- Reuse the whole base model (`Bee` collection: head, hair, glasses, antennae, body,
  limbs, `BeeRig`, four wings) in every scene. Clothes go on top. List any departure
  and get owner approval; past scenes re-meshed or stretched limbs, which is not a
  precedent. The approved face has the round B eyes and blush.
- Use the base wing meshes at their original width and length. Rotate each wing
  about its own base root. Keep the root fixed relative to the chest as it moves.
  Never translate, scale, stretch or reshape a wing to clear clothing or fill the shot.
- Use one camera for the whole loop. The owner decides changes to an approved view.
- Keep rounds short. Show a preview as soon as the owner can judge the change.
  The first carve took over 40 minutes before its look and framing proved wrong,
  because no concept had been shown first.
- In T3, label frames and show images inline using `html_preview` then `html_render`
  with absolute local image paths. Markdown images alone have failed to reach the owner.

## Approval sequence for a new scene

1. **Before Blender**, study real footage. Mark where weight shifts, what leads,
   what stays planted and when contact breaks. Generate a concept image using the
   approved bee as reference. For a sequence, show the changes of pose together.
   Flag impossible reach, reversed forces or camera jumps in the generated art.
   **Wait for the owner to choose the concept before opening Blender.**
2. **Block the motion.** Append the `Bee` and `Studio` collections and the `Studio`
   world from
   `docs/design/mascot-3d-opus/bee-base.blend` into a new scene, set Cycles and save under a new name. Keep the base and
   earlier versions intact. See `docs/design/mascot-3d-opus/README.md` for the rig
   (its rebuild command overwrites `bee-base.blend`; a new scene does not need it). Show a low-resolution loop for timing and weight.
   Resolve motion feedback before spending time on detailed clothes or effects.
3. **Show key stills.** Include the extremes, contact, release and the hardest
   transition. Choose the view where the face, limbs, prop and contact all read
   across those poses. Compare alternatives with the pose held fixed if needed.
   **Wait for owner approval of the poses and camera before the full render.**
4. **Render and inspect.** Keep the approved view and movement. For revisions,
   preview the affected frames alongside their approved counterparts first.
   Deliver the checked result with outstanding defects and untested details.
   Permission to render and acceptance of the finished loop are separate decisions.

## Techniques from the scenes

- **Quick previews.** For square shots, use
  `docs/design/mascot-3d-opus/barista/barista_render.py` on the new scene with
  `-- OUTDIR --frames 0,24,63 --samples 24 --size 480`. Use a fresh output folder
  and replace the carve frame numbers with the poses under review.
- **Wings.** Rotate `WingUp.L`, `WingLo.L` and their right counterparts in chest
  space. Check clearance against the head, sleeves and props through transitions.
  If rotation runs out of room, revisit the outfit or propose a pose change.
  The base has a small wing-root gap. Never close it by moving or scaling a wing;
  adjust the clothing or ask the owner. Do not reuse the old root-gap assertions
  (`barista_check.py`, the final3 carve check); assert base root offset from the
  chest, unit scale and identical mesh instead.
  Reference: `put()` and the PROOF block in
  `docs/design/mascot-3d-opus/snowboard/carve/final4/base_wings.py`. Root offsets and
  scaling in older barista and snowboard scripts, and `docs/design/mascot-3d-opus/snowboard/carve/final4/wing_options.py`, are
  superseded.
- **Hands.** The rig is FK only. Closing the finger curl makes the mesh cross itself,
  so the barista arms were re-meshed around the bar and finger bones no longer move
  them (see `barista/barista_build.py`). Plan props around this.
- **Clothing.** A thick T-pose tube bent over a short span makes corners.
  Trace a bump back to the shoulder, elbow or hood. Rebuild the sleeve along a
  smooth shoulder–elbow–wrist curve and round the hood where it meets the head.
  Reweighting alone left peaks. See
  `docs/design/mascot-3d-opus/snowboard/carve/final4/jacket_build.py`.
  Rebuild any baked garment shapes after changing poses.
- **Plaid.** The owner likes red and black plaid on the apron and snow jacket.
  Store body and sleeve UVs on the rest mesh so the pattern follows the cloth. Watch the
  seam during flexion. See `plaid_jacket()` in
  `docs/design/mascot-3d-opus/snowboard/carve/final3/carve_ride_build.py`.
- **Contact.** Point the outward palm normal against the surface normal. Solve
  shoulder height and wrist reach together. Measure signed gaps at the palm heel,
  centre and fingers on the posed mesh throughout contact. Check penetration and
  unintended sliding relative to the surface. Test the free hand against its intended
  target, such as its own thigh. For sample regions see
  `docs/design/mascot-3d-opus/snowboard/carve/final3/carve_measure.py`.
- **Acting.** Aim the gaze at the task. Check round pupils and catchlights between
  blinks. Key `blink` and leave `blink arc` to its driver. For a turn, try head first,
  then shoulders and hips. Tie effects to contact. In
  `docs/design/mascot-3d-opus/barista/latte_art.py` the stream's landing point
  determines where the foam drawing grows.

The carve scripts above are scene-specific: adapt them, do not run them unchanged
(`jacket_build.py` needs the final3 scene and takes several minutes).

## Check what the viewer sees

- Inspect rendered frames at delivery size, including in-betweens. Compare with the
  approved stills. Look for pointed shoulders, disappearing wings, floating hands,
  sliding patterns, cropped spray and props turning edge-on. Inspect contacts
  without effects too. Snow hid a gap under the heel of a glove.
- Add assertions for measurable defects. An early snow check could pass with zero
  grains. Require nonempty samples and visible spray during the intended frames.
  Compare wing vertices at rest with the base. Assert unit scale and fixed roots
  relative to the chest every frame. Measure projected width to catch a prop
  turning end-on. Confirm each check fails on a known bad case. Keep limits intact.
- Reopen the saved scene and run its checks. Report sampled and full coverage
  separately. Play the encoded loop twice, checking timing, jumps and the seam.
  For an N-frame cycle use phases 0 through (N−1)/N and omit the duplicate end.
  `docs/design/mascot-3d-opus/barista/encode.py` expects exactly 100 frames; for other
  lengths pack with Pillow at the scene's frame duration.
  A passing script cannot judge the pose or replace looking at the frames.
