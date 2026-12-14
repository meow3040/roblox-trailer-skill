---
name: roblox-trailer
description: >-
  יצירת טריילר רשמי אופקי למשחק Roblox בסגנון טריילרי סימולטור היפ ("CLEAN SWEEP! Official Trailer"):
  40–48 שניות, 1920x1080, בדיוק 30fps, צילומים אמיתיים מתוך המשחק ב-Roblox Studio שקלוד מביים בעצמו
  (מצלמה, דמות שחקן, יצורים, אפקטים), כותרות צועקות באנגלית, תוויות כסף ו-"!", שכבת דופמין (זום לפי הביט,
  פאנצ'ים ורעידות, קווי מהירות, קרני אור, גשם מטבעות, הבזקים), מוזיקה וסאונד מסונתזים ולוגו + PLAY NOW.
  סגנון שני: סרטון נקי לדף המשחק (30 שניות, משחק אמיתי בגוף ראשון, כיתוב לבן קטן למעלה, כרטיס סיום מטושטש
  עם שם המשחק ו-"Play free on Roblox"), כמו בסימולטורים המובילים. כברירת מחדל מכין את שני הסגנונות.
  השתמש בסקיל הזה תמיד כשמבקשים טריילר / trailer / סרטון פרומו / סרטון למשחק Roblox / "תעשה לי טריילר כמו זה"
  עם קישור ליוטיוב, סרטון לדף המשחק או לטיקטוק של משחק Roblox, או "עוד טריילר כזה" למשחק אחר —
  גם אם לא נאמרה המילה trailer. נהל את השיחה בעברית; הטקסט בסרטון באנגלית.
---

# Roblox Trailer

Make two videos for the Roblox game open in Studio, a hype trailer (Style A) and a clean game-page video (Style B), from the game's own world and models, with no recording by the user. Proven on two games (Clean 'Em All, Steal an Egg); every script here was used to ship one.

**Run so far (December 2026):** `director.luau` ran in a Studio playtest (actor with run animation, scaled prop, label dump, cleanup). `assemble.py` rebuilt the Steal an Egg frames pixel-identical to the shipped trailer; `comp.py` and `audio.py` produced its frames and a 42.0 s mix. Sky Lasso (December 13, 2026): the whole pipeline from scratch on a new game, 42 s, 6 segments + one re-shot shot, about 2.5 hours.

Output, both 1920x1080, exactly 30 fps, H.264 + AAC, loudness −14 LUFS, sent to the user together with SendUserFile:
- `<Game>_Trailer_30fps.mp4` (Style A, 40–48 s)
- `<Game>_GamePage_30fps.mp4` (Style B, 30 s)

**Ground rules**
- Talk to the user in Hebrew. On-screen text is English, ALL CAPS, short.
- 30 fps exactly. Users notice 60 fps or a variable rate; check with ffprobe before sending.
- Claude stages and records everything. Don't ask the user to record or move the camera.
- Work only in the **Client** of a playtest Claude started. Don't close, switch or save the place; stopping the playtest undoes everything. Confirm which Studio instance by its name if more than one is open.
- If scripts look copied from another game (see `references/pitfalls.md`, last section), say so in one line.

Read `references/pitfalls.md` before the first preview. It lists every problem met so far with its fix.

## Two styles: make both

| | **A. Hype** (default) | **B. Clean showcase** |
|---|---|---|
| Where it goes | YouTube, TikTok, ads | the video on the game page (it autoplays **muted** there) |
| Length | 40–48 s | 30 s (the format top games use; the page allows up to 60 s) |
| Look | shouted gradient headlines, hit words, dopamine layer, letter-by-letter logo | real gameplay, one small white caption, no effects added on top |
| trailer.json | `assets/example_trailer.json` | `assets/example_clean_trailer.json` (`"style": "clean"`) |

Style B is described in its own section below; steps 1, 3–7 and 10 are the same for both.

