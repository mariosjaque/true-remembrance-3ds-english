# How it works

| Step | Does |
|---|---|
| `steps/ctr.py` | reads the decrypted dump |
| `steps/sources.py` | opens the NSIS installer, the XP3 archives and the patch zip |
| `steps/kag.py` | PC scripts (KAG) -> pages of (speaker, paragraph) |
| `steps/story.py` | pairs the pages, wraps the text, rebuilds the 3DS scripts |
| `steps/font.py` | draws the letters into the game's fonts and measures them |
| `steps/program.py`, `hooks.json` | program changes, menu and system messages -> `code.ips` |
| `steps/archive.py`, `pictures.py` | the picture archive and the pictures with text |

## Files of the game

- **Compression** (`steps/lz.py`): an escape byte, then distance and length. Distances from the escape value up are stored plus one.
  A copy must not be longer than its distance: the console copies in blocks and would leave old memory in the result.
- **`data/NAME.bin`**: Shift-JIS letters mixed with one-byte commands (`LEN` in `story.py` has their sizes). `14` waits for a click, `0a` is a
  new row, `0c` clears the text, `12` shows a picture, `ff` is furigana, `1f` ends the chapter.
- **`NAMEIndex.bin`**: 16-bit offsets of all pages. The program only compares the low 16 bits, so scripts may grow past 64 KB as long as no
  two pages of a script share them.
- **`NAMELog.bin`**: a count and 332 bytes per page: the pictures and sounds there, for the backlog and for loading. The program finds a record
  by counting pages, so there must be exactly one per page shown.
- **`data/imageArcive.arc`**: 128 bytes, a count, then name (64), size and a compressed ETC1A4 texture each.

## Pairing the pages

insani's script follows the original closely, so a dynamic programming alignment over the speakers, text lengths, clicks and `?`/`!` is enough.
Where the English has more pages, pages are added with the state of the page after them. Commands inside a page stay at the same click.

insani's font shows italics where Japanese letters would be: U+3041... stands for the italic characters from 0x20 on. `kag.py` turns that back
into marks, and `font.py` puts italic letters over katakana, which the English text does not need.

## Program changes

The source is `tools/hooks.s.txt`. `tools/assemble.py` (needs `keystone-engine`) turns it into `steps/hooks.json`.

- Letters use their own widths instead of a 7.5 pixel grid. The routine had room for 36 letters per row and wrote over its own variables after that.
- The mask that uncovers the text and the "next" mark follow those widths.
- Two plain letters appear per step.
- No automatic row break after 36 columns, and no carrying a speaker's name over to the next page.
- A page counted as new only if its first 18 bytes differed from the page before. `<Blackiris>` alone uses most of that, so the first 120 bytes
  are compared now. Otherwise the backlog and the saves would drift.

Luma3DS writes its own LayeredFS routine into the free space right after the game's code, after applying `code.ips`. The hooks therefore sit at the
end of that page and the letter widths at the end of the read-only data.

## Videos

`steps/video/` works on the decoded frames: `opening.py` replaces the subtitle in the logo and the song's name, `ending.py` the narration, the
subtitle and the staff roll. Backgrounds come from frames without text just before and after. The English narration exists only as a picture in the
July Society's video, so its letters are lifted from there. Fades follow the Japanese letters.

`splice.py` encodes only the stretches between key frames that changed, and keeps all other picture packets and all sound as they are. The
quality drops step by step until no 1, 5, 30 or 90 frames in a row need more data than the busiest ones in the original videos.

`moflex.py` writes the container: 4096-byte blocks, a segment for each key frame, and another 90 frames after the last one if there was no key
frame, dated 3 seconds after it. Rebuilding the original videos gives the same bytes, and `splice.py` checks that each time.
