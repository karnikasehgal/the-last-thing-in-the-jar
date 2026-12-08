# PLAN: The Coin, a cast that looks like the costumes board

**Version:** v1
**Date:** 2026-12-07
**Status:** Approved on 2026-12-08 (Karnika: "Go, bare is fine")
**Project folder:** `~/Documents/elpis`, branch `costumes/thea`. Progress goes in `docs/STATUS.md`. House rules: `CLAUDE.md`. Art bible: `docs/references.md`. Costume and body specs: `docs/model-sheets.md`. Blender pipeline: `tools/blender/README.md` on the `cast-build` branch.

### Change notes
- v1.2 (2026-12-08): Unreal Engine (MetaHuman) added as the fallback if Blender can't get the face, hair or cloth right (Karnika: "use unreal engine if blender doesnt get it right"). A2 built, waiting for her pick.
- v1.1 (2026-12-08): Approved. A1 passed: Karnika said "Go, bare is fine".
- v1 (2026-12-07): First version. Written after Karnika called the v81 to v84 costumes "horrible" and the Thea material and shoulder fixes "still ugly", and asked for the characters to look like the board instead of box figures.

---

## 1. Goal
The people in the game should look attractive and aesthetic, dressed like the pins on Karnika's "game design costumes" board, not like box figures walking around. Today every character is a realistic body model that has modern clothes built into it. That forces every gown to cover the person from neck to wrist to floor, and the code builds each gown as rings wrapped around the body, so nothing hangs, clings or falls in folds. No amount of colour or material work fixes that; two attempts on 7 December proved it. The fix is to change what the costumes are built on: a bare body, with clothes sewn and draped in Blender the way the pins are worn. An experiment from October (branch `cast-build`) already shows Thea this way and is much closer to the board. This plan finishes that work one character at a time, starting with Thea, and with Karnika's yes at every step.

## 2. Audience and medium
- **Who it is for:** anyone who plays the game; the characters are seen up close in the Chapter I film and at the river.
- **What it is:** the existing first-person three.js game in `public/play/`.
- **Where people will see it:** laptop browser first, phone in LITE mode second. The public site coin.klickbaitbyk.com only changes when Karnika says yes.