**By default make both, in one session.** Make only one when the user asks for one style. The two share most of the work:
1. **Explore once** (step 1).
2. **One plan table** with both shot lists, A (42 s) then B (30 s). Show it in Hebrew, then go on unless the user objects.
3. **One director, one cast** (step 3). Write two shot functions, `shotsA` and `shotsB`; B reuses A's positions, ground heights and models.
4. **Record A, then B, in the same playtest:**
   - A: `T.SHOTS = shotsA; T.TOTAL = 42`, segments into `<work>/A`;
   - B: `T.SHOTS = shotsB; T.TOTAL = 30`, segments into `<work>/B`.
   - If the game saves to a real DataStore, take the save snapshot once before A and restore it once after B.
5. **Steps 6–10 for each**, each with its own `trailer.json`. Run the composites of A and B in parallel.
6. **Send both files in one SendUserFile call**, and report each video section by section.

Time for a new game: about 3 hours for both. A alone takes 2–2.5 hours; B adds about 45 minutes, because the cast and positions already exist.

## Pipeline (about 2 hours for a new game)

| Step | Where | Script |
|---|---|---|
| 1. Explore the game | Studio, Edit DataModel | execute_luau, search_game_tree |
| 2. Write the shot plan | chat | — |
| 3. Build the director | Studio, playtest Client | `scripts/director.luau` |
| 4. Preview every shot | Studio | `T.preview(t)` + screen_capture |
| 5. Record segments | Studio + disk | video_capture, `scripts/grab.py` |
| 6. Dump label positions | Studio | `T.dumpLabels` |
| 7. Retime to 30 fps | disk | `scripts/assemble.py`, `scripts/sheet.py` |
| 8. Captions + dopamine layer | disk | `scripts/comp.py` |
| 9. Music + SFX | disk | `scripts/audio.py` |
| 10. Encode, check, send, clean up | disk + Studio | ffmpeg, ffprobe |

Steps 7–9 read one config file, `trailer.json`. Start from `assets/example_trailer.json` (the Steal an Egg trailer) and change the values.

### 1. Explore the game (15 min)
Find what the trailer can show. Look for:
- the map: spawn, zones/worlds in order, safe areas, shops, pens/plots (positions and ground height);
- models that sell the game: creatures/pets, eggs/boxes, enemies/guards/bosses, the biggest and rarest things (usually in ReplicatedStorage);
- particle templates (hatch, sparkle, coin) to reuse with `T.emit`;
- names worth shouting: currency, rarities (Secret, Mythic…), mutations, zone names.

### 2. Shot plan (the beat sheet)
Every hype trailer here follows the core loop, then escalates. Template for 42 s (frames at 30 fps):

| Time | Section | Headline example |
|---|---|---|
| 0–2.3 | establishing shot from the sky, player drops in; **landing = first impact, beat starts here** | THUD! |
| 2.3–5.5 | player in the hub, goal in sight ("!") | — |
| 5.5–15 | the core action with danger (steal / fight / collect / escape) | STEAL EGGS! / DON'T GET CAUGHT! |
| 15–20 | the reward moment: hatch / open / unlock, flash + rays | HATCH BRAINROTS! |
| 20–24 | numbers go up: pop-ups + money HUD + coin rain + JACKPOT | EARN CASH! |
| 24–30 | variety montage, 1.2 s per zone, subtitle = zone name | NEW WORLDS! |
| 30–34 | the biggest and rarest things (giant creature stomping, legendary flyover) | GIANT …! |
| 34–37 | one special mechanic (mutations, rebirth, trading, bosses) | MUTATIONS! |
| 37–42 | logo over a wide shot of the world + PLAY NOW! / ON ROBLOX | — |

Rules that keep it punchy: a cut every 1.2–2.5 s; a headline on every section; a hit word on every impact; the logo built from the game's name letter by letter. Show the plan to the user in Hebrew as a short table before building, then go on unless they object.

