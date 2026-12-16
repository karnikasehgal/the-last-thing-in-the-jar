# Status, 17 November 2026

## Where things stand
- **Plan order (CLAUDE.md):** `docs/PLAN-fixes.md` first (the wedding), then the rest of `docs/PLAN-level1.md` Stage 0, then level 1 Stage 1 onward, then `docs/PLAN-hell.md`.
- **Now:** `docs/PLAN-fixes.md` is now v2.2: the wedding and the choke become a film of Karnika's still images, the game opens on the choke, and work on the 3D wedding stopped. Next step: Stage 0, the full playthrough recorded with sound, listing every sound gap or clipped line. **Mistake on 13 Nov:** after v2.1 said to leave `fixwedding.js` untouched, Code added the black water channels to it (commit 581a525, behind `?fix` only; the normal game is unchanged). That commit also carried the new plan file under a wrong message ("first box done"). Waiting for Karnika: keep the water or take it out.
- **Speed (laptop, two runs, 12 Nov):** river bank 54 to 55 fps, wedding 53 to 60 fps. Phone (emulated): river bank 46 fps, wedding 31 to 41 fps with slow moments at 20. First load 73.2 MB (budget 60). Details in `docs/budgets.md`.
- **Cache version:** `coin-v69` on the laptop (Chapter II fixes, 17 Nov); the public site is `coin-v78` (deployed 18 November 2026 with Karnika's yes: both chapters' fixes). **Public site:** coin.klickbaitbyk.com updated to this version on 13 November 2026 with Karnika's yes (it was on `coin-v13`). Normal game: https://coin.klickbaitbyk.com/play/ · new wedding: https://coin.klickbaitbyk.com/play/?fix
- **Branches not merged:** `cast-build` (bare 3D Thea and Mikon) and `clothes-agent` (cloth experiments); both wait for the character overhaul in the later lists.
- **Waiting for your yes:** fixing the small doc errors reported in chat; approving the light rocks (`look-test/Rocks before vs after.jpg`); scrubbing old Claude credit lines from git history.

