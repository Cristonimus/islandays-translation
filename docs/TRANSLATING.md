# Making a translation into another language

This guide shows how to make your own translation of Island Days, for example into Spanish,
French, German, Portuguese or Russian, using the same tools as the English translation.
You don't need to know programming, but you do need to be comfortable running a few commands
in a terminal and editing plain-text files.

> **Never share or commit game files.** You need your own dumps of the game. Only your text files
> and the tools belong in a repository. The built patch (`dist/`) is what players install.

---

## 1. What you need

| What | Why |
|---|---|
| Island Days, decrypted `.cci` (cartridge) or `.cia` (eShop) dump | the game's text and graphics |
| The **v1.1 update**, decrypted `.cia` | the patch targets the v1.1 executable |
| [Python 3.10+](https://www.python.org/) | runs the tools |
| Python packages `pillow` and `numpy` | `python3 -m pip install pillow numpy` |
| Font **Noto Sans CJK** or **Noto Sans JP** (Bold and Black weights) | used to redraw menu graphics |
| [ffmpeg](https://ffmpeg.org/) with libass, and the **Noto Sans** font | burns the opening song's lyrics into the movie |
| Optional: [Azahar](https://azahar-emu.org/) emulator | quick testing |

Fonts: on Linux install the `noto-fonts-cjk` package. On Windows or macOS, download
Noto Sans JP from Google Fonts and install it. If the tools can't find it, set the environment
variable `ISLANDAYS_FONT_DIR` to the folder that contains the font files.

Dumping and decrypting the game is outside the scope of this guide. Use your own console and the usual
3DS homebrew tools (for example GodMode9). Decrypted files are required.

---

## 2. Set up the project

```sh
git clone https://github.com/Cristonimus/islandays-translation.git
cd islandays-translation
mkdir game            # put the decrypted game .cci/.cia and the v1.1 update .cia in here
python3 tools/extract.py   # unpacks everything into work/  (run once)
python3 tools/sheets.py    # writes readable Japanese "context sheets" into work/sheets/
python3 tools/build.py     # builds the English patch, to check that everything works
```

If `build.py` ends with `0 warnings`, your setup is correct.

### Start your own translation from the English one

Keep a copy of the English text as a reference, then empty the script folder so the progress tools
can track your own work:

```sh
cp -r translation reference-en         # English reference (not used by the build)
rm -r translation/script/*             # your translation starts empty
```

Lines you haven't translated yet stay in **Japanese** in the game, so you can build and test at any
time.

If you'd rather translate on top of the English text (replacing it line by line), skip the `rm`. The game
then shows English wherever you haven't translated yet, but `todo.py` can't show your progress.

---

## 3. How the files work

```
translation/
  script/<folder>/<event>.txt   story text, one file per game event
  names.txt                     speaker names (name plates)
  code_strings.tsv              text stored inside the game program (menus, map choices, credits...)
  images.py                     text drawn into images (title menu, buttons, tutorial screens)
  VERSION                       version shown on the title screen
```

### 3.1 Story text: `translation/script/`

Look at a scene with its speakers, choices and line numbers:

```sh
python3 tools/view.py 01SK/ev_sk003 --todo --ref reference-en/script
```

Output:

```
    1 [誠] あ……世界が、一人でいるな。
       = Ah... Sekai's alone.
   12 [CHOICE] 声をかける
       = Call out to her
```

* The number is the line number. `[誠]` is the speaker. `♪` after a name means the line is voiced.
* `[CHOICE]` lines are menu choices. `[unused]` lines are never shown and can be skipped.
* `--todo` hides lines you have already translated. `--ref` shows the English line under each one.
* Add a range to see part of a file: `view.py 01SK/ev_sk003 1 40`

Write your translation in `translation/script/01SK/ev_sk003.txt` (same folder and name as the sheet),
one line per game line: **line number, a TAB character, your text**:

```
# lines starting with # are comments
1	Ah... Sekai está sola.
12	Hablarle
```

Rules:
* **Dialogue lines include their quotes**, exactly like the English files: `2	"Mmm......"`.
  Narration has no quotes.
* You don't need to break lines yourself. The builder word-wraps and splits long text into
  several pages automatically. Put `|` where you want to force a new page.
* **Choices: at most 22 characters.** The builder warns if a choice is longer.
* Use `...` for ellipses (the font's `…` is a Japanese mid-height one). `--` becomes a long dash.
* Straight quotes `"` and `'` become curly quotes automatically, English-style. If your language uses
  other quotes (« », „ “), type them directly.

Progress for the whole game, or one folder:

```sh
python3 tools/todo.py          # every file, with missing line ranges
python3 tools/todo.py 03KK     # only Kokoro's route
```

Repeated lines: many short scenes repeat with small changes (the same event for different girls).
`python3 tools/tm.py fill 03KK` copies your translation of any **identical** Japanese line (longer than 12 characters) that
you've already translated into the files that are still missing it.

Folders: `ev_pr000` prologue · `00Common` shared events and endings · `01SK` Sekai · `02KT` Kotonoha ·
`03KK` Kokoro · `04ST` Setsuna · `05OT` Otome · `06HK` Hikari · `07KR` Karen · `08AI` Ai ·
`09Battle` battle intros and results · `10morning` morning greetings.

### 3.2 Names: `translation/names.txt`

```
1	Makoto
2	Sekai
```

Line number = name number in the game. **At most 9 characters.**

### 3.3 Program text: `translation/code_strings.tsv`

Menus, the daily activity choices, save/load messages, gallery titles, ending names, weapon names,
skill descriptions and the staff credits live inside the game program. Each row is:

```
<offset><TAB><u16|sjis><TAB><text><TAB># <Japanese original>
0x8a9cc	u16	Load this data. Are you sure?	# データをロードします。よろしいですか？
```

* Change **only the third column**. Never edit the offset or the `u16`/`sjis` column.
* `\n` is a line break.
* The text can be longer than the Japanese. The builder moves strings that don't fit into free space and
  reports `code strings: N/N placed`. If it reports fewer placed than total, shorten some strings.
  (Free space is limited. The start of the code and read-only data padding is kept empty because
  Luma3DS writes its LayeredFS hook there on real hardware. Strings placed there showed as garbage.)
* Keep these short. The boxes on screen are small:

| Strings | Rough limit |
|---|---|
| daily activity choices (`... with Sekai`) | ~38 characters |
| weapon names | ~12 characters |
| skill descriptions (`0x1877c8`-`0x1878e8`) | 3 lines of ~13 characters (use `\n`) |
| ending names (`sjis` rows) | ~32 characters |
| Extras help line | ~40 characters |
| save/delete warnings | 3 lines of ~30 characters |

* The title screen row `0x120480` reads `Ver. 1.1 - ENG MOD {VERSION}`. Change "ENG MOD" to
  suit your language. `{VERSION}` is replaced with the first line of
  `translation/VERSION`.

### 3.4 Images: `translation/images.py`

The title menu, option labels, battle labels, buttons and the 17 tutorial screens are pictures.
`images.py` lists each picture and the text to draw into it. Change only the text strings, for example:

```python
L('title', 'newgame', 'New Game', size=12.5, align='right'),   ->   L('title', 'newgame', 'Nueva partida', ...)
T(0, 'Game Rules', 'Place units to fight off enemies\n...')       # tutorial: title, then body with \n
```

* `kind='segments'` entries (`High/Mid/Low`, `Slow/Normal/Fast`, the character name strips) must keep
  the same number of words.
* The build redraws the pictures automatically when `images.py` changes. To redraw by hand, run
  `python3 tools/imagegen.py --preview`; the results are in `translation/images/`, and
  `work/image_preview.png` shows before and after. Check that nothing
  is cut off: if a word doesn't fit, use a smaller `size=` or a shorter word.

### 3.5 Opening song: `translation/opening.tsv`

The lyrics of the opening movie, one line per row: start and end time in seconds, the translated line,
and the Japanese after `#`. Change only the third column (adjust the times only if a line appears too
early or late). The build redraws and re-encodes the movie when this file changes, which takes a few
seconds. Keep each line short enough to fit on at most two lines at the bottom of the 400×240 screen.

---

## 4. Letters and alphabets

The game stores story text in Shift-JIS, a Japanese encoding. The tools handle that for you:

| Your language uses | Works? |
|---|---|
| A-Z, digits, punctuation | yes |
| Accented Latin letters: á é í ó ú à è ç ñ ü ö ä ß œ æ å ø ¡ ¿ « » and the rest of Latin-1 | **yes**, the builder maps them through the font automatically |
| Some Latin Extended letters: Š š Ž ž Ł ł Œ œ Ā ā Ē ē Ī ī Ō ō Ū ū Ů ů ě | yes |
| Other Latin Extended letters: ą ę ć ś ź ń ő ű ğ ş ț ă and others | **no glyph** in the font: shown without the accent, and the build prints a warning |
| Russian Cyrillic (А-я, Ё ё), Greek | yes, but the letters are a bit wider than Latin ones |
| Ukrainian і ї є ґ, other Cyrillic extensions | no glyph (warning, fallback) |
| Chinese, Korean, Arabic, Hebrew, Thai, Hindi... | not supported (missing glyphs or right-to-left text) |

Adding missing letters would mean drawing new glyphs into the game font
(`Layout/common.arc` → `font/sample.bcfnt`). That's possible but not covered here.

How the accent support works: for every character Shift-JIS can't encode, `tools/lib/extrachars.py` picks a rare kanji
that your text never uses, writes that kanji into the script, and changes the font so it draws your
letter instead.

---

## 5. Build, test, release

```sh
python3 tools/build.py      # -> build/ ; read build/report.txt for warnings
python3 tools/package.py    # -> dist/luma (3DS) and dist/azahar (emulator)
```

Warnings you might see:
* `choice too long`: shorten that choice to 22 characters
* `name too long`: shorten that name to 9 characters
* `font has no glyph for ...`: see section 4
* `code strings: X/Y placed`: if X < Y, shorten some program strings

Install `dist/` the same way as the English patch (see the README), with the v1.1 update installed.
On Azahar you can run `python3 tools/package.py --install-azahar <Azahar user folder>` to copy it
straight into the emulator.

Before you release, play through at least:
* the start of a new game (dialogue, names, the first choice)
* the backlog (X button) and closing it again
* the save/load screens, Options and Extras
* one battle, the battle info screen (skill descriptions) and the daily activity menu afterwards

Finally:
* Update `translation/VERSION` and the title string (section 3.3).
* Translate `README.md` if you like, and credit the original translation.
* Publish the contents of `dist/` (zipped) as a release. Never publish the game itself.

---

## 6. Engine limits (for reference)

The builder takes care of all of these. They're listed so the warnings make sense:

* A text page holds 3 lines in a 308 px wide box. The original engine only allowed 68 characters per
  page (longer pages crashed it). The patch enlarges its buffers, so the limit is now 200 characters,
  more than 3 lines ever need. The builder splits longer text into pages.
* Choice buffers hold 22 characters. The name plate holds 9 (the patch moves the choice buffer to
  make room).
* The game ignores plain ASCII bytes in scripts, so the builder writes full-width characters, and
  the patched font draws them as normal proportional letters.
* `build/code.ips` also redirects the v1.1 update's files to the patched ones and enlarges a few
  internal buffers (backlog names, text boxes) that were sized for short Japanese text.
