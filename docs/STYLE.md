# Island Days — English translation style guide

## Format of translation files
`translation/script/<folder>/<event>.txt` — one line per game text line:

```
<line number><TAB><English>
```

* The number is the physical line number in the Japanese `script_j` file (see `work/sheets/`).
* Write plain ASCII: `"` and `'` become curly quotes automatically, `--` becomes `―`. Use `...` for ellipses
  (the font's `…` glyph is a Japanese mid-line ellipsis).
* The builder word-wraps and splits long lines into extra pages automatically (max 68 characters per
  page). Put `|` where you want to force a page break.
* Choices (`[CHOICE]` in the sheets) must be **22 characters or less**.
* Speaker names: `translation/names.txt` (max 9 characters).

## Characters
| Japanese | English | Notes |
|---|---|---|
| 伊藤誠 | Makoto Itou | Protagonist, narrator. Casual, a bit lazy, easily flustered. |
| 西園寺世界 | Sekai Saionji | Cheerful, teasing, energetic. |
| 桂言葉 | Kotonoha Katsura | Polite, soft-spoken (uses desu/masu → polite English, no contractions-heavy slang). |
| 桂心 | Kokoro Katsura | Kotonoha's little sister; childish, refers to herself as "Kokoro". |
| 清浦刹那 | Setsuna Kiyoura | Sekai's childhood friend; terse, deadpan, blunt. Calls Makoto "Itou" (rarely "Mako-chan"). |
| 加藤乙女 | Otome Katou | Sporty, tsundere-ish, rough speech. Calls Makoto "Itou". |
| 黒田光 | Hikari Kuroda | Bright, casual, friend of Setsuna/Sekai. Calls Makoto "Itou". |
| 加藤可憐 | Karen Katou | Otome's little sister; calls Makoto "Senpai". |
| 山県愛 | Ai Yamagata | Calls Makoto "Makoto" (sometimes "Itou"). |

## How people address each other (keep honorifics)
* Makoto → Sekai, Kotonoha, Karen, Ai: first name · Setsuna: "Kiyoura" · Otome: "Katou" · Hikari: "Kuroda" · Kokoro: "Kokoro-chan".
* Sekai → Kotonoha: "Katsura-san", Ai: "Yamagata-san", Otome: "Katou-san".
* Kotonoha → Makoto: "Makoto-kun", Sekai: "Saionji-san".
* Kokoro → Makoto: "Makoto-kun", Kotonoha: "Onee-chan", Karen: "Karen-chan".
* Karen → Makoto: "Senpai", Otome: "Onee-chan", Kokoro: "Kokoro-chan".
* Ai → Otome: "Katou-san".
* 先輩 → "Senpai" (capitalised when used as a name). お姉ちゃん → "Onee-chan" when used to address/refer to a sister.
* Translate the honorific exactly as the Japanese uses it; never add one that isn't there.

## Terms
| Japanese | English |
|---|---|
| コテージ | the cottage |
| 食糧 | food supplies / provisions (UI: "Food") |
| 廃屋 | the abandoned house |
| 密林 | the jungle |
| 洞窟 | the cave |
| 岬 | the cape |
| 泉 | the spring |
| 海岸 | the beach |
| 無線 | the radio |
| ボート | the boat |
| クルーザー | the cruiser |
| ヌシ | the Lord (of the swamp/forest — legendary beast) |
| 必殺技 | Special Move |
| ウェーブ | Wave |
| BP | BP |

## Tone
* Natural, idiomatic English that sounds like the characters, not like a dictionary.
  Keep jokes working in English; keep innuendo as suggestive as the original, no more.
* Makoto's narration (lines without 「」) is casual first-person present/past as in the original.
* Keep stutters ("W-wait"), elongations ("Nooo"), and trailing ellipses where they carry tone.
* Sound effects/onomatopoeia: translate to English equivalents ("*splash*") or describe.
* Don't over-explain Japanese culture; a natural equivalent beats a footnote.
