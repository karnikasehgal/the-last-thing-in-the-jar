# PLAN: Every version of the myth (the threads the Fates didn't pick)

**Version:** v1
**Date:** 2026-12-18
**Status:** Draft, waiting for Karnika's "go". Nothing is built.
**Project folder:** `~/Documents/elpis`. Progress goes in `docs/STATUS.md`. House rules: `CLAUDE.md`. Art bible: `docs/references.md` (read "Board update, 12 November 2026"). What we invent: `docs/accuracy.md`.

### Change notes
- v1 (2026-12-18): First version. Written after Karnika loved the idea "every version of every Greek myth, as a game" in a brainstorming chat and asked to add it to this project.

---

## 1. Goal
Greek myths don't agree with each other. Theseus is rescued by Heracles in one book and sits in Hades forever in another; Orpheus looks back in Virgil, is fobbed off with a ghost in Plato, and simply brings his wife home in a few older writers. Today the game picks one version and sometimes calls the others "invented". The idea: **every version is a thread**, and the player can find the threads the story didn't take, or live one of them, with the ancient writer who told it named on screen. The game already says "everything follows the ancient sources"; this makes the disagreements between those sources part of the fun instead of a footnote.

The impossible part, said honestly: many versions survive only as one sentence in a later writer, or as a summary of a lost epic. Those threads can only be guessed. The game will always show which threads are ancient and which are our guesses.

## 2. Audience and medium
- **Who it is for:** players of the game who like the Codex and the lore; also anyone who has only ever heard one version of a myth.
- **What it is:** a layer on the existing three.js game in `public/play/`, mostly words and the red thread that `docs/PLAN-level1.md` already plans. No new chapters.
- **Where people will see it:** the laptop first (`localhost`, behind a URL switch), the public site coin.klickbaitbyk.com only when Karnika says yes.

## 3. What already exists (start here, don't rebuild it)
- **The Codex** (`public/play/lore.js`, opened with C or the book button): "Things you found" (12 trinkets, each with a source line) and "People you met" (11 people, each with one description and one source). One save per browser shared by every chapter (`jar-save-1`: found, met, done). `docs/game-design.md` sections "Trinkets, clues and backstory" and "The Codex and progress" say every entry has its source text.
- **The film's five choices** (`docs/episode-1-the-coin.md`): what Mikon does on the bank; Choice 3 and 4 watch Theseus and Pirithous sit down and Heracles carry off Theseus and the dog, leaving Pirithous (Apollodorus's version). The Oracle reads the choices back at the end.
- **The chapters** (`docs/game-design.md`): I Mikon, II Orpheus, then Psyche, Odysseus, Heracles, Aeneas, Sisyphus, Persephone. Only I and II exist.
- **The sources list** in `README.md` (Aristophanes, Virgil, Ovid, Apollodorus, Homer, Apuleius) and the verdict table in `docs/accuracy.md` ("Ancient", "Common variant", "Invented").
- **The red thread** (`docs/PLAN-level1.md`, assumption A2 and "The level, in one paragraph"): a glowing red thread guides Mikon and splits into three strands at the dock. Not built yet.
- **The art bible's Codex idea** (`docs/references.md`, Board update): the Codex as handwritten pages with red ink and red pins, not a clean menu.

## 4. The versions, character by character (sources checked)
"Checked" means the passage was read in a published translation online on 18 December 2026 (Theoi, Perseus, LacusCurtius, or the Durham "Living Poets" Orpheus pages) and says what the table says. Line numbers follow those translations; a few are approximate where the page doesn't print line numbers, and are marked "about". Anything not yet checked is in the list at the end of this section and must not go in the game until it is.

### Chapter I's cast (the first step only needs these)

