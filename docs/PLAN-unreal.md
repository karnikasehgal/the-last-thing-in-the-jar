# PLAN: The Coin's people, made in Unreal Engine

**Version:** v1
**Date:** 2026-12-18
**Status:** Draft. Waiting for Karnika's yes to download Unreal (Stage 0).
**Project folder:** `~/Documents/elpis`. Unreal work goes in `~/Documents/elpis-unreal` (Unreal projects are tens of gigabytes; they stay out of the game's git). Progress goes in `docs/STATUS.md`. House rules: `CLAUDE.md`. Art bible: `docs/references.md`.

### Change notes
- v1 (2026-12-18): First version. Karnika, 18 December: "It's been what, months, and you haven't been able to do it for me. So use Unreal Engine." This replaces the Blender route in `docs/PLAN-costumes.md` for the people. Blender Thea (branch `costumes/thea`) stays as the fallback and as what the game shows until an Unreal version passes.

---

## 1. Goal
The people should look like the costumes board: real faces, real hair, couture cloth that falls and clings, under candlelight. Three months of building them by hand (Rocketbox bodies, then MakeHuman and Blender cloth) got close on the gown's shape but not on the faces, the hair or the finish. Unreal Engine's MetaHuman makes film-quality faces and hair in minutes, and Unreal's lighting is far beyond what a browser can draw.

## 2. The uncomfortable truth, said first
Unreal can't run inside a web page. The game today is a browser game at coin.klickbaitbyk.com. So there are three ways to use Unreal, and they give very different results:

| Route | What players see | Cost |
|---|---|---|
| **A. Unreal makes the people; the browser game shows them** | Better faces and hair than now, but drawn by the browser, so most of Unreal's look (its lighting, skin and hair rendering) is lost. Hair has to be simplified for the browser. | Smallest change. Weeks. |
| **B. Unreal films the story; the browser game plays the films** | The wedding, the choke, the funeral and every close-up become films rendered in Unreal at full quality, played inside the browser game. Walking around (the river, the arcade, the ferry) stays in the browser. `docs/PLAN-fixes.md` v2.2 already turned the wedding into a film of stills, so this is that plan with Unreal footage. | Medium. Film files are big: each minute of video adds about 10 to 20 MB to the download. |
| **C. The whole game moves to Unreal** | The full Unreal look everywhere. | Largest. Rebuilding two chapters from scratch, months. It stops being a website: players download a Mac or Windows app. |

**Recommendation: B.** It puts Unreal's full quality exactly where the people are seen up close (the films), keeps the game on the website, and doesn't throw away the two chapters that already play. Route A loses most of what Unreal is good at; route C costs months and the website.

## 3. Facts checked (18 December 2026)
- **This laptop:** Apple M5 Pro, 24 GB memory, 811 GB free, macOS 26.5.2. Only Apple's command-line tools are installed, not the full Xcode.
- **MetaHuman on Mac:** Unreal 5.7 added MetaHuman Creator on macOS ([Epic, 5.7 release notes](https://dev.epicgames.com/documentation/metahuman/metahuman-5-7-release-notes)).
- **A known risk on this exact laptop:** a forum report says Unreal 5.6 and 5.7 fail to start on M5 Macs with macOS 26; the workaround was starting with plugins switched off ([forum](https://forums.unrealengine.com/t/unreal-engine-5-6-5-7-fails-to-start-on-apple-m5-macos-26/2720365)). Stage 0 tests this first.
- **Xcode:** Unreal on Mac wants the full Xcode (26.0 to 26.1.1; 26.4 doesn't work) ([Epic](https://dev.epicgames.com/documentation/unreal-engine/macos-development-requirements-for-unreal-engine)).
- **Download:** Epic Games Launcher, Unreal 5.7 (roughly 40 to 60 GB installed; Epic gives no exact figure) and Xcode (about 3 GB to download, more than 10 GB installed). Unreal and MetaHuman are free for this.
- **Only Karnika can do:** sign in to Epic Games (her own account) and accept Epic's licence; sign in with her Apple ID for Xcode if the App Store asks.

## 4. Stages

### Stage 0: Does Unreal work on this laptop? (one sitting)
1. With Karnika's yes: install the Epic Games Launcher, Unreal 5.7 and Xcode 26.1.1. Karnika signs in to Epic herself.
2. Unreal starts on the M5 (with the forum workaround if needed). MetaHuman Creator opens.
3. **Pass:** Unreal and MetaHuman Creator both open, and a test scene renders. **Fail:** go back to Blender (`docs/PLAN-costumes.md`) and tell Karnika plainly.
- Heat: Unreal is heavier than Blender. Never Unreal, Blender and the game in a browser at the same time. Unreal is closed when a session ends.

### Stage 1: Thea as a MetaHuman (one or two sittings)
- Thea made in MetaHuman Creator to match the pin of the woman between the columns: face, dark hair in a knot, gold band.
- Her gown (sleeveless ivory V-neck, broad gold belt, dusty-blue drape from the left shoulder, blue forearm panels) re-used from the Blender gown and put on her with Unreal's cloth.
- **Evidence:** five views and a face close-up under candlelight, next to the pin. **Gate:** Karnika says it matches.

### Stage 2: One shot filmed (one sitting)
- The ring close-up ("Mikon? Mikon, look at me") filmed in Unreal: the wedding's pergola, candlelight, Thea, Kleio, Lykon, Nikias, then played inside the browser game in place of today's shot.
- **Evidence:** the same moment, old and new, side by side; the video's size in MB; the game's speed before and after. **Gate:** Karnika says yes, keep going.

### Stage 3 onward
Written after Stage 2, from what Stages 0 to 2 show: the rest of the cast, then the wedding and funeral films.

## 5. Not in this plan
- Moving the game itself to Unreal (route C).
- Paid tools (Marvelous Designer for cloth, paid hair). Ask first if Stage 1 shows Unreal's free tools can't make the gown.
- Updating the public site: it only changes with Karnika's yes.

## 6. Decision log
- 2026-12-18: Unreal Engine for the people (Karnika: "So use Unreal Engine").
- 2026-12-18: Route B recommended (Unreal films the close-ups, the browser game plays them), so the game stays a website and nothing already built is thrown away.
