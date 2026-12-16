# islandays-translation

English fan translation of the Nintendo 3DS game **Island Days** (アイランドデイズ).
It works as a LayeredFS mod for Luma3DS (real hardware) and for Azahar/Citra-based emulators.
The title screen shows `Ver. 1.1 - English Translation vX.Y`, so you can always tell which
version you have installed.

> The old machine translation (v1) is **deprecated**. It's kept only for reference on the
> [`legacy-v1`](https://github.com/Cristonimus/islandays-translation/tree/legacy-v1) branch. Use
> this version instead.
>
> Want to translate the game into another language? See **[docs/TRANSLATING.md](docs/TRANSLATING.md)**.

---

## Translation Status
**Complete (retranslation)**

- All story scripts: prologue, common events, every girl's route, endings, battles and morning scenes (15,791 lines)
- All choices, including the daily activity choices on the map screen
- Menus, save/load/delete prompts, options, Extras (gallery titles, free battle stages, ending list) and staff credits
- Battle HUD, weapon and skill names and descriptions
- All image-based text (title menu, buttons, battle labels, character name tags, and the 17 tutorial screens)

Honorifics (-chan, -kun, -san, senpai) are kept. Character names in the staff credits are English; staff names stay in Japanese.

---

## Requirements
- Island Days (game ID `0004000000120800`), cartridge or digital
- The **v1.1 update** installed (the patch is made for the v1.1 executable)

---

## How to install
Get the files from [releases](https://github.com/Cristonimus/islandays-translation/releases), or build them yourself (see below).

**3DS with Luma3DS**
1. Copy the `luma` folder from `dist/luma/` to the root of your SD card (it merges with your existing `luma` folder).
2. In the Luma3DS configuration menu (hold SELECT while powering on), turn on **Enable game patching**.

**Azahar / Citra-based emulators**
1. Right-click the game, then choose *Open Mods Location* (or open the emulator's user folder).
2. Copy the contents of `dist/azahar/load/mods/0004000000120800/` there, so you get `.../load/mods/0004000000120800/romfs` and `.../exefs/code.ips`.

The mod replaces the files from the v1.1 update, so keep the update installed.

---

## Building from source
You need Python 3 with `pillow` and `numpy`, the Noto Sans CJK (or Noto Sans JP) Bold and Black fonts,
and your own decrypted dumps of the game and its v1.1 update in `game/` (never commit these).
[docs/TRANSLATING.md](docs/TRANSLATING.md) has step-by-step instructions.

```
python3 tools/extract.py    # unpack game/ into work/ (run once)
python3 tools/sheets.py     # Japanese context sheets in work/sheets/ (for translators)
python3 tools/build.py      # build/romfs + build/code.ips, and build/report.txt with warnings
python3 tools/package.py    # dist/luma and dist/azahar
```

The translated menu graphics are drawn by `tools/imagegen.py` from the game's own textures. The build
runs it automatically, so the generated images are not stored in the repository.

Other helpers:
- `tools/sheets.py`: makes context sheets (speaker, choices, line numbers) in `work/sheets/`
- `tools/view.py <sheet> [--todo]`: shows a script with its translation status
- `tools/todo.py [filter]`: translation progress
- `tools/tm.py fill <dir>`: pre-fills exact repeated lines from already translated scripts
- `tools/imagegen.py`: redraws the translated textures from `translation/images.py`

---

## Repository layout
- `translation/script/<folder>/<event>.txt`: English script, one `line<TAB>text` entry per Japanese line
- `translation/names.txt`: speaker names
- `translation/code_strings.tsv`: text stored inside the game executable (menus, map choices, credits, weapons)
- `translation/images.py`: texture translations (rendered into `translation/images/` at build time)
- `translation/VERSION`: translation version shown on the title screen
- `docs/STYLE.md`: style guide and glossary (how characters address each other, terms)
- `docs/TRANSLATING.md`: how to make a translation into another language
- `tools/`: extraction, building and patching tools. `tools/legacy/` holds the old scripts.

---

## Technical notes
- The game drops ASCII text, so English is stored as full-width characters, and the font is patched to draw them as normal proportional letters.
- Text pages are limited to 68 characters (longer pages crash the game), and choices to 22 characters. The builder paginates automatically and warns about long choices.
- `code.ips` loads the v1.1 files from the mod instead of the update data. Without this, emulators show a fatal error at boot when a mod is present. It also moves translated executable strings into free space and enlarges the name and choice buffers.

---

## Contributing
Contributions are welcome: translation fixes, testing on hardware or emulators, and tool improvements.

1. Fork the repository
2. Create a branch for your changes
3. Edit the files in `translation/`, then run `python3 tools/build.py` and check `build/report.txt` for warnings
4. Open a pull request describing what you changed

Keep translations accurate while preserving tone, and follow `docs/STYLE.md`.

---

## Tools Used
- Switch Toolbox: https://github.com/KillzXGaming/Switch-Toolbox
- Custom Python tools in `/tools/`

---

## Special Thanks
- [Leontopodium](https://vndb.org/p23036) -
  Their knowledge and experience were essential for understanding the game’s file formats and limitations.

- wilma -
  Extensive help with smaller tasks and testing.

- @serekkb -
  General idea.
