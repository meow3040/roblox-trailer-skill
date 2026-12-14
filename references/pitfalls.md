# Pitfalls met while making real trailers (and the fix for each)

Read this before the first preview, and again whenever a shot looks wrong.

## Capture
- **Studio renders ~15 fps in a heavy scene**, and video_capture tops out near 30 s real time with dropped frames. Never record in real time: play at `T.speed = 0.3` and retime in post. Each segment covers about 7 trailer seconds (≈ 24 s real).
- **Capture start latency grows** from segment to segment (≈2 s → 7 s of magenta before play). It only costs magenta frames, but check that the live run reaches the segment end. If the capture stopped before the sync frame came back, the end is lost: start the next segment earlier (overlap 0.3–0.6 s).
- **Sync is by the magenta frame.** Always `T.arm(start)` *before* video_capture start. grab.py warns when the first run is not magenta.
- The capture is ~1296x752 of a 1310x764 viewport: treat label coordinates as viewport-normalised and map with `src_size` in trailer.json.
- video_capture works only in the Client DataModel of a playtest.

## Things that don't render or don't load
- **BillboardGuis** (above-head text, "!", money pop-ups) often don't render at all in a captured playtest. Don't fight it: record positions with `T.label` and draw them in post (dumpLabels → `label_dumps`).
- **The game's own animations** (guards, pets) may be owned by another account and never load (`AnimationTrack.Length` stays 0). Use procedural motion: hop (`abs(sin)`), bob, tilt, squash, turn. The default R15 animations in `T.ANIM_IDS` always load for the actor.
- Game scripts reset `LocalTransparencyModifier`; the director re-applies `hideList` every 10 frames.

## Geometry
- **Raycasts hit invisible parts** (spawn detectors, zone triggers, barriers) — the actor ends up floating 150 studs up. Find the real ground once (check a few points) and use a constant `G`.
- **Model facing varies.** Check each model with one preview; `T.yaw(dir, fy)` takes an extra `fy` (0 or π) for models that face backwards.
- `T.mk(src, height)` sets the size; very small creatures read badly — scale pets/creatures ×1.4–1.6 for pen shots.

## Camera / staging
- Camera ends inside a guard or wall: move the camera to the side, not just back. Preview every shot at its middle time.
- **The actor hides the subject** in reward shots (hatch, unlock): put the actor beside the subject, facing it, camera 3/4 front of the subject. Don't push in on the actor's back.
- A subject far away looks tiny: use FOV 55–62 and a camera 15–20 studs from a 8–12 stud subject.
- **Day/night cycles** turn the sky black mid-session: keep `T.clock = 14.2`.
- Hide every HUD (the director does) — a stray HUD frame in one segment shows as a flicker after splicing.

## Post
- Headlines sit at y≈125 and subtitles at y≈228: start a headline after any label that sits in the top quarter, or move the label.
- Money HUD (top right) collides with long headlines: start it with the money headline, not before.
- Re-shooting one shot is cheap: record just that range, add it to `capture.segments` with its own switch-in time, and add the old segment again after it (a segment may appear twice).
- Big punch zooms and light rays can cover the subject of a reward shot for ~1 s. That is fine for hype; if the user wants the creature visible, centre the rays away from it or shorten the window.

## Found on Sky Lasso (December 13, 2026)
- **Creatures built from several loose parts** (a body plus mesh and wing parts, not one Model with a pivot) do not fit `T.mk`/`T.place`. Clone them with the game's own builder, store each part's CFrame relative to the body, and pose all parts from one body CFrame per frame; flap wings with the game's own wing function. One small `T.cre(id, size)` + `T.fly(o, cf, flapT)` pair covered every creature shot.
- **Hide the live creatures and pens** of the game (`T.hide` plus a `ChildAdded` hook for new spawns): they move on their own and break the "pure function of time" rule. Re-create the ones you need as clones.
- **A trailer catches model-facing bugs.** One creature showed its back in a close-up whose formula worked for the others: its mesh faced +Z, so it also flew backwards in the game. Rotate it in the shot, and tell the user it is a game bug.
- **`T.preview` after `T.seg`** showed only magenta until the sync frame was hidden; `T.preview` now hides it.
- **The camera ends up inside the central tree / a building** in wide or low shots: check every shot at its middle, and pick montage spots on open ground.
- **Coin pop-ups do not need a label dump.** For a short money moment, hand-placed `popups` (alternate left and right x so they never overlap) are faster than `dumpLabels`. Keep the dump for labels that must follow a moving object.
- `grab.py` may print many "non monotonically increasing dts" lines from ffmpeg; they are harmless (the frame count and the magenta runs are what matter).
- **SendUserFile allows 30 MiB for phone viewers**; a 42 s CRF 17 1080p trailer is ~105 MB. Send the full file for upload plus a 720p CRF 25 copy (~17 MB) to watch on the phone.
- If the game's currency is not money, skip the `money` HUD (it draws "$") and use pop-ups + coin rain.

## The place itself
- Scripts with headers such as "Saved by UniversalSynSaveInstance" mean the place was copied from someone else's game, and its assets/animations belong to another account. Tell the user in one line: publishing a trailer for it risks a takedown. Still make the trailer if they ask.
- Never close or switch the place without asking. All trailer work is client-side in a playtest: stopping the playtest removes it, and the place file is never changed.