### 3. Director (Studio)
1. `start_stop_play` → true. Wait for the character.
2. Run the whole of `scripts/director.luau` with execute_luau (datamodel_type "Client"). It sets up `_G.TR` (called `T` below): HUD hidden, magenta sync frame, render loop.
3. Build the cast once:
```lua
local T, V = _G.TR, Vector3.new
T.makeActor()                                   -- clone of the player's avatar, R15 anims: idle walk run jump fall cheer
T.hide(workspace.Guards.Desert)                 -- hide real NPCs you replace with clones
local guard = T.mk(workspace.Guards.Desert, 7)  -- clone scaled to 7 studs tall, parked out of sight
local egg   = T.mk(game.ReplicatedStorage.Eggs["Dino Egg"], 3)
```
4. Write the shots as **one pure function of time**. Never use os.clock or state inside it: the same `t` must give the same frame, so preview, recording and label dumps agree.
```lua
local G = 67.6  -- real ground height (see pitfalls: raycasts hit invisible parts)
T.SHOTS = function(t)
	local f = T.f
	if t < 2.3 then                                     -- S1 drop-in
		local u = f.u(t, 0.6, 2.32)
		T.actor(V(520, G + 40 * (1 - u * u), -370), V(1, 0, 0), u < 1 and "fall" or "idle", t)
		T.cam(V(500, G + 8, -390), V(520, G + 10 - 6 * u, -370), 70)
		T.shake(t > 2.32 and 0.8 * math.exp(-(t - 2.32) * 6) or 0, t)
	elseif t < 5.6 then                                 -- S2 goal in sight
		T.actor(V(522, G, -372), V(1, 0, 0), "idle", t)
		T.cam(V(512, G + 6, -380), V(600, G + 2, -364), 60)
		T.label("ex", "!", V(600, G + 9, -364), f.backOut(f.u(t, 3.9, 4.2)))
	end -- … one branch per shot
end
T.EV = { {2.32, function() T.emit(game.ReplicatedStorage.Particles.Land, V(520, G, -370), 30) end} }
```
Helpers: `T.f.u(t,a,b)` progress 0..1, `T.f.eio` ease, `T.f.backOut` pop, `T.place(o, groundPos, yaw, extraCFrame, scale)`, `T.yaw(dir, fy)`, `T.park(o)`, `T.actor(pos, dir, anim, animTime)`, `T.cam(pos, look, fov)`, `T.shake(amount, t)`, `T.label(key, text, worldPos, scale, transparency)`, `T.emit(template, pos, n)`. Procedural life for models whose animations don't load: hop `abs(sin(t*9))*0.6`, bob, tilt via the `extra` CFrame of `T.place`.

To change one shot later, wrap instead of rewriting: `local prev = T.SHOTS; T.SHOTS = function(t) prev(t); if t >= 15.4 and t < 20.4 then … end end`.

### 4. Preview every shot
`T.preview(t)`, then screen_capture, at the middle of each shot (and at impacts). Check: the subject is visible and big, the actor doesn't block it, the camera isn't inside anything, daylight, no HUD. `T.err` holds the first error from the shot function; read it after every change.

### 5. Record (≈ 10 min)
Studio renders ~15 fps, so record in slow motion (`T.speed = 0.3`) in segments of ~7 trailer seconds each, then retime. For each segment `[a, b)`:
1. execute_luau: `_G.TR.arm(a - 0.3)` (shows magenta, holds the start frame)
2. video_capture start (Client)
3. execute_luau: `return _G.TR.seg(a - 0.3, b + 0.15, b - 0.3)` (plays, then shows magenta again)
4. video_capture stop
5. `python scripts/grab.py <capture folder from the stop result> <work>/s<N>`: it prints the magenta runs; a good one is `magenta, live, (magenta)`.

From the 4th segment on, start 0.6 s before the boundary (capture latency grows). Put segment boundaries inside a continuous shot or on a cut; switching happens at `switch_in` in trailer.json. Re-shoot a bad shot alone and splice it (see pitfalls).