## 3. Definition of done
For each character (the whole project is done when every character in Chapter I has passed):
1. **Side-by-side:** a screenshot of the character in the look-dev page (front, side, back, face, mid-walk, under the game's light) next to the pin it is matched to, and Karnika says "yes, that matches" for that character. Nothing moves to the next character without her yes.
2. **Not a box:** shoulders and arms show where the pin shows them; the waist is cinched where the pin cinches it; the cloth hangs in long folds below the belt. Karnika can see all three in the side-by-side.
3. **Survives the game:** in the idle, walk and seated clips, no part of the body pokes through the cloth and no cloth passes through the arms or legs (`node tools/check_clipping.mjs <id> --bare` passes), and the hem or panels visibly move when the character walks.
4. **Within budget:** body and clothes together under 35,000 triangles and under 4 MB (`docs/budgets.md`); the wedding scene's slowest frames (fps 5th percentile, `node tools/perf.mjs`, two runs) no lower than before the change.

## 4. Constraints
- **Money:** free tools only (Blender, MPFB/MakeHuman, which is CC0, and the code already in the repo).
- **Paid credits:** none. This plan uses no paid service.
- **Deadline:** none.
- **Laptop limits:** this laptop has overheated during cloth simulation before. One Blender at a time. Never Blender and the game in a browser at the same time. Every simulation starts as a quick low-quality preview; a full-quality bake only after the preview looks right, and only after warning Karnika. Close Blender, servers and browser tabs when a step ends.
- **Platforms:** Chrome on a laptop first; it must still load in the phone LITE mode.
- **Pinterest:** look at the pins in the browser as often as needed, but never download, save or screenshot them to disk (CLAUDE.md). Side-by-sides put our screenshot next to the pin's link and its look, not next to a saved copy.

## 5. Quality tier
- **Chosen tier:** Free tools.
- **Why this tier:** the free route (MakeHuman body, cloth simulated in Blender) already works in this repo, costs nothing, and its first result is far closer to the board than anything on `main`.
- **One real example of what this tier can achieve:** the October Thea on branch `cast-build` (`?bare` in the look-dev page): bare arms, a high waist with gold cross-straps, real cloth folds to the floor, a sheer veil. Comparison image: `look-test/thea-box-vs-draped.jpg` (on the laptop only; `look-test/` is not in git).
- **Fallback if Blender doesn't get it right (Karnika, 2026-12-08):** Unreal Engine's MetaHuman, still free. Unreal itself cannot be what players run (it no longer builds games for the web, and our game is a browser game), so it would only be the tool that makes the person: a MetaHuman face, body and hair, cut down to its lightest version, exported and loaded by three.js like the bodies today. Since June 2025 Epic's licence lets MetaHumans be used outside Unreal (CG Channel, 4 June 2025; check the current licence at metahuman.com/license before using one). Costs and risks: a download of tens of gigabytes (needs her yes), her own Epic Games sign-in, a heavy app on a laptop that overheats, a much heavier character to cut down to 35,000 triangles, and its hair is made for Unreal and may not survive export. Trigger: an assumption (A2 face and hair, or A3 cloth) fails twice in Blender, or Karnika says the Blender result isn't good enough. Code then writes a one-page test plan for one MetaHuman Thea and asks before downloading anything.
- **What this tier cannot achieve:** the pins are photographs and paintings. A free 3D character in a browser game will look like a good video-game character, not like a photograph: the hair will be a shell, not strands, and the cloth will be shaped in Blender ahead of time, not simulated live in the game. Long sheer panels will swing a little (a cheap effect in the game), not billow like silk in wind. If Karnika wants closer to the photographs than that, the next step up is paid character assets or a 3D artist (on the later list), not more work at this tier.

## 6. Taste extract
- **She wants:** what every pin on the board does. Bare shoulders and arms (one-shoulder gowns, open sides). Thin cloth held at one or two points, a shoulder clasp and a high gold belt or corset, then falling in long vertical folds to the floor. A cinched waist, so there is a real body shape under the cloth. Long sheer panels hanging from the shoulders and arms. Ivory and white with gold; dusty and royal blue drapes; sculpted gold armour and armbands; Medusa in deep green and gold. In the game's world: dark theatrical couture, black, blood red, ivory, silver and gold, candles and single spotlights.
- **She does not want:** box figures; gowns that cover neck to wrist to floor; stripy "corduroy" cloth; stiff shells that stand away from the body; floating jewellery; anything that looks like a costume shop or a cartoon.
- **Always avoid:** anything that looks AI-generated or generic.

## 7. References
The board: https://in.pinterest.com/karnika0801/game-design-costumes/ (16 pins, public). **Look at each pin itself in the browser before and while dressing a character.** The labels below are only there to find the right pin; they are not a substitute for looking (Karnika: "Description will not help you").

| Pin | Take this | Ignore this |
|---|---|---|
| [641481540722610931](https://in.pinterest.com/pin/641481540722610931/) woman between columns, ivory gown with dusty-blue drapes | **Thea.** One-shoulder ivory gown, broad gold belt high on the waist, dusty-blue panels falling from the shoulders and arms to the floor, bare arms | The columns and daylight |
| [641481540722610892](https://in.pinterest.com/pin/641481540722610892/) man in white with a royal-blue drape and gold | **Mikon** (recommended). White chiton, royal-blue mantle over one shoulder, gold collar, armbands and belt, bare arms | The red-carpet setting |
| [641481540722610890](https://in.pinterest.com/pin/641481540722610890/) man in white with a bow, among columns | A man's draped white chiton with a mantle; for Nikias or Hermes | The bow |
| [641481540722610901](https://in.pinterest.com/pin/641481540722610901/) woman in white and gold with a spear | Gold corset armour over an ivory gown, gold armbands, a long gold-trimmed skirt; for Persephone or a goddess | The spear and the field |
| [641481540722610885](https://in.pinterest.com/pin/641481540722610885/) runway gown in pale blue with a gold bodice | A sheer pale-blue skirt to the floor under a sculpted gold bodice; for Eurydice or the dancer | The runway |
| [641481540722610880](https://in.pinterest.com/pin/641481540722610880/) two mannequins in blue and ivory drapes | Front and back of one-shoulder drapes, gold bands at the arm and waist; a sewing guide | The mannequins |
| [641481540722610878](https://in.pinterest.com/pin/641481540722610878/) "Greek Goddess" collage | Corset bodices, sheer white skirts, gold head pieces | Modern shoes |
| [641481540722610875](https://in.pinterest.com/pin/641481540722610875/) Medusa outfit sheet in green and gold | Deep green sheer layers and gold snake jewellery; for a dark goddess or the underworld | The sketch layout |
| [641481540722610938](https://in.pinterest.com/pin/641481540722610938/) group of men in gold armour and white | Gold breastplates, short white chitons, greaves; for Theseus, Pirithous or guards | The bare legs for the main cast (Chapter I's men wear long) |
| The other seven pins (641481540722610933, 610914, 610912, 610907, 610903, 610895, 610870) | Open each one and look: gold armour with a mantle, an ivory hooded veil to the floor, a winged figure with a gold breastplate, men in ivory drapes, a four-figure concept sheet, a teal and gold layered dress | Backgrounds |

## 8. Unverified assumptions
| # | Assumption | Stage 0 test | Pass threshold |
|---|---|---|---|
| A1 | Karnika will accept bare shoulders and arms on our characters. Her notes say she said no to the "bare-body look", but every pin shows bare skin | Show her the October Thea (`look-test/thea-box-vs-draped.jpg`) next to the pin, and ask whether the no was about this experiment's face and hair or about bare skin itself | She says bare shoulders and arms are fine when the face, hair and cloth look good. If not, stop: this plan does not work, and it goes back for a new one |
| A2 | The bare Thea's face and hair can be made attractive at this tier (today her eyes look half-closed and her hair sits like a helmet) | Fix the eyelids (check the blink shape key's resting value and the eye placement in `make_body.py`) and try the hair styles MPFB already has installed; screenshot the face at the look-dev "face" view in the game light | Karnika picks a face and hair she is happy with. If MPFB's hair cannot get there without downloading new hair assets, ask her before downloading |
| A3 | The pin's cut can be sewn and simulated on Thea: one bare shoulder, a high gold belt, the blue side panels | `sew.py` with a new pattern for this pin, standing pose only, preview quality first | Side-by-side with the pin, and Karnika says the shape is right. One full-quality bake, timed; if it takes more than 15 minutes or the laptop runs hot, stop and report |
| A4 | The baked cloth survives the game's clips and can move | `check_clipping.mjs thea --bare` in idle, walk and seated; add the gentle sway from `people.js` (`sway()`, written on 7 December) to the panels and hem; record a walking clip | No poke-through in any clip; the panels visibly move when she walks |
| A5 | It stays inside the budget | `perf.mjs --only wedding,wedding-bare` two runs each; file sizes | Under 35,000 triangles and 4 MB for her; wedding fps 5th percentile no lower than with the realistic Thea |

## 9. Stages

### Stage 0: Test the assumptions (Thea only)
- **Deliverable:** a pass or fail for A1 to A5, in this order (A1 first, because if it fails nothing else matters).
- **Acceptance criteria:** each assumption is marked pass or fail with its measurement or Karnika's words.
- **Evidence Code must show:** the face side-by-side (before and after), the gown side-by-side next to the pin's link, a mid-walk screenshot, the clipping report, the perf table.
- **Gate:** Karnika reads STATUS.md and says "continue". If any assumption fails, stop and rewrite this plan with her.
- **Assets she supplies (owner, date):** none. She answers A1 (Karnika, when she reads this plan).

### Stage 1: Thea finished and in the game
- **Deliverable:** Thea in the pin's gown, with the face and hair from Stage 0, wearing it in the Chapter I film and wherever else she appears, as the default (no `?bare` needed). The older realistic Thea stays in the code behind a switch so it can come back.
- **Acceptance criteria:** the definition of done in section 3, all four points.
- **Evidence Code must show:** the five-view side-by-side next to the pin, a screenshot from the film itself, the perf table, the change in files and lines.
- **Gate:** Karnika says "yes, that matches" for Thea. Bringing the October work from `cast-build` into `costumes/thea` is a merge between branches: ask before doing it.
- **Assets she supplies (owner, date):** none.

### Stage 2: Mikon
- **Deliverable:** Mikon on his bare body (already built on `cast-build`), re-dressed to the royal-blue drape pin (or another pin she picks), with the same face, hair and cloth checks as Thea.
- **Acceptance criteria:** section 3, all four points. Mikon is the player's own body in first person, so also check his hands and arms in the first-person view and the choke scene.
- **Evidence Code must show:** the five-view side-by-side next to the pin; the choke scene and the river with Hermes, screenshotted.
- **Gate:** Karnika's yes for Mikon.
- **Assets she supplies (owner, date):** which pin, if not the recommended one (Karnika, at the start of the stage).

### Stage 3 onward: one character per stage
- **Order (by time on screen in Chapter I):** Hermes, Elpenor, Charon, Nikias, Kleio (the aunt), Demeas, Lykon, then the shades and the crowd. Chapter II's cast (Orpheus, Eurydice, Persephone, Hades) only after Chapter I's are done.
- **Each stage:** build the bare body from the model sheet with `make_body.py`; Karnika picks a pin (Code recommends one first); sew, preview, bake; the same side-by-side and checks as Thea.
- **Gate:** Karnika's yes for that character before the next one starts.
- **Assets she supplies (owner, date):** a pin for each character, at the start of its stage.

## 10. Later list (out of scope for now)
- Paid character assets or a 3D artist, if the free tier (Blender, then Unreal's MetaHuman) is not close enough after Thea and Mikon.
- Live cloth simulation in the browser (too slow for a browser game today).
- Strand hair.
- The crowd and shades in full couture (they get simpler versions of the main cast's clothes first).
- Re-recording the voices (separate plan, needs her yes on cost).
- Scrubbing old Claude credit lines from git history (needs her yes; the `cast-build` commits carry them too).

## 11. Permissions
**Code may do these without asking:**
- Read and edit files in this project folder, on the `costumes/thea` branch.
- Run the game on her laptop (a local preview).
- Make normal git commits as Karnika Sehgal, with no Claude lines.
- Look at the Pinterest board in the browser.

**Code must ask Karnika first, and wait for a clear yes for that specific item:**
- Every full-quality cloth bake or long Blender job (warn about heat and time).
- Downloading or installing anything (hair packs, textures, add-ons, models).
- Merging any branch (including `cast-build` into `costumes/thea`), merging into `main`, deleting a branch, force-pushing or rewriting history.
- Updating the public site.
- Replacing a character she already approved. Show a side-by-side first.

## 12. Stop conditions
Code stops, writes STATUS.md, and asks Karnika when:
- an assumption in section 8 fails its test;
- a step breaks a constraint in section 4 (heat, budget, a download);
- Karnika asks for something that is not in this plan (that is a change to the plan, not a defect);
- a step needs a permission she has not given.

## 13. Decision log
| Date | Decision | Why | Options we did not choose |
|---|---|---|---|
| 2026-12-07 | Revert `people.js` to the live v80 version and redo the cast one character at a time | Karnika rejected the v81 to v84 costumes as "horrible" | Keep building on v84 |
| 2026-12-07 | Stop polishing the realistic (Rocketbox) bodies | Their modern clothes are built into the model, so every gown must cover neck to wrist to floor; two passes of materials and shoulders were still "ugly" | More material and shape tweaks |
| 2026-12-07 | Build on the October bare-body and Blender-cloth experiment (`cast-build`) | It already has bare arms, a high waist and real folds, the closest thing to the board we have, at no cost | Paid character assets; a 3D artist (later list) |
| 2026-12-07 | Thea first, matched to the woman between the columns (pin 641481540722610931), colours and all | It is one-shoulder with a gold belt and long panels, the clearest "not a box" pin; matching it exactly makes the side-by-side easy to judge. Her story colours (saffron veil) can come back after the cut is right | Keep her model-sheet ivory and saffron from the start |
| 2026-12-08 | Plan approved; bare shoulders and arms are fine (A1 passed) | Karnika: "Go, bare is fine" | No bare skin (would have stopped this plan) |
| 2026-12-08 | Unreal Engine (MetaHuman) is the fallback if Blender can't get it right; it makes the character, the game stays three.js | Karnika asked for it; Unreal can't build for the web, so it can only be the character tool | Rebuilding the game in Unreal (it would no longer run in a browser or on the public site) |
| 2026-12-07 | Ideas taken from GTA 6 (Karnika said yes to all four): materials that answer light differently, clothes that say who the person is, folds made in Blender, a gentle sway | Rockstar's characters read as real because of these, and all four fit a browser game | Strand hair and live cloth (too slow) |

## 14. Learning notes
- **She already uses these correctly (do not explain them again):** cache version bumps, side-by-side screenshots, the public site versus the laptop.
- **Explained before, but she has not used them yet (a one-line reminder is enough):** branches (a separate copy of the work that doesn't touch `main` until merged); the Rocketbox bodies (realistic models with modern clothes built in).
- **New ideas that will probably come up in this project (explain them when they appear):** cloth simulation and baking (Blender works out how the cloth falls once, ahead of time, and the game plays back that shape); shape keys (stored versions of a face, like eyes closed, that the game blends between); skin weights (how strongly each bone pulls each bit of cloth, which decides whether the cloth follows the legs or hangs free).