## Thea's costume, one character at a time (7 December 2026, branch `costumes/thea`, not merged, not on the public site)
Karnika rejected the v81 to v84 costume work, so on this branch `people.js` is back to the live v80 version and the cast is being redone one character at a time, each matched to a pin from her "game design costumes" board with a side-by-side before moving on. Ideas taken from how GTA 6's characters look (Karnika said yes to all four): (1) each material answers light its own way; (2) clothes tell who the person is; (3) folds that drape (Blender cloth, later, needs a plan); (4) a gentle sway.
**Thea, step 1 (done, waiting for Karnika's view):** ivory silk (#E9DFC8) with no pleat stripes, its highlight running long down each fold; a sheer saffron-gold veil behind (#D49A3A, the model sheet's "ivory silk under a saffron-gold veil"); gold that reads gold in the dark hall (deeper colour, brighter reflections; the belt half-metal); the belt moved out where it shows (it sat hidden inside the gown, also in v80); the veil and hem sway slowly. Only Thea changed: Persephone uses the same gown code and is untouched. Side-by-side: `look-test/thea-before-after.jpg`. Look-dev: same 30,460 triangles and 226 draw calls before and after. Game (wedding, headless, two runs each): fps 5th percentile 30 / 29.9 before, 29.9 / 29.9 after. Cache `coin-v85`.
**Thea, step 2, shoulders (done, waiting for Karnika's view):** the gown's top was a flat shelf at one height with square corners over the arms (the jacket inside the body). New `roundShoulders()` pulls the bodice, sleeves and veil down onto a rounded shoulder line: level at the neck, curving over the shoulder, then falling with the arm. The veil is a little narrower so it falls behind the arms. Checked standing (front, side, back) and walking: no jacket showing through. Side-by-side: `look-test/thea-shoulders-before-after.jpg`. Look-dev: 30,164 triangles (was 30,460), 226 draw calls. Wedding fps 5th percentile 29.9 / 29.9 (unchanged). Cache `coin-v86`.
**Then (same day):** Karnika: still ugly, look at the actual pins. All 16 pins viewed in the browser (nothing saved): every one shows bare shoulders and arms, thin cloth pinned at the shoulder and a high gold belt, long folds and sheer panels. The realistic bodies can't do that (their modern clothes are built in). The October bare-body Thea on `cast-build` is much closer (`look-test/thea-box-vs-draped.jpg`). **New plan: `docs/PLAN-costumes.md` (v1, draft), waiting for Karnika's "go".** Its first test (A1) is whether she accepts bare shoulders and arms.
**Still wrong:** from the front the gown is still wide through the upper arms (the bodice is one wide tube over arms and body), the boat neck is a straight line, and there's a dark shadow under her left eye. **Waiting for:** which pin Thea should match.

## Every character up close (19 November 2026, Karnika's request: get it show-ready)
All 18 cast photographed on the look-dev page (front, back, face, seated, walking). Fixed: long skirts and robes followed every pocket of the trousers underneath (stepped, lumpy hems on Mikon, Orpheus, Elpenor, Theseus, Charon, Hades): long pieces are now smoothed by default; back cloaks stopped at the waist and hung like boards (Hermes, Orpheus, Theseus, Pirithous, Demeas, Lykon, the crowd): now to the calves, moving with chest and hips; women's gowns (Kleio, the dancer, the crowd) stopped at the knee in a stiff bell with trousers below: now to the floor; Charon's hood was in shards that threw dark blotches on his face: smoothed and casts no shadow; Pirithous's circlet sat crooked (removed). The party flashback now starts the moment you take the cake (after a delay you could walk off as it cut in). Both chapters played through, no errors. Cache `coin-v79`, not yet on the public site.

## Cold open (PLAN-fixes F1, in 3D until the stills arrive) and two looks (19 November 2026, Karnika's request)
Chapter I now opens on the goat joke and the choke (choke about 25 s after Begin, most of it the build behind the title card), then he wakes by the river; moving freely after 168 s (was 236 s; the plan's 60 s needs the Hermes wake talk shortened too). The rest of the wedding comes back as flashbacks: the funeral (nobody put the coin in) when he tells Elpenor "They forgot", and the party (arriving with the fish, the toast) when he picks up the honey cake. Each plays once, and not with `?nointro`. Played through to "You crossed", no errors.
Thea glowed white: the brides' "liquid silk" had a full white sheen, gloss and a little metal; now a soft sheen in the gown's own colour (Thea, Eurydice, Persephone). Hermes's hat wings stood up at 1.5x like two ears; now smaller and swept back along the crown.
**Then fitted (same day):** the realistic heads are now measured (head and hair, and the head alone), so flower crowns sit on the hair, crowns on the skull at the hairline (sized to the skull, not the buns), and earrings hang from each person's ear lobes; they were all placed at one height for everyone. Checked on the look-dev page: Thea, Eurydice, Persephone, Hades; Chapter II loads with no errors.
**Clothes recut (same day):** Hermes's long skirt and Hades's robe now use the smooth cut of Thea's column (no stepped hem, no legs through it, checked mid-walk); Persephone wears the column gown in pomegranate red with a dark sheer layer behind (the flared gown stood out like a box and showed the jacket collar). Both chapters load with no errors. Public site `coin-v78`, deployed 19 Nov with Karnika's yes.

## Script trimmed (18 November 2026, Karnika's confirmed list)
Cut, no re-recording: Mikon's narration "One moment I was laughing" and "Nobody put a coin under my tongue" in Chapter I's film (the scenes already show both; pauses keep the timing); Elpenor's story about Hermes's cattle and the "how long have you been waiting / nets" exchange. Shortened by playing only part of the recording (`TRIM` in game.js): Orpheus to Hermes now just "My name is Orpheus. My wife is Eurydice."; Mikon in Chapter II ends at "Good luck with Charon." (no ninety-nine years); his walk-out line starts at "Don't turn around" (no "Mate. Mate."). The servers don't answer range requests, so the late-starting clip is played from memory. The stills film (`?stills`) keeps its narration line. Cache `coin-v74`. Then the dog sleeps 35 s after the honey cake, not 25 (two runs reached Charon; cache `coin-v75`, on the public site 19 Nov).

## Both chapters played through again and fixed (18 November 2026, Karnika's request)
Chapter I played from Begin (film 269 s) to "You crossed", and again without the film; Chapter II's walk out played following the goal arrow to "You didn't look back". No page errors. Cache `coin-v72`.
1. **The game always opened on Chapter II** once Chapter I was finished (why Karnika couldn't play the first level). It now opens on Chapter I; Chapter II is picked in the palace. Checked with a save that has Chapter I done.
2. **Red screen on taking the coin:** cave rocks on the way to the coin had no collision, so you walked into them and the camera went inside the rock. Those rocks are left out now; the dog is in view as you take the coin.
3. **Charon's face burned orange and his eyes white:** the little light in his ember eyes sat a hand's width from his face. Turned down to a faint glow; the dock lantern also halved.
4. **Chapter I's how-to map** recoloured to match Chapter II (ivory and red on black).
5. **After Chapter I's film** you stood a step from a shade; you now start clear of it.
6. **Chapter II walk out:** the arrow pointed straight through the old sailor's camp; steering round it turned you to face Eurydice. It now leads up the clear walk to the arcade, then west.
**Seen, not changed:** Chapter I's film is 4 min 29 s before you can move (the plan turns it into a stills film); a ghost-like second of black after the title cards.

## Chapter II, The Lyre: played through and fixed (17 November 2026, Karnika's request, outside the plan order)
Played start to finish in a headless browser, walking, holding F, tapping the songs and pressing E like a player (`/play/?chapter=2`). The opening film runs 141 s before you can move; all 96 Chapter II voice lines have their audio; no page errors.
**Fixed** (about 13 lines changed in `orpheus.js`, `game.js`, `farbank.js`; cache `coin-v69`):
1. Cerberus never fell asleep: he slept only if his calm was full at the very moment you stepped through the gate, by which time your fingers had usually tired. The goal stayed "Get past Cerberus" all the way to Hades. Now he sleeps once calm (or once you're through the gate while he's nearly calm).
2. Because of that, he attacked during the walk out with Eurydice, when the lyre is put away; being caught turns you round to face her, so you lost through no fault of your own. He is now asleep for the whole walk out.
3. Backing up a step during the walk out (as anyone does after bumping into something) folded her trail back and brought her round in front of you: instant loss. Stepping back now rubs your steps off the trail; tested backing up 0.6 s and 1.5 s.
4. Big black boulders behind the House of Hades came through its back wall and hung over the thrones. Moved back and stood upright.
5. "Too deep. You can't swim" popped up when you bumped any wall or the hill on the far bank. Now only at the river.
6. The film's dying close-up of Eurydice: Orpheus kneels in front of her, his head crossed the lens and was cut open, so her face looked like a hole. The shot is now from beside her, with both faces in view.
7. Eurydice's "Are you still there?" played after "Goodbye, my love"; and a comment had hidden the line that shows Hymen's torch (it only mattered on a replay).
**Proof:** both endings reached ("You didn't look back" and "You looked back"); `look-test/Chapter II before vs after (17 Nov fixes).jpg`.
**Then fixed, at Karnika's word "fix everything" (17 November 2026):** the opening wedding is at night by candlelight (it was sunny noon) and the stream after it at night; the how-to map is ivory and red ink on black, re-centred so "the way up" shows, labels moved off the drawings; Sisyphus's hill moved behind his rock (it swallowed both to the waist) and a cold shaft of light put on him; the dock lantern moved to the last post, out of Charon's close-ups; soul lights capped in size so none swells into a glowing ball in front of the camera; Hades's hall has crimson drapes beside the columns and clusters of white candles on the dais; broken marble columns in the meadow; Hermes waits on the open beach in front of you; the dialogue options are bigger (up to 28 px) and brighter. Cache coin-v70. Headless playthrough of these running when pushed.

**Seen, not changed (for Karnika to decide):** the how-to map is pale cream and blue, labels sit on the drawings and "the way up" is cut off; the opening is a bright sunny wedding, far from the board; Sisyphus is half sunk into a black hill in near darkness; Charon's dock lantern sits in front of his face in his close-ups; a big glowing orb blooms in front of the camera on the dock; the House of Hades is a plain box and the meadow is bare; the dialogue choices are faint.

## PLAN-fixes Stage 1, first box: the wedding at night in the quarry (13 November 2026, in progress)
Behind `/play/?fix` only; the normal wedding is unchanged. New file `public/play/fixwedding.js` (about 80 lines) plus small hooks in `game.js`.
- **Done:** night (the sky's light all but gone, a dark warm haze, a black sky); quarry walls rising 18 m round the courtyard, lined with rows of candles, with ten warm lights so the rock reads as stone (none on phones); ivory sheers swagged high overhead; one burgundy drape falling from the north face; a dark floor; the green garlands and painted band hidden; the broad torch light turned down so the candles make the pools of light.
- **Not done yet:** the long channel of black water down the middle, the style frame's strongest feature. Today there are only the two short pools beside the high table.
- **Darkness (share of the frame at or below 10% brightness), same six moments as Stage 0:** wide shot 64.6% (was 40.9%), Lykon 39.7% (15.3%), Demeas's toast 51.2% (13.2%), goat joke 45.6% (20.2%), choking 36.1% (15.2%), funeral 60.0% (23.4%). Style frame: 39.5%. The rule in `docs/references.md` now matches the style frame (about 40%, 35 to 50 fine), as Karnika chose.
- **Speed, measured back to back:** laptop wedding 48 to 49 fps with `?fix`, 52 to 53 without (the game also softens the picture a little more with it). Emulated phone 24 to 25 fps with or without `?fix` at the same moment: the phone wedding was already under 30 there, so that is a problem of its own, not of this change. (12 November's 31 to 41 caught a different moment of the film.) First load unchanged, 73.2 MB.
- **Side by side:** `docs/fixes/wedding-stage1-progress.jpg` (before, after, style frame at six moments; full size in `look-test/`).
- **Still looks off:** the stone reads warm and blocky rather than rough grey rock; the guests' bright red and orange clothes (Stage 2).

## PLAN-fixes Stage 0: the wedding as it is (13 November 2026)
Measured only; nothing changed. Film recorded from Begin with the random scenery seeded, a screenshot every 5 seconds (`look-test/`, laptop only).

**Six moments next to the style frame:** `docs/fixes/wedding-stage0.jpg` (full size: `look-test/Wedding today vs style frame, six moments.jpg`). Value split measured on each frame without the black film bars: "dark" is at or below 10% brightness, "bright" at or above 80%.

| Moment | Dark | Mid | Bright |
|---|---|---|---|
| 15 s, opening wide shot | 40.9% | 58.8% | 0.3% |
| 30 s, Lykon saves a seat | 15.3% | 84.3% | 0.4% |
| 50 s, Demeas's toast | 13.2% | 86.7% | 0.0% |
| 80 s, the goat joke | 20.2% | 79.6% | 0.2% |
| 110 s, the choking | 15.2% | 84.3% | 0.5% |
| 140 s, the funeral | 23.4% | 76.3% | 0.4% |
| **Target: style frame 1** | 39.5% | 60.5% | 0.0% |
| Rule in `docs/references.md` | 45 to 55% | about 35% | about 10% |

What it shows: five of the six moments are about a third as dark as the style frame; only the high wide shot comes close. The scene is a sunset courtyard of brick, sky and warm floor, not the candlelit quarry. **Note:** the approved style frame itself measures 39.5% dark and almost no bright pixels (0.6% even at a looser 60% line), so it doesn't meet the rule's numbers either. Before Stage 1, decide which one is the target: the picture you approved or the numbers. Recommended: the picture, with the rule changed to match it.

**How long until the player can move:** the page is ready to press Enter about 9.5 s after opening; Enter to the chapter card's Begin is up to you (2 s in the test). From Begin, the player can first move after **250 seconds (4 minutes 10 seconds)**: the wedding film runs about 160 s (titles 0 to 15 s, the wedding 15 to 95 s, the choking 95 to 130 s, the funeral 130 to 160 s), then about 90 s of waking up with Hermes before control is handed over. Stage 3's limit is 90 seconds.

**Clipping (cloth inside the body), the eight named wedding characters, worst first** (`tools/check_clipping.mjs`, 12 frames per animation; a clip fails when more than 0.5% of the visible cloth is over 5 mm inside the body at any frame):

| Character | Clips failing | Worst clip (share over 5 mm) | At the table (the film's main pose) |
|---|---|---|---|
| Kleio | 20 of 20 | sitting and talking, 3.6% | fails |
| Thea (bride) | 5 of 20 | at the table talking, 2.6% | fails (all 5 failures are seated) |
| Nikias (groom) | 6 of 21 | coughing, 1.7% | fails when talking |
| Dancing guest | 16 of 20 | sitting, 1.5% | fails |
| Mikon | 15 of 21 | coughing, 1.0% | passes |
| Lykon | 4 of 21 | coughing, 1.0% | fails when talking |
| The piper | 1 of 21 | running, 0.5% | passes |
| Demeas | 0 of 21 | (passes everything) | passes |

Not checked: the 19 crowd extras (the tool takes one named character at a time). Reports are on the laptop only.

---

## Earlier: PLAN-level1 step A4, the current game, area by area (12 November 2026)
Taken today at fixed camera spots with the random scenery seeded, so the same shots can be retaken after any change. Full-size originals are on the laptop only; the copies here are small.

| # | Area | What happens there | Picture |
|---|---|---|---|
| 1 | Start screen | An inked palace map of the underworld; each chapter is a room. Chapter I, The Coin, is lit; II, The Lyre, is playable; III to VIII say "soon". | ![](walkthrough/01-start-screen.jpg) |
| 2 | Chapter card | "How to play": talk to people, find the coin in the dog's cave, put the dog to sleep with the honey cake from the temple altar, run the coin to Charon at the end of the dock. | ![](walkthrough/02-chapter-card.jpg) |
| 3 | Wedding film | The opening film: Thea's wedding in a courtyard at dusk, Lykon saving Mikon a seat, the olive. Played as a film, not playable. | ![](walkthrough/03-wedding-film.jpg) |
| 4 | Arcade (start) | Mikon wakes in a sandstone arcade with paintings on the wall; Hermes is waiting a few steps ahead and explains he's dead. | ![](walkthrough/04-arcade-hermes.jpg) |
| 5 | Elpenor's camp | On the beach below the arcade: Elpenor (the sailor) and the waiting dead, jars, baskets, a lantern on his bench. He tells you how to get the coin. | ![](walkthrough/05-elpenor-camp.jpg) |
| 6 | Sunrise cave | The sea cave at the west end of the bank, opening on a painted sunrise. | ![](walkthrough/06-sunrise-cave.jpg) |
| 7 | Temple | Domed temple with stained glass and the falling Icarus; the altar with the honey cake; Theseus and Pirithous stuck to their stone chairs. | ![](walkthrough/07-temple.jpg) |
| 8 | Dog's cave | Heaped boulders at the east end of the bank; the dog guards the only coin. | ![](walkthrough/08-dogs-cave.jpg) |
| 9 | Dock and boat | The wooden dock into the glowing river; Charon's ferry at the end. Paying him ends Chapter I. | ![](walkthrough/09-dock-and-boat.jpg) |
| 10 | The river | Looking from the dock across the Styx to the far bank; Charon on his boat. | ![](walkthrough/10-river-to-far-bank.jpg) |
| 11 | Far bank, the gate | Landing, torches, and the gate where the dog waits (used in Chapter II). | ![](walkthrough/11-far-bank-gate.jpg) |
| 12 | Sisyphus | The field with Sisyphus and his boulder (Chapter II). | ![](walkthrough/12-sisyphus.jpg) |
| 13 | Hades' hall | The thrones of Hades and Persephone (Chapter II). | ![](walkthrough/13-hades-hall.jpg) |

**The `?l1` switch:** added to `public/play/game.js` (5 lines). It marks the page and does nothing else yet. All 13 shots were retaken after the change, both normally and with `?l1`, and compared pixel by pixel: 10 of 13 differ by less than 1 percent (water, flames and film grain move between shots). The other three were checked by eye: the wedding film is a moving film caught at slightly different moments, and the dock and river showed rainbow smears on the water in some shots, with and without `?l1`.

**A bug found along the way and fixed:** the rainbow water came from the speed change of this morning (1bbfc7a). The river's mirror was refreshed every other frame, and sometimes it was refreshed during the soft-shadow pass, which paints every surface in diagnostic colours. The mirror now skips that pass. Twelve frames of the dock in a row: 4 of 12 had rainbow water before the fix, 0 of 12 after (`look-test/Water before fix (4 of 12 rainbow).jpg` and `Water after fix (0 of 12).jpg`).

**Unexplained:** one of five wedding test loads earlier today timed out while starting up, with no error message. The retry worked.

**Result for A4:** pass. The normal game and the opening film play as before, with no page errors in any run; speed is the same within run-to-run noise (river bank 52 to 53 fps before, 54 to 55 after; wedding 53 to 60 before, 53 to 60 after).

## 20 Nov: Chapter I show-ready pass (coin-v80)
- River wake: Mikon's head was left hidden after the dying POV shot; restored. He and Hermes now turn to face each other after "Is that a river?".
- Olive: close side shot from his right; the hand stops at his lips, bigger olive, jaw opens, shot holds until the hand is down.
- Party music: the sawtooth piper ("ta ta ta") replaced with a slow, soft lyre.
- 14 rewritten lines (v5_*) were never recorded and played as silent subtitles. Back to the recorded takes: Hermes v4_h4, v4_m7, v4_h8; Elpenor v2_e1, then Mikon v2_i3 and v4_i4 around the funeral flashback. Every line in both chapters now has a recording.
- Later (Karnika: "later"): re-record Chapter I with ElevenLabs, about 7,900 characters on the free plan. Will also fix the garbled w_m3.
- Tested: Chapter I plays to "You crossed", control at 144 s (was 160), 0 errors.

**8 December: the costumes plan approved, Stage 0 started.** Karnika: "Go, bare is fine" for `docs/PLAN-costumes.md`, so **A1 passed** (bare shoulders and arms are fine).
**A2, Thea's face and hair (done on branch `cast-build`, commit a72705e, waiting for Karnika to pick):** matched to the pin of the woman between the columns. Her eyes no longer look half shut (the game rested the bare faces' lids a fifth closed, on top of lowered lids built into the model; both undone, lids a touch more open). Hair: MPFB's braid, near-black brown, the braid coiled into a knot at the back of the head and the fringe drawn back to a lower hairline (no download needed; the auburn bob that sat like a helmet is gone). Clear "natural makeup" skin instead of the freckled one (freckles read as dark spots in the game light); dark arched brows. Body 21,417 triangles (was 20,395), file 1.34 MB (was 1.46 MB); with clothes 31,730, inside the 35k budget. Side-by-side: `look-test/thea-face-before-after.jpg` (laptop only). See it: run the `cast-build` worktree (`wrangler dev --port 8791` there), then http://localhost:8791/play/lookdev.html?id=thea&bare=1&view=face&light=game (laptop only). Still rough: a hard edge where the hair meets the forehead on one side; the hair at the sides is short; the gold wreath floats (it belongs to the clothes, redone in A3 as the pin's gold band).
**A2 passed (9 December):** Karnika: "Yes, sew the gown".
**A3, the pin's cut (quick preview done on `cast-build`, commit 3d8e8ca, waiting for Karnika):** `sew.py --pin` sews the pin's pieces on her: a sleeveless ivory gown with a V neck and armholes cut out (bare arms), a gold belt at the high waist, a dusty-blue drape from her left shoulder across the bust to the right hip and down to the floor, and a dusty-blue panel hanging from each forearm. Quick preview only (4 cm cloth squares, standing): all four pieces settled in 8 seconds, so the laptop stayed cool. Picture: `look-test/thea-gown-preview.jpg` (laptop only). The game's poses are now captured by `tools/capture_poses.mjs` (October's were never saved). Not yet: full-quality bake (2.5 cm squares, sitting down too), the real gold belt and finishing (`finish_cloth.py` still expects the old veil and straps), loading it in the game, the clipping check.
**A3 in the game (9 December, later; `cast-build` commit df1dafe, coin-v62, not merged, waiting for Karnika):** Karnika: "Yes, run the full bake". The full bake ran (standing and seated), `finish_cloth.py` now finishes the pin's pieces (gown, drape, both forearm panels, a 7 cm gold belt), and Thea wears them in the game. Picture, six views in the game's light: `look-test/thea-pin-gown-in-game.jpg` (laptop only). Fixed on the way: her skin no longer shows through the bodice; the cloth is kept out of her arms in every animation (all clips are captured now, eight frames each); the gold band sits in her hair (it stood out like a halo).
- Clipping check: 9 of 20 clips fail (October's gown: 15 of 20). Still failing: walk, dance, wave, the two crouches and the four seated talk/table clips. Seated, the panels pile up on the bench and the drape bunches on the lap.
- Up close, a few white flecks of gown show through the blue drape at the side of her left breast, and the gown's shoulder strap edge is crumpled. Three fixes were tried; they cleaned the close-up but made the bodice blotchy from the game's distance, so they are kept off (`TUCK=1`, `SHARE=1` turn them on).
- Frame rate unchanged (wedding-bare 19 to 29 fps, river bank 15). Thea is 35,796 triangles, 2% over her 35,000 budget (A5).
**A3 passed (9 December):** Karnika: "Yes, that matches".
**A4, part one (9 December, `cast-build` commit 1c07c5f, coin-v63, not merged):** the seated cloth had been simulated with her hands at her sides, but the wedding seats her with her hands in her lap (the table clip): it dug into her thighs and the forearm panels piled on the bench. Re-simulated in the table pose (80 seconds, laptop cool); the standing gown is byte-for-byte the approved one. The forearm panels, drape and hem now sway gently when she stands. Clipping, share of cloth more than 5 mm inside her (limit 0.5%): at the table 1.68% to 0.10% (passes now); talking at the table 2.33% to 1.05%; standing unchanged; 9 of 20 clips fail before and after (the "sit" clip, which Thea never plays, got worse as the table one got better). Skin showing out through cloth: none in any clip Thea plays at the wedding. What still fails is mostly her arm pressing into the cloth at her side or in her lap (the cloth disappears inside the arm), plus clips she never plays (crouch, dance, wave). Speed unchanged within noise; triangles 35,796; file 979 KB. Picture: `look-test/thea-a4-seated-and-walking.jpg` (laptop only). Still visible: a few dark-blue patches at the seated hem (the cloth's back face), blue flecks through the bodice's side when she walks.
**A4 passed (16 December):** Karnika: "Yes, move to A5" (judged on the clips Thea plays at the wedding: no skin through cloth in any of them).
**A5, the budget (16 December, `cast-build` commit 9597029, coin-v64, not merged):** Thea is 34,854 triangles (was 35,796; budget 35,000) and 2.30 MB (budget 4 MB). Skin that the clothes hide both standing and seated was never drawn but still sent to the graphics card; those 746 triangles are now left out (seated views pixel-identical with and without). The ivory gown is a little lighter (6,500 to 6,304 triangles); drape and panels unchanged. The clipping tool now measures against the whole skin. Clipping: 8 of 20 clips fail (was 9); at the table 0.11%. Picture: `look-test/thea-a5-budget.jpg` (laptop only). **Not yet measured: speed.** The laptop was on battery in low-power mode, so every run (realistic and bare alike) crawled at 9 to 10 fps and some timed out.
**A5 passed (16 December):** speed measured on battery with low-power mode off (both versions under the same conditions), `perf.mjs --only wedding,wedding-bare`, two runs. Wedding with the realistic Thea: mean 31.8 / 30.3 fps, 5th percentile 29.9 / 29.9. With the bare Thea in the pin's gown: mean 29.8 / 30.2, 5th percentile 29.9 / 29.9. No lower, so A5 passes (both sit at the 30 fps the headless test tops out at).
**Stage 0 done: A1 to A5 all passed.** Next is the Stage 0 gate: Karnika says "continue", then Stage 1 (Thea in the pin's gown as the default everywhere she appears, the realistic Thea kept behind a switch). Stage 1 starts by bringing the `cast-build` work into `costumes/thea`, a merge between branches that needs her yes.
**Earlier next step (done):** if Karnika picks this face and hair, A3: sew the pin's cut (one bare shoulder, broad gold belt, dusty-blue panels from the arms) with `sew.py`, preview quality first; warn her before the full bake (heat).
**Fallback (Karnika, 8 December: "use unreal engine if blender doesnt get it right"):** written into the plan. Unreal can't run our browser game itself, but a MetaHuman made in it could replace the MakeHuman body if Blender can't get the face, hair or cloth there. Needs her yes for the large download and her own Epic sign-in.

## 30 Nov: clothes and accessories pass (coin-v81)
- Stripes ("corduroy") on gowns and robes: the fold texture rippled about 40 times round a skirt. Now two broad folds a tile, broad geometric folds, smoothed skirt rings, smooth bodices on the column gowns.
- Board palette: Mikon, Demeas, Theseus ivory; Lykon charcoal with a red cloak; Kleio black silk with a silver cape; dancer deep red; Thea ivory with a red veil (saffron read as bare skin); Pirithous black with a silver cloak; Orpheus midnight cloak; Elpenor slate; piper red and black.
- Cloaks wrap round the sides, deeper folds, uneven hem. Hermes's hat wings have broader feathers.
- Crowns fitted to the skull and set on the hair (Persephone's floated like a tin can); bead collars close round the throat; veils smoothed.
- Not yet: Persephone's bodice is boxy with a notch at the chest; Hades's modern shirt collar shows at the neck; Thea's neckline edge is jagged.

## 30 Nov (later): dressed to the model sheets (coin-v82)
- Karnika: "still off, refer to the board". Each character redressed to docs/model-sheets.md and references.md (both written from the board).
- New: himation() (a mantle wrapped over the left shoulder and across to the right hip), hoodOn() (with an optional lining), veilOn().
- Mikon oatmeal with a charcoal himation; Kleio navy with a navy-black himation drawn up as a hood; Demeas cream with a deep plum himation; Nikias ivory with a black himation; Lykon faded sage with a smoke-grey chlamys pinned at the right shoulder; Thea ivory with a saffron-gold veil; piper and dancer in black (red held back at the wedding).
- Hermes: black hat, near-black red cloak. Hades: deep hood lined in red. Persephone: ivory silk under black organza, silver crown. Elpenor: charcoal with a faded red sail over one shoulder. Charon: faded blood red.
- Still to do: mantle tops are square at the shoulder; Persephone's bodice is boxy; Hades's shirt collar shows; Mikon's shins show trousers when seated.
- Floating accessories (coin-v83): earrings held to the ear (the head mesh carries some hair, so its widest point was a fringe); wreaths lower and closer (a halo over wavy hair); the gown's bead collar is now a ring round the throat set from the neck bones (it stood out in front of the chin); Hermes's staff rests against his cloak.

## 30 Nov (later still): the costumes board (coin-v84)
- Karnika made a new board, game-design-costumes (16 pins): ivory and gold Greek drapery, men in ivory chitons with royal or deep blue himations, gold belts, armbands and armour; women in ivory or dusty-blue gowns, one-shouldered, with gold at the waist, wrists and throat; sheer drapes; Medusa in deep green and gold.
- Cast recoloured to it: ivory chitons; Nikias royal blue and gold, Demeas deep green and gold, Mikon faded blue, Lykon slate-blue cloak, Kleio dusty blue with a deep blue hood and cape, the dancer pale blue, Thea and Persephone ivory and gold, Hermes and Theseus blue cloaks, Pirithous green. Gold belts and armbands (greek(..., {gilt})).
- Also: hems to the floor; hoods flow into capes (hoodCape) for Kleio and Hades; a rounded cap over the shoulder on the himation; Hades's collar covered; Mikon's seated robe covers his shins.
- The real limit: the Rocketbox people wear modern clothes baked into their bodies, so every costume must cover them, neck to wrist to floor. That is why they read as boxy. The bare-body Thea (/play/?bare, MakeHuman CC0) wears a one-shoulder gown with bare arms and a cinched gold belt and looks far better. Doing that for the whole cast is the next decision (Karnika to choose).
