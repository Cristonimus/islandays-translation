# Cut content in Island Days

Everything the finished game leaves unused, found by cross-checking four sources against each other:

- **Scripts:** every `settext`, `selection`, label, `jump` and flag in the 281 command files (`Script/script/`)
  against the text files (`Script/script_j/`). This finds lines that are never shown, branches that can
  never run, and flags that are checked but never set.
- **Executable:** the event table and the gallery (omake) table in `code.bin`, for v1.0 and v1.1.
- **Images:** every CG, cutin and sprite in `Layout/`, compared with what the scripts display and the gallery lists.
- **Voices:** all 6,925 cues in `sound/CueSheet_VOICE.acb`, compared with what the scripts play.
  499 recorded voice clips are never played. They were extracted and transcribed (Whisper, machine-made,
  so check them by ear). The full list is in [`unused_voices.tsv`](unused_voices.tsv).

Line numbers below are `script_j` text lines (the same numbering `translation/script/` uses). Voice cues
are named as in the voice bank (`al_0135` and so on).

---

## 1. Kokoro and Karen could die or vanish

This is the largest cut. Every girl has a "death" event and a "disappearance" event, which run when a
showdown (修羅場) goes wrong. For six girls they are full scenes. For the two youngest they are empty:

| Event | Sekai, Kotonoha, Setsuna, Otome, Hikari, Ai | Kokoro | Karen |
|---|---|---|---|
| Death (`ev_al000`–`007`) | full scenes (36–46 lines; Ai's is shorter) | `ev_al002`: title only | `ev_al006`: title only |
| Disappearance (`ev_al008`–`015`) | full scenes (34–37 lines) | `ev_al010`: title only | `ev_al014`: title only |

**But the scenes were recorded.** The voice bank numbers lines in script order, and there are unused
clips exactly where these four events would be:

- **Kokoro's death (`al_0135`–`al_0188`).** Kokoro sneaks out at night to meet Makoto: *"It's way past
  my bedtime, I'm so sleepy... but it's so I can be alone with Makoto-kun, so I'll bear it."* Then
  *"Waah! Makoto-kun, you're late!"* The rest is the killer, recorded once per possible killer: *"I won't
  hand him over to a little kid like you!"*, *"Makoto isn't coming. You get it now, right?"*, *"If only
  this kid weren't around, even I could..."*, *"That's... your true face..."*. Kokoro's last word is
  *"Onee-chan..."*
- **Karen's death (`al_0397`–`al_0453`).** *"I wonder if Senpai's coming soon? When he does, today we'll
  do this and that!"* / *"Senpai, you're late! As punishment, today..."* Then: *"Sis, this person's
  dangerous!"*, *"Sis! Help me!"*, *"Because you got pushy even though you're younger"*, *"This person was
  supposed to hate Senpai..."*, *"Yamagata-san... is that you?"*
- **Kokoro's disappearance (`al_0710`–`al_0730`).** The next morning: *"When we woke up Kokoro-chan was
  gone. The people who got up to use the bathroom say she was already gone in the middle of the night...
  so we're all out looking for her."*
- **Karen's disappearance (`al_0986`, `al_1054`–`al_1074`).** The same morning scene for Karen.
- **Ai's version of both (`ai_0063`, `ai_0095`).** In the death events, Ai's branch (see §2) has her
  ask *"Makoto... about Kokoro-chan..."* and *"Makoto, about Karen-san..."*. The final game only keeps
  the versions for the other girls.

**Everything built on top of it is still in the scripts, unreachable:**

- **Endings where a sister is left behind** (`00Common/ev_ed023`, lines 109–113 and 133–137, voiced as
  `ed_3866` and `ed_3930`). Kotonoha shouts *"Kokoro! We'll definitely come back for you!"*, and Otome
  shouts *"Karen! How long are you gonna hide?! We'll come back, so stay well!"*, as the rescue ship leaves.
- **Otome's ending without Karen** (`ev_ed023` 430–437, partly voiced as `ed_3238` and `ed_3242`). *"We have
  to come back for Karen... When she comes back, we'll be so close she gets jealous."*
- **Ai's dark ending** (`ev_ed023` 591–612, voiced as `ed_3484`–`ed_3521`). Karen is missing and Ai
  is plainly the reason:
  > **Makoto:** "Yeah. She looked up to me so much, always 'Senpai, Senpai'... so why..."
  > **Ai:** *"That's exactly why... and yet."*
  > **Ai:** "Makoto. When we get home, look only at me. Otherwise..."

  It ends: *"They searched the island several times after that, but Karen was never found."*
- **Otome's sneak-off ending, "the one who died is Karen"** (`00Common/ev_ed010`, branch 07, lines 92–95).
  Rumours spread that Otome did something to her own sister. She snaps: *"There's no way I'd do
  anything to my own sister!"* The branch only runs if flag `fl406` (Karen dead) is set, and only the
  empty `ev_al006` sets it.
- **Otome's "Karen is dead" branch** (`05OT/ev_ot004`, branch 06, lines 40–41, voiced as `ot_2951`):
  *"Huh? What kind of joke is that?"* / *"No, it's not a joke."*
- **Developer notes where the branches were removed:**
  - `ev_ed023`: "★Karen doesn't die, so omitted" (6 places) and "★Kokoro doesn't die, so omitted" (2 places).
  - `ev_ed023`: one comment breaks off mid-sentence: *"Otome's individual ending, if Karen is not alive, ..."*
  - `ev_ed014`: "Branch 05: Kokoro is dead → deleted" and "Branch 09: Karen is dead → deleted".
  - `ev_ed005`: "★No death event, so check omitted" for both sisters.

The "dead" flags for the sisters (`fl402` Kokoro, `fl406` Karen) and the "missing" flags (`fl410`, `fl414`)
are set only by the empty stubs.

**How the game switched it off.** Events are triggered from a table in the executable (140 entries,
starting at file offset `0x1a4fdc`). Each entry has an "enabled" field, and exactly six are disabled:
the four sister death/disappearance stubs, Ai's Showdown 1 (`ev_ai005`) and the Showdown End stub
(`ev_ed000`). The sister entries still have their trigger conditions filled in:

- Each death event fires at night when the victim's love stat is 59 or more and her romance flag is
  set, and the killer's dissatisfaction is 89 or more.
- **Kokoro's** death is set up with **Karen** as the killer, and **Karen's** death with **Kokoro** as the
  killer. Every other girl's death has one entry per possible killer, and the sisters are never killers
  of anyone else.
- The disappearance events fire the next morning once the matching death flag is set.

Nothing in the code treats the sisters specially; every routine that handles dead girls loops over all
eight.

## 2. Ai's route

- **The empty "Ai Showdown Event 1" wasn't unwritten. It was merged into other scenes.** `ev_ai006`
  says so: *"★Flow changed. The first round now branches off at the end of ai003. ai006 itself starts from
  the second round."* The night scene of Ai at the spring, washing a bloody towel, lives inside every
  death event as an "Ai" branch (marked `ここから愛修羅場イベント１`, "Ai Showdown Event 1 starts here").
  `ev_ai005` survives as a title-only stub that still adds affection and sets its read flag.
- **The jealousy test that skipped two girls** (`08AI/ev_ai003`, lines 139–143 and 163–167). Ai asks
  whether you have feelings for each girl. The questions about **Kokoro** and **Karen** were cut, but both
  were recorded (`ai_3653`, `ai_3693`), along with the lead-in *"Then..."* (`ai_3288`, line 6).
- **"You're secretly dating..." (`ev_ai003`, branches 07, 11, 16 and 19).** In two scenes Hikari and Otome
  tease Makoto about who he's secretly dating. The Kokoro and Karen versions are fully written, wired and
  voiced (`ai_3413`, `ai_3453`, `ai_3523`, `ai_3549`), but nothing jumps to them:
  > **Hikari:** "You're secretly going out with Kokoro-chan, aren't you? You criminal!"
  > **Otome:** "I know, you know. You're going out with Kokoro-chan, aren't you? That's a crime!"
  > **Makoto:** "I-it's legal... Wait, did Kokoro-chan tell you?!"

  The final game replaces them with one Makoto line: *"Phew. Looks like nobody found out about me and
  Kokoro-chan."* (lines 263–264).
- **Two placeholder CGs.** `ev_ai006` has two `;★仮ＣＧ` ("★temporary CG") markers in the scene where
  Ai shoots, and no CG is shown at either. One still has a stray uncommented line, `画面遷移` ("screen
  transition"), at script line 2248.

## 3. Kotonoha's kiss is never recorded, so its follow-up never plays

In Sekai's second showdown (`01SK/ev_sk006`), Kotonoha kisses Makoto and Sekai sees it (CG `cg250`).
Two later scenes check flag `fl576` ("kissed Kotonoha"), but **no script ever sets it**:

- `02KT/ev_kt004`, branch `ev_kt004_02` (lines 21–33, voiced `kt_1420`–`kt_1444`). This is a whole scene
  where Makoto tells Kotonoha that Sekai saw them and turns her down: *"I'm happy you feel that way, but I
  can't return feelings I can't return. I'm sorry!"* / *"Nooo..."*. The comment says *"(via ev_sk006)"*.
  It can never play.
- `07KR/ev_kr003`, where Karen asks whether you've kissed anyone. The Kotonoha check is always false.
  The comment there reads *"★Add more when there are more kiss flags."*

Since v2.1 the build sets `fl576 = 1` after the kiss in `ev_sk006`, which restores both (see §8).

## 4. Rainy Day 3: the escape hints

`00Common/ev_al018` ("Rainy Day 3") is the rainy-day talk where the group discusses how to get off the
island. Its comments list 14 branches marked **※省略 ("omitted")**: no tools, no slingshot, no bow, no
axe, no fishing rod, no kitchen knife, no good stones, no broken boat, an Otome/Ai version, a
Kokoro/Karen version, and others. All of them were recorded. About 80 unused clips (`al_2004`–`al_2789`)
are the girls discussing exactly those items:

> "If we had even basic tools, like knives or drills, there'd be a lot more we could do." /
> "A slingshot? Not the pachinko machines, the toy where you pull back the rubber." /
> "I saw a thick rubber cord in a plastic bag when we first cleaned this cottage." /
> "The string for a bow could be made from plants in the forest." /
> "The rubber boat we brought off the ship is deflated and stored in the cottage..." /
> "That boat seats six, but on a long voyage even one or two people would be cramped."

The girls also get some sharp lines aimed at Makoto (*"Itou's very existence is a crime that deserves
punishment"*). Ai was written out of the conversation too: *"Delete this, and change it so Ai doesn't
take part."*

**Not a bug, as it turns out.** Every path through the event ends with `jump flag_00`, but the label is
`*flag_000`. Tested in Azahar: the engine matches jump targets by prefix, so `flag_00` finds `flag_000`, and
the escape-route hint dispatch below it runs as designed. No other jump in the game is affected by prefix
matching.

## 5. Other scenes that exist only as voice

| Clips | What it is |
|---|---|
| `fd_0314`–`fd_0496` (36) | **The food crises with both girls together.** Each of the four food-crisis events (`ev_al100`–`103`) exists in an "X only" and a "Y only" version. These clips are the same scenes recorded a third time, with both girls of the pair present: Sekai and Kotonoha, Kokoro and Karen, Hikari and Setsuna, Otome and Ai. The lines match the single versions almost word for word, e.g. Kokoro *"There wasn't even a single banana..."* next to Karen *"Senpai, I'm sorryyy..."*. No script exists. Restored in v2.2 (§12). |
| `kk_3332`–`kk_3383`, `kk_3471`–`kk_3483`, `kk_3532`–`kk_3560`, `kr_3352`–`kr_3368`, `kr_3421`–`kr_3454` | **The lookout was meant to last two days.** The rescue-ship scene (`ev_kk016` / `ev_kr016`) was written as a lookout kept over several days. Kokoro's version is headed 心のみ（初回）, "Kokoro only (first time)". The cut clips fill the voice-id gaps right before the ship is sighted, and the stretch after the scene ends. **Day one:** nothing comes and the girl gets bored. Kokoro: *"Just watching the sea is more boring than I thought."* Karen: *"Karen wants to play with you, Senpai... A little playing with fire?"* The version with both of them is in the `kk_` bank, Karen's lines included. **The next day:** the girl comes back. Kokoro: *"I came agaaain! Let's find it today for sure."* Karen: *"Karen is a goddess of good luck!"* The shipped game joins day one straight to the sighting. Restored in v2.2 (§12). `kk_3544` and `kr_3435` (*"お姉も"*?) are unclear and not used. |
| `kr_3579`–`kr_3635` (12) | **Alternate takes of Karen's bird hunt.** The same lines as the shipped food-gathering scene `ev_kr018` (`kr_3515`–`3571`), in the same order. Nothing to restore. |
| `cl_1335`–`cl_1460`, `cl_1538`–`cl_2025` | **Two cut sets of morning lines, both in day 21's script (`ev_mn019`).** (1) **The "anxious" greetings.** Every morning script has an omitted `●<girl> 不安` ("anxious") greeting for each girl. The recordings for those slots are subdued good-mornings (*"Oh, Makoto..."* / *"Yeah."*). (2) **Day 21's food check.** After "it's been exactly three weeks", each girl's branch says `; 食料判定へジャンプ` ("jump to the food check"), but the label only ends the event, and text lines 26–100 are blank. The recordings that fill that gap have each girl start to voice her worry and back off: *"Um, Makoto... no, nothing. Later."*, Kokoro's *"When will Kokoro get to go home?"*, Setsuna's *"Do you think help will come if we just keep waiting?"*. Both restored in v2.2 (§12). |
| `ot_3214`–`ot_3253` (13) | **Alternate takes of the shared hot-spring scene.** `ev_ot006` uses the shared `ev_al021` recordings (`al_37xx`); these clips are the same lines recorded again for `ev_ot006`. Not new content. |
| `ot_2634` | Otome, cut from `ev_ot003`, which notes it as unused: *"I want to become one with you, Itou. Feelings, heart... and body."* |
| `kk_0505`, `kk_0509`, `kk_0519`, `kk_0638`, `kt_1640`, `kt_1645` | Extra Karen and Kokoro lines: *"Karen, why are you grinning over there?"*, *"Mmm... Makoto-kun, you idiot!"*, and Karen in Kotonoha's showdown: *"Karen doesn't mind trusting her laundry to Senpai."* |
| `bp_0072`–`bp_0889` (9) | Extra lines in the battle intro and epilogue scenes. |
| `sk_3215`–`sk_3413` | A second full take of Sekai's radio scene (`ev_sk016`) with slightly different wording. Not new content. |

The other 193 `bp_10xx`–`bp_13xx` clips are battle barks (*"I got stronger!"*, *"I'm bored~"*, *"Am I forgotten?"*).
The battle engine probably plays them directly, not through scripts, so they're likely not cut.

## 6. Lines marked 不使用 ("unused")

These lines have text but are never shown. Most were also recorded (see `UNUSED-TEXT` in
`unused_voices.tsv`).

- **Sekai's mom and Makoto's dad** (`01SK/ev_sk001` 43–44, 68–78, voiced as `sk_0282`–`sk_0360`). *"My mom
  knows your dad?"* / *"Wait, that **bearded guy** was your dad?"* This ties the trip to Sekai's family.
  The final game drops the link.
- **Prologue** (`ev_pr000`):
  - 263: Kokoro swung round and round by her arms, *"seen from the bridge"*.
  - 291: *"My dad has a boat like this, just smaller."*
  - 471, voiced as `pr_0948`: *"While you were asleep I searched the beach. We were the only ones who washed up."*
  - 1306–1307.
  - 1352–1355, voiced as `pr_2667`–`pr_2671`. Karen: *"Eep, so Sis survived too. Too bad."* / *"If Sis weren't around, I could spend more time with you, Senpai~"*
- **Kokoro asks Karen for help** (`03KK/ev_kk003` 38–42, voiced): *"Right after calling me her rival she
  asks me a favour like that. Kokoro-chan's still such a kid."*
- **Kokoro and the slingshot** (`03KK/ev_kk019` 2–3, voiced as `kk_3734`).
- **Sekai's radio** (`01SK/ev_sk016` 12–13, voiced as `sk_3341`): *"Wow, so this is a radio?"*
- **Single lines:**
  - `ev_sk003` 37–38: duplicate "kissed / never kissed" choices.
  - `ev_st006` 47.
  - `ev_ot001` 41.
  - `ev_ot004` 14, voiced as `ot_2877`.
  - `ev_al013` 16.
  - `ev_al018` 17, 19, 179.
  - The duplicated "Can't sleep either, Ai?" exchange in five death events (`ai_0014`).
- `ev_ed023` 200, 250, 300 … 550: index markers (`＊ev_ed015「世界個別エンド」＊＊＊…`) left over from when each
  girl's ending was a separate file.

## 7. Images

| Asset | Status |
|---|---|
| **cg195** | **Karen's boat CG in her other outfit** (red top, sprite set `ch07b`). In v1.0 the script showed `cg194`, which **wasn't on the cartridge**, while the gallery listed `cg195`. v1.1 added a new `cg194` with Karen in her `ch07a` outfit (white top, blue shorts) and pointed the gallery at it. `cg195` is the original art, now unused. |
| **cg373** | **Kotonoha after dropping the saw.** It's the same shot as `cg372` with the bloody saw gone from her hand. In `ev_kt006e` the script plays the "metal clatters to the floor" sound right after `cg372` but never switches to `cg373`. You can see it only in the gallery, since gallery pages unlock per page (flags `sf101`–`sf170`), not per image. |
| **cg970** | **A sepia "END" card**: the island long shot (`cg990`) in sepia with **END** in the corner. It isn't in the gallery and no script uses it. |
| **cut011** | **Red oil drums.** It's a recolor of the fuel cutin (`cut012`, green drums) and is never used. |
| **Starvation-ending CGs (missing)** | `ev_ed002` has seven `;★ＣＧなし` ("★no CG") markers. Each girl's branch was meant to show the starvation CG (`50ed_hng`) *"with the other characters removed, showing only <girl>"*. They show a plain background instead. |
| **Sprite expressions _20–_30** | Every girl has a second set of 9–11 expressions (`ch0Na_20`…`_30`) that are slightly darker and flatter-lit. The scripts use them 3–4 times per girl at most. They might be meant for evening scenes, but nothing selects them automatically. |
| **Rain backgrounds (never shown)** | Every location background comes in five versions, chosen by the last digit: 0 day, 1 rain, 2 evening, 3 night, 4 rainy night. A script writes `bg01` and the engine appends the current `bgtime`. Nothing ever sets `bgtime` to 1 or 4, so these 13 are never shown: rain and rainy-night versions of the beach (`bg011`, `bg014`), cape (`bg024`), cottage (`bg034`), cave (`bg054`), spring (`bg071`, `bg074`), forest (`bg081`, `bg084`), jungle (`bg091`, `bg094`) and broken house (`bg101`, `bg104`). Rainy days happen entirely indoors. A rain-weather system was drawn but never wired up. Only the cottage interior and a few others use their rain versions, named explicitly. |
| **bg003** | A plain white screen next to the black, red and yellow-flash screens (`bg000`–`bg002`). Never used. |

## 8. Bugs (fixed in v2.1)

These aren't cut content, but they hid content or broke it. Since v2.1, `tools/build.py` fixes them
(`SCRIPT_FIXES`):

| Where | Problem | Fix |
|---|---|---|
| `01SK/ev_sk006` | Never sets `fl576` (kissed Kotonoha), which locks out the `ev_kt004` scene and Karen's kiss check (§3). | Sets `fl576` when the kiss CG is shown. |
| `07KR/ev_kr003` | The "※kissed Kokoro" check tests `fl591`, which is set by an unrelated Karen talk in `ev_kr000`. Kokoro's kiss flag is `fl581`. So the check fired for the wrong reason and never for the right one. | Checks `fl581`. |
| `05OT/ev_ot006` line 522 | `var fl421 = 1` (hot spring done) sits after a `jump`, so it never runs. The comment says it must be set *"so that ev_al021 doesn't trigger"*, so the hot-spring scene could play twice. | Moved before the jump. |
| `02KT/ev_kt005` lines 302, 309, 312 | These call `kt_0002`, `kt_0020` and `kt_0028`, which don't exist, so the lines were silent. The recordings are in the bank as `ed_0002`, `ed_0020` and `ed_0028` (*"Makoto-kun?!"*, *"Makoto-kun... your head's bleeding!"*). | Plays the `ed_` cues. |
| `07KR/ev_kr003` line 78 | `playvoice kr_08147` is a typo for `kr_0814` (Karen: *"...Yes."*). | Fixed. |

Left alone:

- `00Common/ev_al018` `jump flag_00` works (see §4).
- Stray uncommented text lines (`キャラ消去` ×4 in `ev_ed001`, `画面遷移` in `ev_ai006`) are ignored by the engine.

## 9. Smaller leftovers

- **Showdown End stub.** `ev_ed000` ("修羅場エンド") is a title-only stub, but it's in the event table and
  sets ending flag `sf000`. The real Showdown endings are written inline in `ev_kt005` and `ev_ai006`,
  which set `sf000` themselves.
- **Optional cuts that were applied.** `ev_st016` and `ev_hk016` note: *"If peeking from a low angle is a
  problem, cut after line 42/45 and connect to '...Itou?'"*. Both cuts were made, and neither the text nor
  any voice survives.
- **Joke lines flagged for removal but kept.** `ev_kk017`: *"If the Naruto speech is a problem, delete
  just 'dattebayo'"* and *"If the Ninja Slayer speech is a problem, delete this line and the next."*
- **Weapon trait "予備" ("Reserve")** in `code.bin`, next to Burn, Pierce and Anti-air: an unfilled slot.
- **`Layout/common.arc` contains `test_font_u.bclyt`**, a font test screen full of あああ. The game reuses
  it for the version label.
- **BGM numbering gap.** The song bank goes `s07_adv_sad` → `s09_adv_sweet`, so there's no `s08`.
- **Missing voices noted by the developers:** `;★ボイス未収録` ("voice not recorded") in `ev_al016`,
  `ev_al017` and `ev_st005`, and `;★音声漏れ` ("voice missing") in `ev_al021`.
- **Trivia.** `ev_sk016` mentions *"Noboru (陟), a character from the Summer Days drama CD: Sekai and
  Setsuna's childhood neighbour, who died when Sekai was in elementary school."*

## 10. Things that look cut but aren't

- **"Romance Event 1" for Kokoro, Setsuna, Otome and Ai** (`ev_kk000`, `ev_st000`, `ev_ot000`, `ev_ai000`)
  contain only a title and "Choice 1/2/3". That's because Romance Event 1 is **shared between two girls**:
  `ev_sk000` (Sekai + Setsuna), `ev_kt000` (Kotonoha + Kokoro), `ev_hk000` (Hikari + Ai) and `ev_kr000`
  (Karen + Otome). Each sets both girls' read flags. The stubs aren't in the event table.
- **Per-girl ending files `ev_ed015`–`ev_ed022`** are title-only because those endings are written inside
  `ev_ed023`. They aren't in the event table either.

## 11. Checked, nothing cut

- **Battles.** The 27 battle days use 23 story stages: the stage number doesn't advance on the four rainy
  days. Each day picks one of three intro events by strength, and all 13 intros, 11 win events and 5
  loss events are used. Story stages use maps 1–23. The 10 Extras stages reuse story maps and add
  maps 24–25. All 25 maps, 16 object models, 10 enemy types (every one spawns somewhere), 9 unit
  models and 9 battle cut-ins are used.
  - The only leftover files are `Model/CommonCam.bccam` and `Model/IDenv.bcenv`, an older camera and
    lighting setup that nothing loads (the game uses `OrthoCam` and `CommonEnv`).
  - Day 19's difficulty thresholds (900/1100) are higher than day 20's (900/1000), probably a typo in the data.
- **Sound effects.** Scripts play `seNNN` through a table in the executable. Numbers 11–50 and 81–84
  are the ADV sound bank, and 1–8 and 51–71 are the 34 menu/battle sounds in `IslanDays3DS.bcsar`.
  - Every archive sound is used.
  - The only unused ADV sound is `adv37_gunshot_R` (`se038`).
  - The kiss and hammer sounds pick between two takes at random.
  - A variant argument (`se053,1`) only works with three-digit numbers, so lines like `se54,3` play a random take instead.
- **Music.** Every track in the song bank is played, by scripts or by the game itself (title, menu,
  battle variants, bad-end jingle, date change). Track numbers 1 and 8 have no song. 1 is probably the
  vocal opening, which plays inside the opening movie. 8 is simply missing from the bank.
- **Executable text.** No unreferenced Japanese text. The staff roll credits the theme song as
  『Pradise～Past…』 (sic).
- **Event triggers.** The full trigger logic for story events, mornings, food-crisis events and endings
  has been decoded (see the "How the game switched it off" note in §1).

## 12. Restored content (v2.2, work in progress)

The patch can play the cut content back. At the start of a new game it asks **"Play with the restored
content?"**. Choosing "Restored content" sets story flag `fl900`, which is saved with the playthrough
and cleared on New Game. Everything below is skipped unless that flag is set, so "Original game"
plays exactly like the normal translation. The data lives in `translation/restore.py` (patches) and
`translation/restore/` (whole new event scripts). `tools/build.py` applies it.

Saves made with the switch on show a fourth line, **"Cut content ON"**, in the slot box of the Load,
Save and Data Clear screens. This is `slot_marker()` in `tools/build.py`: a small code hook in the
three slot-box routines, plus a new text pane `TextBox_04` in `save_load_text.bclyt`. Saves from
before v2.2 have the flag off, so they load as the original game and show no marker.

**Fully original** (text and voice from the game files, only reconnected):

- **Ai's route (§2):**
  - the Kokoro and Karen versions of Hikari's and Otome's "you're secretly dating..." teasing;
  - Ai's jealousy questions about Kokoro and Karen.
- **`cg373`:** Kotonoha after dropping the saw is shown after the clatter (§7).
- **Deleted lines (§6), back in their original places:**
  - prologue: the giant swing, Kokoro's dad's boat, "we're the only ones on this beach", Karen's "too bad Sis survived";
  - Sekai's mom knowing Makoto's dad;
  - the radio line;
  - Karen covering for Kokoro;
  - Setsuna's and Ai's single lines;
  - Otome's reply in her otherwise empty branch.
- **Endings and branches that check whether a sister died** (§1):
  - the departure scene where Kotonoha or Otome is left calling for her sister;
  - Otome's ending without Karen;
  - Ai's ending without Karen, including the dark version when Ai was the killer;
  - Never End skipping a dead sister;
  - Otome's "Karen is dead" reaction.
  - Otome's sneak-off epilogue about the missing Karen needed no change: it already checked the flag.

**Rebuilt from the recordings** (voices from the bank, text transcribed and checked; some lines adapted):

- **Kokoro's death (`ev_al002`) and Karen's death (`ev_al006`):**
  - Built on Kotonoha's death event. The killers are Sekai/Otome/Hikari/Ai for Kokoro and Kotonoha/Sekai/Hikari/Ai for Karen, matching the voices and the "sisters never kill" note.
  - The game's own event-table entries are switched on, with their original trigger conditions and the restore flag added. A new flag `fl901` records that Ai killed Karen, for Ai's ending.
  - Kokoro's Ai branch reuses Ai's line from Kotonoha's death. The clips `al_0186`/`al_0188` sound like Kokoro and Kotonoha rather than Ai and Kokoro, so they're left out until someone checks them by ear.
- **Kokoro's and Karen's disappearances (`ev_al010`, `ev_al014`):**
  - Karen and Ai report them (identified by voice, and by Ai being the only girl who says both "Itou" and "Karen-chan").
  - Makoto's lines and the narration follow the template the other disappearances use, and his last line names the sister left behind.
- **"Anxious" morning greetings:**
  - Each girl's own recording for the empty slot is used, in all 16 morning scripts. Makoto's replies are written.
  - They play once someone has died or vanished, after the bad-mood and romance checks. The original condition is unknown.
- **Day 21's food check:**
  - After "it's been exactly three weeks", the girl Makoto is closest to starts to voice her worry about being stranded, then backs off.
  - It plays when food is below 40. The threshold is our guess: the deleted check's condition is lost.
- **Otome's full line in Kokoro's event 4:** *"Karen, what are you grinning about over there?"* (`kk_0519`) replaces the borrowed "Karen?" clip, now that Karen's lines before it are back.

- **Rainy Day 3 hints (§4):**
  - Seven of the omitted hint branches: tools, slingshot, bow, axe, fishing gear, knife, good stones.
  - Hikari's and Ai's lines are the recordings. Makoto's lines between them were lost and are written on the pattern of the surviving branches.
  - They play when the group still lacks that item and nobody has died, before the generic hint.
  - The boat hint (branch 20), whose reply depends on how Makoto reached the island:
    - Otome/Ai start: the rubber boat they brought off the ship, too small for a long voyage;
    - Kokoro/Karen start: the rubber boat Makoto escaped on, and Hikari's jab about it;
    - other starts: building a raft;
    - then the omitted merge: "maybe something has washed ashore somewhere".
  - Ai's two lines removed from the gun hint ("so Ai doesn't join the conversation"), and her commented-out line in the signpost hint.

- **Food crises, both girls together (§5):**
  - The four food-crisis events each have an "X only" and a "Y only" version. Recordings of a version where both girls come together (`fd_0314`–`fd_0496`) were cut.
  - Restored as a third version, played when both girls are alive.
  - Makoto's lines come from the single versions, lightly adjusted for two listeners.

- **The lookout over two days (§5):**
  - Kokoro alone, Karen alone, and the two together, in both routes.
  - Day one ends with no ship. The next day the girl comes back, and the shipped sighting follows.
  - Makoto's lines and the "next day" narration are written.

**Written for the restoration** (no original text survived):

- Makoto's lament for Kokoro and for Karen in the solo sneak-off ending (`ev_ed014`), on the pattern of the other girls' laments.

**Not restored yet:**

- Rainy Day 3:
  - branch 34, Hikari teasing that Makoto found the broken boat "while flirting with Yamagata" (`al_2659`/`al_2661`): no event where Ai finds the boat exists, so nothing could trigger it;
  - branch 36, a sunny-day version of the talk (`al_2683`–`al_2699`): nothing in the game schedules this event on a sunny day;
  - the unclear clip `al_2030`.
- a CG for the departure without Kokoro or Karen (none exists, so a plain beach background is used)

---

**The common thread:** the original design was much darker. Any girl, including the two youngest,
could be killed or disappear, Ai was a yandere murderer, and endings left sisters behind on the island.
The developers wrote the sisters out of the killing system and cut the branches built on it, but much of
it was already **recorded**, and most of what was cut is still in the files.
