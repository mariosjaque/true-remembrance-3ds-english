# True Remembrance: English for the 3DS version

Builds an English patch for the Japan-only Nintendo 3DS game **True Remembrance ~Kioku no Kakera~** (Fragments of Memory), using the
English text of the PC versions and **your own copies** of everything. The result is a `luma` folder for Luma3DS.

**This repository contains no text, images, sound, video or code from the game or from the translations.**

- Story: insani's official English version (Seung Park, Edward Keyes)
- Bonus story *Capriccio* and staff comments: The July Society's "Fragments of Memory" patch
- Last narration, in the ending video: The July Society's English video
- Menus, system messages and staff roll, which exist only on the 3DS: translated for this project

## What you need

- Python 3.10 or newer
- A **decrypted** dump of the 3DS version (`.cia`, `.3ds`/`.cci` or `.cxi`), title ID `0004000000052E00`
- insani's English PC version: the installer, or the installed `true.exe`
- The July Society's patch, `true_3ds_patch_v0-9b.zip` (or a `patch.xp3` from it)

For the opening and ending videos, also [FFmpeg](https://ffmpeg.org/) on the PATH and the command-line version of
[MoflexTool](https://github.com/koori0831/MoflexTool/releases).

### Making the dump

1. Start [GodMode9](https://github.com/d0k3/GodMode9) (usually: hold **START** while turning the console on).
2. Press **HOME**, choose **Title manager**, then **[A:] SD CARD**, pick the title ID above, **Manage Title...** and **Build CIA (standard)**.
3. Go to **[0:] SDCARD** > **gm9** > **out**, press **A** on the new `.cia`, choose **CIA image options...** and the **Decrypt** option.
4. Copy the `.cia` to the PC.

The converter does no decryption and asks for no keys.

## Use

```
pip install -r requirements.txt

python trconv.py --dump true.cia --pc "TrueRemembranceSetup[insani].exe" --patch true_3ds_patch_v0-9b.zip
```

It takes under a minute. With the videos (10 to 30 minutes, about 4 GB of scratch space) add `--moflex "C:\tools\moflex.exe"`.

The files appear in `output/luma/titles/0004000000052E00/`.

## Install on the console

1. Delete any older `luma/titles/0004000000052E00` folder from the SD card.
2. Copy the `luma` folder to the root of the SD card.
3. Hold **SELECT** while turning the console on and enable **Enable game patching**.
4. Start a new game. Saves made in Japanese do not line up with the new pages.

To go back to Japanese, delete that folder.

## Controls

| | Reading | Log | Auto mode | Menu |
|---|---|---|---|---|
| **A** | next page | | | choose |
| **B** | skip | close | stop | |
| **D-Pad left / right** | log / next page | older / newer page | page speed | move |
| **R** | Auto on | | Auto off | |
| **START** | menu | | | close |

From the game's own manual, which is only in Japanese. Touching the bottom screen also works: tap for the next page, the round emblem for the menu.

## Known gaps

- Without `--moflex` the opening and ending videos stay Japanese, including the last lines of narration.
- Nobody published the English spelling of some names in the staff roll. Those are a best guess.
- The game's name in the HOME Menu and its manual stay Japanese. Luma3DS cannot replace those.
- One menu keeps the word "Omake" (extras).
- Some chapter names are shortened on the save slots.

How it works: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Legal

Unofficial and non-commercial. Not affiliated with or endorsed by Shiba Satomi, Arc System Works, insani, The July Society or Nintendo.
The game and its translations belong to their owners. Do not share the converter's output or your dumps: they contain their data.

The code is under the [MIT License](LICENSE). Source Sans 3 and Libre Baskerville in `fonts/` are under the SIL Open Font License 1.1.