### 6. Labels
`return _G.TR.dumpLabels(f0, f1, 2)` in chunks of about 400 frames (tool output size). Save the text with Write into `<work>/labels.txt`, list it in `label_dumps`, and give each key a colour and size in `label_style`. Use `labels` (explicit keys) for hand fixes and `popups` for rising "+$" numbers.

### 7. Retime
`python scripts/assemble.py trailer.json <work>` → `<work>/frames/f0000.png …`. It must print `gaps 0 | missing []`. Then check a contact sheet: `python scripts/sheet.py <work>/frames sheet.png 24,66,150,...` and look at it (Read the png). Also check the frames on each side of every segment switch for jumps.

### 8. Composite (≈ 5 min)
Test 10–12 frames first (`python scripts/comp.py trailer.json <work>/frames <work>/comp 300 301`), look at a sheet, fix overlaps, then render everything in 4–6 parallel ranges.

trailer.json fields, all in frames at 30 fps:
- `heads` [start, end, TEXT, COLOR, [[start, end, SUBTITLE]]], `hits` [frame, TEXT, COLOR, rotation, x, y]
- `money` {hud [start, end], steps [[frame, total]]}, `popups`, `labels`, `label_dumps`, `label_style`
- dopamine layer: `beat` {start_frame, bpm} (zoom pulse on every beat), `punch` [frames] (big zoom + shake), `rumble` [[a, b]], `speed_lines` [[a, b, strength]], `rays` [[a, b, x, y, scale]], `coin_rain` [[a, b]], `flash` [[frame, length]], `saturation`
- `logo` {text, start, play, y, cta, sub}, `fade_in`, `fade_out`, `frames`, `src_size`
Colours: YELLOW GREEN WHITE PINK CYAN ORANGE PURPLE RED GOLD.

Where to put dopamine: punch + flash on every impact and reveal; speed lines on falls, runs and chases; rays on reveals and behind the logo; coin rain on money and the ending; a hit word (THUD! RUN!! WOW! JACKPOT! STOMP!) on each big moment; money that counts up with a bump. If the user asks for "more dopamine", add more of these first; if it is "too much", lower `punch` and drop `rumble` first.

### 9. Audio
`python scripts/audio.py trailer.json <work>/trailer.wav`. Music starts its groove at `beat.start_frame` (make it the first impact), goes half-time minor over `audio.tense` (the danger part), and rings out from `audio.end_chord` (the logo). Whooshes on `audio.cuts`, pop + thump on each headline and cha-ching on each money step are automatic. Add the rest in `audio.sfx` [frame, name, gain, optional duration]: whoosh fall boom stomp thump ding roar boing tap pop chime coin coins chaching riser hatch. A riser ends on its frame, so put it on the reveal.

### 10. Encode, check, send, clean up
```bash
ffmpeg -y -framerate 30 -i <work>/comp/c%04d.png -i <work>/trailer.wav -frames:v <frames> -c:v libx264 -preset slow -b:v 14M -maxrate 15M -bufsize 30M -pix_fmt yuv420p -r 30 -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k -ar 48000 -t <seconds> -movflags +faststart <Game>_Trailer_30fps.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames -show_entries format=duration -of compact <file>
```
Expect `r_frame_rate=30/1` and `nb_frames` = frames. Roblox game-page video limits (December 2026): .mp4/.mov, at most 100 MB, at most 60 s, 640x360 to 1920x1080, 16:9, about 15 Mbps recommended, 3 uploads per month. The bitrate above keeps a 42 s trailer near 74 MB; CRF 17 gave 105 MB (too big). For phone viewers (30 MiB limit) also send a 720p copy: `-vf scale=1280:720 -crf 25`. Send with SendUserFile (display "render"). Then `_G.TR.cleanup()` and stop the playtest.

Report in Hebrew: what is in each video section by section, the files, what was not checked (usually: a full watch-through), and one next action ("צפי ותגידי איזו סצנה לשנות").

## Style B: clean gameplay showcase

