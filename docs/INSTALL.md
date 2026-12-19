# Installing the translation

You need Island Days (cartridge or digital) with the **v1.1 update** installed.
Download the zip for your system from [releases](https://github.com/Cristonimus/islandays-translation/releases).

- [On a 3DS](#on-a-3ds)
- [On an emulator (Azahar)](#on-an-emulator-azahar)
- [Updating from an older version](#updating-from-an-older-version)
- [Copying over FTP (FileZilla)](#copying-over-ftp-filezilla)
- [Troubleshooting](#troubleshooting)
- [As an update CIA (advanced)](#as-an-update-cia-advanced)

---

## On a 3DS

1. Your 3DS needs the custom firmware [Luma3DS](https://github.com/LumaTeam/Luma3DS) with
   [game patching enabled](https://gist.github.com/PixelSergey/5dbb4a9b90d290736353fa58e4fcbb42#enabling-luma-layeredfs-game-patching)
   (hold SELECT while powering on and turn on **Enable game patching**).
2. Extract `IslandDays-EN-<version>-3DS-Luma.zip` to the root of your SD card. It contains a `luma`
   folder that merges with the one already there.
3. Start the game normally.

The easiest way is to put the SD card in your computer. If you copy the files over FTP instead, read
[Copying over FTP](#copying-over-ftp-filezilla) first, or the game will crash.

## On an emulator (Azahar)

1. Install the game's v1.1 update in the emulator (File → Install CIA...), if you haven't already.
2. In the game list, right-click Island Days and choose **Open → Mods Location**. A folder named
   `0004000000120800` opens.

   <img width="458" height="252" alt="Open → Mods Location in Azahar" src="https://github.com/user-attachments/assets/56495acf-e0f3-43ee-aa09-2ccc87544881" />

3. Open `IslandDays-EN-<version>-Azahar.zip` and go into `load/mods/0004000000120800/`.
4. Copy the `romfs` and `exefs` folders from there into the folder from step 2.
5. Start the game normally.

## Updating from an older version

Delete the old files first, then install the new version as above. Your saves are not affected.

- **3DS:** delete `luma/titles/0004000000120800` from the SD card.
- **Emulator:** delete the `romfs` and `exefs` folders in the mods folder.

## Copying over FTP (FileZilla)

If you send the files with FTP (for example with [ftpd](https://github.com/mtheall/ftpd) on the 3DS),
the transfer must be set to **binary**. Otherwise the FTP client changes the line endings of the
game's `.txt` script files and the game crashes. In FileZilla:

1. Go to Edit → Settings → Transfers → FTP: File Types (on macOS: FileZilla → Settings).
2. Set **Default transfer type** to **Binary**.
3. Untick **Treat files without extension as ASCII file**.
4. Untick **Treat dotfiles as ASCII files**.
5. Click OK.
6. In the menu bar, check that Transfer → Transfer type is set to **Binary**, not Auto.

If you already copied the files over FTP and the game crashes, delete `luma/titles/0004000000120800`
from the SD card and copy them again with these settings.

## Troubleshooting

- **The game is still in Japanese (3DS):** check that game patching is enabled in the Luma3DS menu, and
  that the files ended up in `luma/titles/0004000000120800/` (not one folder deeper).
- **The game is still in Japanese (emulator):** the `romfs` and `exefs` folders must sit directly inside
  `0004000000120800`, not one level deeper.
- **The game crashes on a 3DS:** if you used FTP, see [above](#copying-over-ftp-filezilla). Also check that
  the v1.1 update is installed.

## As an update CIA (advanced)

Instead of Luma's game patching, you can build the translation into an update CIA from your own game
dumps (see [Building from source](../README.md#building-from-source)): `python3 tools/cia.py` after
`tools/build.py` makes `dist/cia/IslandDays-EN-<version>-Update.cia`. It replaces the official v1.1
update and contains everything from it, so you don't need to install v1.1 first.

1. Delete `luma/titles/0004000000120800` from the SD card if you used the zip version before.
2. Install the CIA with FBI, or with File → Install CIA in Azahar.
3. To go back, delete the update in FBI, then install the official v1.1 update again.

The CIA is decrypted and fake-signed, like any homebrew CIA, so it needs custom firmware.
