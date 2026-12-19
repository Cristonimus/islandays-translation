# islandays-translation

English fan translation of the Nintendo 3DS game **Island Days** (アイランドデイズ).
It works as a LayeredFS mod for Luma3DS (real hardware) and for Azahar/Citra-based emulators.
The title screen shows `Ver. 1.1 - ENG MOD vX.Y`, so you can always tell which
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

The opening movie has English subtitles for the theme song.

---

## Restored cut content (optional)
Since v2.2, the patch can put back content the developers cut: deleted lines, unreachable branches, and
scenes that survive only as voice recordings. When you start a **New Game** it asks whether to play the
**Original game** or with the **Restored content**. The choice applies to that playthrough, and its
saves show **"Cut content ON"** in the save and load menus. Saves from older versions play as the original game.

- [docs/CUT_CONTENT_SPOILER_FREE.md](docs/CUT_CONTENT_SPOILER_FREE.md): what kind of content returns and how it was restored, without spoilers.
- [docs/CUT_CONTENT.md](docs/CUT_CONTENT.md): the full research, scene by scene. **Contains major story spoilers.**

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

**As an update CIA (optional, build it yourself)**
`python3 tools/cia.py` (after `tools/build.py`) turns your own decrypted v1.1 update CIA from `game/`
into `dist/cia/IslandDays-EN-<version>-Update.cia`: an update with a higher version that contains the
v1.1 files and the translation, so it needs no LayeredFS.
1. Delete `luma/titles/0004000000120800` from the SD card if you used the LayeredFS version before.
2. Install the CIA with FBI (custom firmware), or with File → Install CIA in Azahar. It replaces the official update.
3. To go back, reinstall the official v1.1 update.

The CIA is decrypted and fake-signed, like any homebrew-built CIA, so it needs custom firmware.

---

## Building from source
You need Python 3 with `pillow` and `numpy`, the Noto Sans CJK (or Noto Sans JP) Bold and Black fonts,
[ffmpeg](https://ffmpeg.org/) built with libass and the Noto Sans font (for the subtitled opening movie),
and your own decrypted dumps of the game and its v1.1 update in `game/` (never commit these).
[docs/TRANSLATING.md](docs/TRANSLATING.md) has step-by-step instructions.

```
python3 tools/extract.py    # unpack game/ into work/ (run once)
python3 tools/sheets.py     # Japanese context sheets in work/sheets/ (for translators)
python3 tools/build.py      # build/romfs + build/code.ips, and build/report.txt with warnings
python3 tools/package.py    # dist/luma and dist/azahar
python3 tools/cia.py        # optional: dist/cia/...-Update.cia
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
- `translation/opening.tsv`: timed lyrics burned into the opening movie as subtitles
- `translation/restore.py` and `translation/restore/`: the restored cut content (patches to existing scripts, and rebuilt events)
- `translation/VERSION`: translation version shown on the title screen
- `docs/STYLE.md`: style guide and glossary (how characters address each other, terms)
- `docs/TRANSLATING.md`: how to make a translation into another language
- `tools/`: extraction, building and patching tools. `tools/legacy/` holds the old scripts.

---

## Technical notes
- The game drops ASCII text, so English is stored as full-width characters, and the font is patched to draw them as normal proportional letters.
- The engine's text buffers were sized for short Japanese pages (68 characters; longer pages crashed the game). `code.ips` enlarges them and moves the dialogue buffer into free memory, so a page can use all three lines of the text box. Choices are limited to 22 characters. The builder paginates automatically and warns about long choices.
- The opening movie (`sound/ID_OP.usm`, MPEG-1 in a CRI USM container) is re-encoded with the lyrics drawn in. Keyframes stay on the original frames, no frame is larger than the original's largest, and the average bitrate (1,100 kbps, about 14% above the original) was chosen by testing on real hardware. The audio is copied untouched. If `work/opening_source.mp4` exists (the official 1280×720 opening video), it's used as the picture source instead of the game's own, already compressed video. Its promo ending is cut and replaced by the game's final white frames.
- The CIA build uses the same patches, minus the LayeredFS redirection. Instead, a hook on the game's file-open function tries `patch:/<path>` (the update's RomFS) before `rom:/<path>` for every file, and the update RomFS is mounted without its 32 KB table cache, which the mod's 598 files don't fit in.
- `code.ips` loads the v1.1 files from the mod instead of the update data. Without this, emulators show a fatal error at boot when a mod is present. It also moves translated executable strings into free space, enlarges the name and choice buffers, and adds the "Cut content ON" line to the save slot box.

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
