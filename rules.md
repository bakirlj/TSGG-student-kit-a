# Rules: when is a camera picture OK?

The checker looks at one picture from the camera around the dartboard and answers with one code:
`null` (OK) or the problem it found. Every limit below lives in [policy.json](policy.json), so it can be
tuned without changing code. All numbers in the examples are real output of our checker on the
pictures in `frames/` (run `python show.py frames/<name>.png` to see them).

| Rule | Code | In one sentence |
|---|---|---|
| R3 | `dark` | The picture is almost black. |
| R4 | `bright` | The picture is almost white. |
| R2 | `glare` | A bright reflection covers part of the board. |
| R1 | `noisy`, `low_contrast` | The picture is too grainy or too dim to judge (can't judge). |
| R5 | `blocked_view` | Part of the board is hidden; the camera has probably moved. |
| R1 | `blurry`, `borderline` | The board is not sharp (`borderline`: the sharpness is too close to the limit to be sure). |
| R6 | `unreadable` | The picture could not be read at all. |

## General rules (they apply to every rule below)

- **G1. Order: the first problem found wins.** The checks run in the order of the table above. The
  first one that fails becomes `code`. Other problems are still listed in `also_found`, except after
  `dark`, `bright`, `noisy` and `low_contrast`: in such a picture the later checks are meaningless.
  *Example:* `dark-1` is almost black, so it also "looks" blocked (99.97 % dark) and its noise score is
  meaningless; the answer is only `dark`.
- **G2. At the limit is OK.** A picture is only at fault when its number is *beyond* the limit.
  *Example:* with `dark_max_mean` = 25, an average brightness of exactly 25 is OK, 24.9 is `dark`.
- **G3. Only the board counts.** Glare, blur and blocked view are measured inside a fixed oval where the
  board should be (`roi` in policy.json, as fractions of the picture). The oval does **not** follow the
  board: if the camera moves, the board leaves the oval, and that is exactly how a moved camera is found.
  Brightness (R3, R4) is measured on the whole picture.
- **G4. Picture size doesn't matter.** Large pictures are first shrunk to 640 pixels wide (`work_width`),
  so the same limits work for every camera resolution. Small pictures are never enlarged.
- **G5. When in doubt, say so.** If the picture is too grainy or dim to judge (`noisy`, `low_contrast`),
  or its sharpness is too close to the limit to be sure (`borderline`), the checker answers "can't judge"
  instead of guessing OK or fault. Only sharpness has such a grey zone: for the other checks our pictures
  showed no unclear middle ground, so there the limit decides.

---

## R3 `dark`: the picture is almost black

**Rule:** the average brightness of the whole picture is below **25** out of 255 (`dark_max_mean`).

| Example | Average brightness | Answer |
|---|---|---|
| `dark-1` (lights almost off) | 9.2 | `dark` |
| `dark-2` (very dim room) | 18.4 | `dark` |
| `ok-1` (normal) | 61.2 | OK |

**What to do:** check that the camera and the board lights are on and that nothing covers the lens.

## R4 `bright`: the picture is almost white

**Rule:** the average brightness of the whole picture is above **200** out of 255 (`bright_min_mean`).

| Example | Average brightness | Answer |
|---|---|---|
| `bright-1` (overexposed) | 233.7 | `bright` (not glare: the whole picture is white, not one spot) |
| `bright-2` (washed out) | 210.2 | `bright` |

**What to do:** check for strong light shining straight into the camera.

## R2 `glare`: a bright reflection on the board

**Rule:** inside the oval, take the pixels that are almost pure white (**250** or more, `glare_white_level`).
If the **largest connected patch** of them covers more than **4 %** of the oval (`glare_min_blob_share`),
it is glare. We look at the largest patch, not all white pixels together: one solid hotspot hides darts,
while many small white specks (wire, numbers) do not.

The explanation says how big the glare is, so the technician knows how urgent it is: under 7 % a
**small glare spot**, 7–15 % **glare covers a clear part of the board**, over 15 % **large glare, much of
the board can't be read**. The code is `glare` in all three cases. There is no "can't judge" zone for glare.

| Example | Largest white patch | Answer |
|---|---|---|
| `glare-1` (big hotspot in the middle) | 26.7 % of the oval | `glare`, "large" (also found: `blurry`) |
| `glare-5` (medium spot in the centre) | 7.1 % | `glare`, "covers a clear part of the board" |
| `glare-6` (soft glow in the centre) | 6.2 % | `glare`, "small glare spot" |
| `glare-9` (small spot) | 1.8 % | OK: **known limit**, a small spot is allowed |
| `ok-1` (normal) | 0 % | OK |

**What to do:** find the light hitting the board (disco lights, sunlight through a window) and move, dim
or shade it. If it comes and goes, check again at another time of day.

## R1 `noisy` / `low_contrast`: too grainy or too dim to judge

These are **not camera faults**: the picture is too poor to trust the blocked-view and blur checks, so
the checker says it can't judge instead of giving a possibly wrong answer. They come before R5 and the
blur rule because in a dim bar the board's own black segments look like a blocked area, and grain looks
like sharp detail.

**Rule:**
- `noisy`: the grain in the flattest parts of the oval is above **1.3** brightness steps (`blur_max_noise`).
- `low_contrast`: the oval uses less than **70** of the 255 brightness steps (`blur_min_contrast`),
  measured as the gap between its darkest 1 % and brightest 1 %.

| Example | Noise | Contrast | Answer |
|---|---|---|---|
| `noisy-1` (blurry picture with grain) | 2.01 | 117 | `noisy`: grain alone would make it look sharp (240) |
| `noisy-2` (sharp picture with grain) | 1.93 | 205 | `noisy` |
| `low_contrast-1` (blurry, dim bar) | 0.14 | 55 | `low_contrast`: it would also look blocked (5.2 % dark) |
| `ok-15` (a little grain) | 0.86 | 184 | OK |

**What to do:** improve the lighting around the board, then check the picture again. Meanwhile, have a
look at the picture yourself.

## R5 `blocked_view`: part of the board is hidden

**Rule:** inside a smaller oval (80 % of the size, about up to the double ring, `blocked_roi_scale`), take
the almost black pixels (**25** or darker, `blocked_black_level`). If the **largest connected dark patch**
covers more than **1.5 %** of that oval (`blocked_min_dark_share`), part of the board is hidden. This
happens when the camera has been knocked: the cabinet edge or the wood around the board moves into view.
Dark only in the outer number ring is not a fault.

| Example | Largest dark patch | Answer |
|---|---|---|
| `blocked_view-1` (camera moved, lower part of the oval dark) | 14.2 % | `blocked_view` |
| `blocked_view-2` (camera dropped, lower part dark) | 2.3 % | `blocked_view` (also found: `blurry`) |
| `ok-14` (picture shifted 25 % down, dark only in the outer ring) | 0 % | OK |
| `ok-1` (normal) | 0.2 % | OK |

**What to do:** check the camera mount and realign the camera so the whole board is visible.

## R1 `blurry` / `borderline`: the board is not sharp

**Rule:** measure how sharp the edges are inside the oval (wires, numbers), after evening out the
brightness and removing single-pixel grain. A sharp picture scores at least **200** (`blur_min_sharpness`).
A big dark (blocked) area is left out, so a moved camera doesn't make a sharp board look blurry.

**Borderline (grey zone):** a sharpness within **10 %** of the limit, so **180 to 220** (`blur_grey_zone`),
is too close to call: a person could judge either way there. This is on both sides of the limit, so 195
is `borderline`, not `blurry`. Only below 180 is it surely `blurry`, and only above 220 surely sharp.
- If nothing else is wrong, the answer is `borderline`.
- If another rule found a sure fault, that fault is the answer, and the borderline sharpness is added as
  an extra problem in the explanation (not in `also_found`, because it is not a sure fault).
- After `dark`, `bright`, `noisy` or `low_contrast` it is left out, because sharpness can't be trusted there (G1).

| Example | Sharpness | Answer |
|---|---|---|
| `blurry-1` | 117 | `blurry` (clearly blurry) |
| `blurry-3` (sharp picture blurred a little) | 167 | `blurry` (slightly blurry) |
| `glare-4` (glare spot) | 195.5 | `glare`, plus the note that sharpness is borderline |
| `ok-8` (sharp picture blurred very slightly) | 215 | `borderline` |
| `noisy-7` (grainy) | 207 | `noisy` only: sharpness is not judged in a grainy picture |
| `ok-1` (normal) | 968 | OK |

**What to do:**
- `blurry`: clean the lens first. If it is still blurry, refocus the camera and check that it is mounted
  firmly.
- `borderline`: look at the picture. If the wires and numbers are crisp, nothing needs to be done. If
  not, clean the lens and check the focus.

## R6 `unreadable`: the picture could not be read

**Rule:** the file is missing, empty, damaged, not a picture, or the request itself is broken. The
answer has the same shape as every other answer, with the reason in plain words. Nothing is measured.

| Example | Answer and reason |
|---|---|
| `frames/does-not-exist.png` | `unreadable`: the file does not exist |
| `frames/not-a-picture.png` (a text file) | `unreadable`: the file is not a picture, or it is damaged |

**What to do:** check that the camera is sending pictures, then try again.

A missing or misspelled key in policy.json is **not** answered with `unreadable`: that is a setup
mistake, so the checker stops with an error that names the key.