**Theseus and Pirithous (in Chapter I, the film, and Chapter V).** Four different endings, all ancient:
| Thread | What happens | Who told it | Checked |
|---|---|---|---|
| Rescued, one of two | They sit on the Chair of Forgetfulness and can't get up. Heracles pulls Theseus free; when he reaches for Pirithous the earth shakes and he lets go | Apollodorus, *Epitome* 1.24 and *Library* 2.5.12; Diodorus 4.63.4 (Pirithous stays "because of his impiety") | Yes |
| Neither comes back | Both stay below forever | Diodorus 4.63.4 ("some writers of myths say neither returned"); Virgil, *Aeneid* 6.617 to 618 ("hapless Theseus sits, and evermore shall sit") | Yes (Virgil checked in English; the Latin words not compared) |
| The rock grew into them | They weren't chained: the stone grew into their flesh | Panyassis, a poet whose own book is lost, quoted by Pausanias 10.29.9 (describing Polygnotus's painting of the two seated) | Yes |
| No Underworld at all | A history-book version: "Aidoneus" is a king of the Molossians with a dog called Cerberus; Pirithous is put out of the way by the dog, Theseus is locked up, and Heracles talks the king into releasing him | Plutarch, *Life of Theseus* 31 and 35 | Yes |
Today the game and film follow the first thread; `lore.js` cites only Apollodorus.