Measured frame by frame from the game-page video of a top bug-cleaning simulator (30.4 s, 14 cuts). It sells the game by **showing the loop working**, not by shouting.

**Rules**
- **Camera:** first person at eye height (ground + 4.5 studs), the tool or hand in the lower right, the target filling the middle. Third-person shots only for the reward walk and reveals.
- **Cuts:** every 1.3–2.5 s, hard cuts, no transitions. Each shot shows a different room, zone or tool, so the video is also a tour of progression.
- **Captions:** 4–5 in the whole video, 2–4 words, ALL CAPS, imperative verb (CLEAN THE HOUSE, UNLOCK BIGGER TOOLS, CATCH RARE BUGS, GO FOR GOLD). Flat white, thin dark outline, rounded font (Fredoka One), top centre at 18 % of the height. A caption appears on a cut and stays across 2–3 shots of the same idea. About half the shots have no caption.
- **The game's own feedback is the excitement:** splats, particles, the vacuum stream, bugs scattering. Add nothing on top: no zoom pulse, shake, rays, hit words or vignette.
- **One reward moment:** carry the haul to the sell point, then a big "+$1,164" and coins flying into the money pill (top right). This is the only shot where a HUD shows.
- **End card:** a wide world shot, blurred and dimmed, the game name in Title Case (large, white) and "Play free on Roblox" (yellow, smaller), for the last 2–2.5 s.
- **Muted-first:** the page plays it with no sound, so every idea must read from the picture and the caption. Music is light, with no pop on captions.

**Shot plan for 30 s** (frames at 30 fps; the example config uses these):

| Frames | Shot | Caption |
|---|---|---|
| 0–69 | the problem at its worst: a room or area swarming, slow push-in | — |
| 69–153 | the core action, 2 shots in different places | CORE VERB |
| 153–264 | the first upgrade in use, 2 shots | UNLOCK … |
| 264–504 | tool montage, 4 shots, one per tool, each in a new place | — |
| 504–666 | reward: walk to the sell point, deliver, +$ and coins to the HUD | — |
| 666–717 | the rare thing | CATCH RARE … |
| 717–756 | a new area opening (door, gate, hatch) | — |
| 756–834 | the best tool or item at full power | GO FOR … |
| 834–900 | end card | game name + Play free on Roblox |

**Building it**
1. Director as in step 3. For POV shots put `T.cam` at the eye and look at the action. A hand or tool in view comes from the game's own first-person viewmodel: equip it on the real player in a POV shot instead of hiding the character. A game with no viewmodel gets close over-the-shoulder shots of the actor instead.
2. Run the game's real effects in shots through `T.EV`, for example the splat and particles at the moment of each hit.
3. Record, retime and dump labels as in steps 5–7. Style B usually needs no labels.
4. Make `trailer.json` from `assets/example_clean_trailer.json`:
   - `heads` with colour `WHITE` and no subtitles;
   - `money` for the reward HUD;
   - `endcard` {start, title, sub, fade, blur, dim};
   - `saturation` near 1.08;
   - `head_size` (104) and `head_y` (200) to move the caption.
   - comp.py picks up Fredoka One from the Roblox Studio install by itself, unless `font` is set.
5. Audio: `audio.py` skips the caption pops in this style; keep `cuts` empty and put `coins`/`chaching` on the reward.
6. Encode as in step 10.
7. Before uploading to the game page, ask the user. They upload it themselves; uploading a video may cost Robux.

**Run so far (December 2026):**
- `comp.py` and `audio.py` in this style ran on synthetic frames: the caption, the money pill, the end card with blur, and a 30.0 s mix.
- Not run yet: a whole Style B trailer recorded from a game.

## Changing a finished trailer
Most requests need only steps 8–10: "shorten the end" → move `logo.start/play`, lower `frames`, set `audio.end_chord`; "more dopamine" → see step 8; new text → `heads`/`hits`. Re-record (step 5) only for a shot that looks wrong, and only its time range.