**Cerberus (Chapter I's far bank, Chapter V).**
| Thread | What happens | Who told it | Checked |
|---|---|---|---|
| Fifty heads | | Hesiod, *Theogony* about 311 to 312 | Yes (number of heads; line numbers approximate) |
| Three heads (the one that stuck) | Heracles must master him without weapons, brings him up at Troezen, shows him to Eurystheus and takes him back | Apollodorus, *Library* 2.5.12 | Yes |
| Guided up by gods | Heracles' ghost tells Odysseus that Hermes and Athena guided him when he fetched the hound | Homer, *Odyssey* 11.625 to 626 | Yes |
Already in `docs/accuracy.md`: the honey cake (Virgil) and Psyche's barley cakes (Apuleius).

**Elpenor (Chapter I).** One teller only: Homer. He falls drunk from Circe's roof (*Odyssey* 10.550 to 560), asks Odysseus to bury him with his oar on the mound (11.51 to 83), and is buried with the oar planted on top (12.8 to 15). Checked. His Versions page says so plainly: "Only Homer tells this. Nobody argued with him."

**Mikon, and Psyche's old man (Chapter I, Chapter III).** One teller only: Apuleius, *Metamorphoses* 6.18 to 19. Psyche carries two coins in her mouth and two cakes, and must refuse the lame donkey driver, the dead old man floating in the river who begs to be pulled into the boat, and the old women weaving. Checked (in English translations). Psyche's whole story exists only in Apuleius, so every "version" of Psyche beyond his is ours. Mikon is the thread nobody wrote: the game's own invented branch, already marked "Invented" in `docs/accuracy.md`.

**Charon and the hundred years (Chapter I).** The unburied wander the bank a hundred years: Virgil, *Aeneid* 6.325 to 330 (checked). Styx or Acheron, and whether every coin was really "for Charon", are already set out in `docs/accuracy.md`; no new research needed for step 1.

**The title: Elpis, the last thing in the jar.**
| Thread | What the jar holds, and what hope means | Who told it | Checked |
|---|---|---|---|
| A jar of evils | Pandora lifts the lid, the evils scatter among people, and Hope alone stays inside under the rim | Hesiod, *Works and Days* 90 to 105 | Yes |
| A jar of good things | A man opens a jar of blessings; they all fly back to the gods, and only Hope is left for us | Babrius, fable 58 (Perry 312) | Yes (in English translation) |
| The good gods leave | Hope is the only good god still among people; Trust, Restraint and the Graces have gone to Olympus | Theognis 1135 to 1150 | Yes |
| Two jars | Zeus keeps two jars by his floor, one of evils and one of blessings, and mixes them into each life | Homer, *Iliad* 24.527 to 533 | Yes |
Hesiod never says whether Hope staying in the jar is kept *from* us or kept *for* us. That open question is the title, and it is the best possible ending question for the whole game (Chapter VIII).

### Later chapters (research done now so the idea holds up; nothing built until those chapters' turn)

**Orpheus (Chapter II).**
| Thread | What happens | Who told it | Checked |
|---|---|---|---|
| He looks back | He turns just before the light and loses her | Virgil, *Georgics* 4.453 to 527 (her last words about 494 to 498); Ovid, *Metamorphoses* 10.1 to 77 (the turn about 10.55 to 57) | Yes |
| A ghost, not her | The gods send him home with a phantom of his wife, because he wouldn't die for love | Plato, *Symposium* 179d | Yes |
| He brings her back | Orpheus led the dead back up; or charmed Persephone and brought his wife up, as Dionysus brought up his mother | Isocrates, *Busiris* 8; Diodorus 4.25.4; Euripides, *Alcestis* 357 to 362 (Admetus wishes for Orpheus's voice to bring his own wife back) | Yes |
| The oracle of the dead | No journey down: he goes to an oracle of the dead at Aornum, thinks her soul follows, turns, loses her and kills himself | Pausanias 9.30.6 | Yes |
| What scholars argue | The happy ending is the older one and the look-back came later (C. M. Bowra, "Orpheus and Eurydice", *Classical Quarterly* 2, 1952, 113 to 126); John Heath (1994) argued back that no surviving source clearly shows the happy ending as the main early version | | Bowra yes; Heath's article title not yet checked |

**Persephone (Chapters II and VIII).**
| Thread | Seeds | Time below each year | Who told it | Checked |
|---|---|---|---|---|
| The hymn | One | A third | *Homeric Hymn to Demeter* about 371 to 374 and 411 to 413 (seed), about 399 and 445 to 447 (a third) | Yes |
| The handbook | One | A third | Apollodorus 1.5.3 (Ascalaphus testifies) | Yes |
| Ovid, the calendar poem | Three | Half | Ovid, *Fasti* 4 (about 607 to 614) | Yes (line numbers approximate) |
| Ovid, the long poem | Seven | Half | Ovid, *Metamorphoses* 5.533 to 550 (seeds, Ascalaphus turned into an owl) and 5.564 to 567 (half the year) | Yes |
No ancient teller checked gives **six** seeds. See "Mistakes found" below.

**Heracles (Chapter V)** uses the Theseus and Cerberus threads above. **Psyche (Chapter III)** is single-source (Apuleius). **Odysseus (Chapter IV)** shares Elpenor's single source.

### Not checked yet (do not put in the game until checked)
- Pindar's hundred-headed Cerberus (`docs/accuracy.md` already says it; no fragment number found).
- Pausanias 3.25.5 to 6 (Heracles brought the dog up at Taenarum; Hecataeus said it was really a snake) and 2.35.10 (Hermione). The pages didn't load.
- Hermesianax (Orpheus goes down for "Agriope"): outcome not checked.
- The exact title of John Heath's 1994 article.
- The Latin of *Aeneid* 6.617 to 618 and *Georgics* 4 against the English line numbers.

### Mistakes found while checking (small fixes, not part of this plan; all four fixed on 18 December, commit 8afba6f)
1. `public/play/lore.js`, the pomegranate box: the Codex text says "The hymn says one; later tellers say six", and the riddle's answers are "Six", "Three", "Twelve" with Six as the right one. The ancient later tellers say three (*Fasti*) or seven (*Metamorphoses*). Six is a modern retelling. As built, a player who answers "Three" (Ovid's own number) is marked wrong.
2. `docs/game-design.md`, Chapter VIII: "six seeds". Same problem.
3. `docs/accuracy.md`, Chapter II: "You can choose not to look back: Invented. In every ancient version, he does." Isocrates, Diodorus and Euripides all have him bring her back (they don't mention the no-looking rule). The verdict should become "A minority ancient version".
4. `lore.js` cites only Apollodorus for Theseus; Diodorus and Virgil are worth adding when the Versions page is built.
Fixed on 18 December (Karnika: "Fix the four"), text only. The seed box still shows six little seeds as a 3D object; changing that would be an art change and needs her yes.

## 5. How versions show up in play (small, and inside the art bible)
Three pieces, smallest first. Each one reuses something that exists or is already planned.

1. **A "Versions" page for each legend in the Codex.** When you've met someone, their Codex page gets a second side: one handwritten page in red ink (the art bible's Codex idea), with the threads of their story drawn as red threads running from one knot. The thread the game follows is pulled taut; the others hang loose, each with a one-line summary and the teller's name and passage ("Diodorus 4.63.4"). A thread we guessed, rather than read, is drawn broken, labelled "Our guess", and listed in `docs/accuracy.md`. It unlocks from the save that already exists ("met"), so no new save system. Black page, ivory paper, red thread, gold for the taut line: no new colours.
2. **Endings credited to their teller.** When a scene follows one ancient writer, the last card says so, in the same subtitle style the game already uses: "This is how Apollodorus told it." When it follows none, it says "This one is ours." In Chapter I this is one card after the Theseus and Pirithous scene. In Chapter II (later), choosing not to look back would end with "This is how Isocrates and Diodorus told it" instead of being called invented, which is both truer and better.
3. **Red threads that branch the way the Fates spin them.** The red guide thread from `docs/PLAN-level1.md` already splits into three strands at the dock. Where a legend has rival versions, its strand can fray into as many threads as there are tellers, and you can follow the loose ones a little way to a small scene (a voice line, a picture, a Codex page). This waits for the red thread itself to be built and to pass its speed test (level 1 plan, A2). It is the only piece that touches the 3D world.

Not in this plan: whole alternate chapters per version (for example, playing Orpheus in Plato's version all the way through). That is the "potentially impossible" end of the idea and goes on the later list.

## 6. Definition of done (for the first step only)
1. Every Chapter I character with a story told by an ancient writer (Charon, Elpenor, Theseus and Pirithous, Cerberus, Mikon) has a Versions page in the Codex, plus one for Elpis (the title), found from the Codex's people page.
2. Every line on those pages names an ancient teller and passage that is in section 4 and marked checked, or is labelled "Our guess".
3. The page looks like the art bible: handwritten-style ink on a dark page, red thread, no bright colours. A screenshot next to the current Codex, and Karnika says it belongs.
4. Speed and size: no change to the frame rate (`node tools/perf.mjs`, two runs before and after) and the load grows by no more than 20 KB (`node tools/asset_sizes.mjs`).
5. The normal game is unchanged unless the URL has `?versions`, until Karnika says to turn it on.

## 7. Constraints
- **Money:** none. Text and code only. No paid credits; no voice recording (the credit cards are written, not spoken). If voiced lines are wanted later, that needs a cost estimate and her yes.
- **Downloads:** none. Use fonts already in the game for the handwritten look; a new handwriting font would be a download and needs her yes.
- **Plan order:** see section 9. Nothing here jumps ahead of the costumes or the fixes.
- **Chapter I first:** only Chapter I's cast gets pages. Chapter II's Orpheus and Persephone research stays in this doc until Chapter I is playable and Karnika says so.
- **Honesty rule:** no thread goes in the game unless its source is in section 4 and checked. Guesses are labelled as guesses on screen and in `docs/accuracy.md`.

## 8. Unverified assumptions
| # | Assumption | Test | Pass threshold |
|---|---|---|---|
| A1 | Players enjoy reading rival versions rather than finding them dry | Write Theseus's Versions page as plain text first (no code) and read it to Karnika | She says it's fun to read. If it reads like homework, the pages get shorter (one line per thread) before anything is built |
| A2 | The handwritten red-thread page can be drawn in the existing Codex without new art assets | One page, Theseus only, behind `?versions` | It looks like the art bible in a screenshot, with no download, and no change in fps |
| A3 | Credit cards don't break the film's timing | One card after the Theseus scene | The scene still plays to the end with no clipped line |

## 9. Where this fits in the plan order
The order in `CLAUDE.md` is: `PLAN-fixes`, then `PLAN-level1` Stage 0 (A1 to A3 left), then level 1 Stage 1 onward, then `PLAN-hell`. The costumes plan (Thea, Stage 1, items 3 and 5 still open) is the work in hand right now.

Recommended slot:
- **Step 0 (writing only, no game code):** write the Chapter I Versions text into this doc for Karnika to read (assumption A1). This can happen whenever Karnika says, because it doesn't touch the game or the costume branch.
- **Step 1 (the Codex Versions page, behind `?versions`):** after Thea's costume Stage 1 is signed off, slotted in with level 1 when the Codex gets its handwritten look. Karnika chooses the exact moment.
- **Step 2 (branching red threads):** only after the level 1 red thread exists and passes its speed test (`PLAN-level1` A2).
- **Step 3 (other chapters' versions):** only after Chapter I is playable and Karnika says so.

## 10. Stages

### Stage 0: Words first (no code)
- **Deliverable:** (the four small fixes from section 4 are already done); a "Versions" text for Charon, Elpenor, Theseus and Pirithous, Cerberus, Mikon and Elpis, added to this doc; the five unchecked sources either checked or dropped.
- **Acceptance:** every line traces to a checked source or says "Our guess". Karnika reads Theseus's page and says it's fun (A1).
- **Evidence:** the text itself, with sources.
- **Gate:** Karnika says "build it".
- **Cost:** none.

### Stage 1: Theseus's Versions page in the Codex (one page)
- **Deliverable:** behind `?versions`, a Versions side on Theseus and Pirithous's Codex page, drawn as red threads from a knot, taut for Apollodorus, loose for Diodorus, Virgil, Panyassis and Plutarch; plus one credit card after the Theseus scene.
- **Acceptance:** A2 and A3 pass; section 6 points 3 to 5.
- **Evidence:** screenshot next to the current Codex; perf and size before and after; files and lines changed.
- **Gate:** Karnika says it belongs.

### Stage 2: The rest of Chapter I's cast
- **Deliverable:** the same page for every character in section 6, and Elpis.
- **Gate:** Karnika's yes, then she decides whether `?versions` becomes the default (and, separately, whether to put it on the public site).

### Later stages (not planned in detail yet)
- Branching red threads in the world (after `PLAN-level1` A2).
- Chapter II: the Orpheus and Persephone threads, including the non-look-back ending credited to Isocrates and Diodorus.
- The finale's question: kept *from* us or kept *for* us.

## 11. Later list (out of scope)
- Whole chapters played in a rival version (Orpheus in Plato's version, Theseus in Plutarch's).
- Guessed threads for lost epics that survive only as summaries. They'd be the boldest part and the least certain; each would be marked "Our guess" and argued in `docs/accuracy.md`.
- Voiced credit lines (needs her yes on cost).
- Every myth outside this game's cast.

## 12. Permissions
**Code may do without asking:** read and edit this doc and `docs/accuracy.md` (once Karnika says go); look up sources online and read them; commit docs as Karnika Sehgal with no Claude lines.
**Code must ask first:** any change to the game code (from Stage 1); a new font or any download; recording voice lines or any paid credits; turning `?versions` on by default; updating the public site; merging any branch.

## 13. Stop conditions
Code stops, updates `docs/STATUS.md`, and asks Karnika when: a source can't be checked (the thread is dropped, not guessed silently); a step would need a download or credits; a step would touch the costume branch's files while that work is open; Karnika asks for more than this plan covers.

## 14. Decision log
| Date | Decision | Why | Options not chosen |
|---|---|---|---|
| 2026-12-18 | Start in the Codex, Chapter I's cast only, words before code | Smallest step, no art or speed risk, uses the existing save and Codex, keeps Chapter I first | Starting with the branching red thread (it doesn't exist yet); starting with Orpheus (Chapter II, out of order) |
| 2026-12-18 | Credit cards are written, not spoken | No recording cost, no timing risk | Voiced credits (later, needs her yes on cost) |
| 2026-12-18 | Only checked sources go in; guesses are labelled | The game promises it follows the ancient sources | Filling gaps silently |

## 15. Learning notes
- **New idea in this plan:** a "variant" is a different ancient telling of the same myth. The Greeks had no single official version; each poet or historian told it his own way, and later writers sometimes wrote down several and said "some say...".
- **Single-source myths:** some stories (Psyche, Elpenor) survive in only one writer, so there's nothing to compare. Their pages say so.
