# Decisions

What we decided, why, and what we know is still missing. Newest entries are added at the bottom of each
section with a date. Numbers in `policy.json` are the source of truth; this file explains them.

Rule ids used in `cases/*.json`: R1 blur, R2 glare, R3 dark, R4 bright, R5 blocked view.

## How the checker is built

- **2026-11-27: one function per fault, one place that decides.** `check_blur`, `check_glare` and
  `check_exposure` only measure and return numbers. The decision (which `code` to answer) is made once, at
  the bottom of `run.py`. All measured numbers go into `args`, so a wrong answer can be explained from the
  output alone.
- **All limits live in `policy.json`,** not in the code. When we get more real pictures we change numbers,
  not code.
- **2026-11-27: order of checks: dark → bright → glare → blurry → OK.** Whole-picture faults come first:
  a black picture has no edges, so it would also look blurry, and a white picture is one big white patch,
  so it would also look like glare. Glare comes before blur because a white patch also makes the picture
  look soft. Only one code is answered, the first one that matches.
- **2026-12-04: every check measures the same picture, resized once to `work_width` (640 px wide).**
  `to_work_size` in `run.py` shrinks the grayscale picture before any check runs, keeping its proportions
  (`cv2.INTER_AREA`, which averages pixels instead of skipping them). Reasons:
  - one approach for the whole checker: before, only blur resized (inside `check_blur`), while glare,
    blocked view and exposure measured the full picture;
  - thresholds don't depend on camera resolution (our pictures are 3840, 1280 and about 1050 wide);
  - speed: a 4K picture has about 36× more pixels than one 640 wide.
  - **Only shrink, never enlarge.** A picture narrower than 640 is used as it is: enlarging adds no detail,
    it only makes the picture softer, so a sharp small picture could look blurry.
  - **Tested before the change** on all 44 pictures, full size vs 640 wide: no verdict changed. Glare, dark
    and blocked view use shares of the oval and averages, which hardly depend on size. The closest call is
    the real `blocked_view-2`: its dark patch went from 0.0242 to 0.0226, still well above the limit 0.015.
    All 44 cases pass.
  - `check_blur` still resizes to `blur_resize_width` (also 640), which now changes nothing. That resize
    and `blur_resize_width` can be removed when `feature/blur` is merged.
- **2026-12-04: the code is split into three files, one job each.**
  - `checks.py` measures: `to_work_size`, `make_roi` and the `check_*` functions. Numbers only, no decisions.
  - `verdict.py` decides and explains: the order of checks, how each value is compared with its limit,
    and the texts for people.
  - `run.py` only reads the input, loads the picture and writes the answer.

  Each file can be read on its own, the texts can be changed without touching image code, and two people
  can work on measuring and deciding at the same time with fewer merge conflicts. The old `if/elif` chain
  in `run.py` was removed, so the order is defined in one place only.
- **2026-12-04: the order of checks is one list, `RULES` in `verdict.py`:** dark → bright → glare →
  blocked view → blurry. (This extends the order from 2026-11-27 with blocked view, added the same day.)
  Blocked view comes before blur because a dark area has no edges and would also look blurry. To change
  the order, move a row.
- **2026-12-04: a value exactly at its limit is OK; a fault means strictly beyond it.** Before, dark, bright,
  glare and blocked view counted "at the limit" as a fault (`<=`, `>=`) and blur did not (`<`). Now every
  rule uses only `<` or `>`, so there is one rule to explain. Tested before the change on all 44 cases: no
  value sits exactly on a limit, so no verdict changed. The closest is the real `blocked_view-2` for blur:
  sharpness 200.7 against the limit 200.

## The answer: what the checker tells people

- **2026-12-04: the answer explains itself (format approved by our contacts).** `code` stays as it was,
  so the cases didn't change. `args` now holds:
  - `message`: what is wrong in plain words, with the measured number and the limit, e.g. "A bright
    white patch covers 7.1% of the board (limit 4.0%)." For an OK picture: "The picture looks OK."
  - `action`: what a technician should do, based on what support told us (disco lights and sunlight for
    glare, cameras that move over time for blocked view). `null` for an OK picture.
  - `also_found`: other faults that are also true, after the main one in `code`.
  - `checks`: every check with its `value`, `limit` and `fault` (true/false), so "why is this picture
    OK?" can be answered from the answer alone, and the reader sees how close each value is to its limit.
  - `measurements`: every number each check measured, grouped per check, so two checks can never
    overwrite each other's numbers.
- **Why:** the old answer was a flat list of numbers without limits. Support staff could not tell how far
  over the limit a picture was or what to do, and some numbers mislead on their own (an almost black
  picture can show a very high sharpness, because stretching the contrast amplifies noise).
- **2026-12-04: a dark or white picture reports no other faults.** An almost black picture also looks
  blocked (`dark-1` has a dark patch of 99.97 %) and has no edges; an almost white one is one big white
  patch, so it looks like glare. That is one fault, not three, so `also_found` stays empty for `dark` and
  `bright`. The other checks are still listed in `checks`.
- **2026-12-04: a picture that can't be read gives `code: unreadable` instead of a crash.** Missing,
  damaged or not an image: before, an `assert` stopped the program with a Python error, so whoever calls
  the checker got no answer at all, and could not tell "the camera is fine" from "the checker broke".
  `unreadable` is not a camera fault, so it is not in `RULES`. Case `36-unreadable` checks it.
- **2026-12-04: every answer has the same keys,** also `unreadable` (with empty `also_found`, `checks` and
  `measurements`). A program reading the output, like our `show.py` or the company's own system, can rely
  on one shape without special cases. We found this when `show.py` crashed on the first unreadable answer.
- **2026-12-11: bad input gets a plain-words reason, never raw error output.** We tried empty, text,
  cut-off and missing files, a folder, a name with `ø`, and broken requests. Before, a broken request
  gave a Python traceback, OpenCV printed raw `[ WARN ]` lines, and a good picture named `bilde_ø.png`
  was "unreadable" (Windows can't open such paths with `cv2.imread`). Now `checks.read_picture` reads
  the bytes itself and says why it failed ("the file does not exist", "is empty", "is not a picture, or
  it is damaged"), and a broken request also gets an `unreadable` answer. Reading the request as bytes
  also accepts PowerShell's BOM. Same answers on all 53 frames. New case `54-unreadable-2` (a text file
  named `not-a-picture.png`) keeps this guarded in CI; 55/55 cases. We left out a case for the `ø` name:
  it only matters on Windows and CI runs on Linux. **On purpose, a missing
  policy key still crashes:** that is our own setup mistake, and `bb conform` must show it, not hide it.
- **`show.py`** prints answers for people (`python show.py frames/x.png`, or `--full` for the JSON), so
  the same result can be shown once for a program and once for a person.
- **Still to do:** mark values close to their limit; check the texts with the technician; update
  `measure.py` for the new nested answer.

## Region of interest (the oval)

- **2026-11-20: glare is measured only inside a fixed oval around the scoring area.** Support told us the
  installation tool shows an oval and a crosshair over the board, so the board is supposed to be in the
  same place on every camera. Light outside the board (walls, the machine) should not count as glare.
  The oval is given as fractions of the picture in `policy.json` (`roi`: cx 0.515, cy 0.545, rx 0.445,
  ry 0.355), so it works for any resolution. Without `roi` the whole picture is used.
- **Same oval for all cameras** (first approach). A per-camera oval would fit better but needs setup data
  per camera that we don't have.
- **Limitation (2026-11-27):** on the real production screenshots (`frames/new_images/`) the board sits
  differently on some cameras, so the fixed oval fits some boards poorly.

## Glare (R2)

- **2026-11-20: a pixel counts as "white" at 250 or more** (`glare_white_level`). Glare burns the picture
  out to (almost) pure white; 250 leaves a little room under 255 for noise and compression.
- **2026-11-20: first rule: glare if more than 5 % of the oval is white** (`glare_max_bright_share` 0.05,
  the starter's default). This misses one small but strong spot, so we added:
- **2026-11-20: glare if the largest connected white patch is big enough** (`largest_blob_share`, found
  with `cv2.connectedComponentsWithStats`, 8-connectivity). First limit 0.01 of the oval, about the size of
  one or a few darts: a spot that size over the scoring area can already hide where a dart landed, so we
  wanted to catch it (decided on case 09).
- **2026-11-20: synthetic glare pictures.** We had no real glare pictures, so `tools/make_synthetic.py`
  adds a bright spot (and one streak) to real good pictures. Every picture, its source and its exact
  parameters are listed in `frames/synthetic.json`, so anyone can see what is synthetic and make it again.
  glare-5 to glare-9 are harder: one patch of 2–4 %, so only the patch rule catches them.
- **2026-11-27: dropped the 5 % total-white rule; glare is decided only by the largest patch, limit 0.04.**
  On the real camera pictures the board's own white segments are saturated (255). A normal board then
  has 12–20 % white pixels in total, more than some of our glare pictures, so no limit on total white can
  tell them apart. The largest patch still works: a normal board is many separate segments, each at most
  about 2.7 % of the oval, while glare joins segments and the dark parts between them into one patch
  (5 % and more in our glare pictures). 0.04 sits between the two. `bright_share` is still reported in
  `args`.
- **Known limitation:** glare smaller than one white segment is not caught. Case `15-glare-9` (largest
  patch 1.8 %) now expects OK and says why. Telling glare apart by **shape** (a round spot vs a wedge-shaped
  segment) could fix this later; then the case goes back to `glare`.
- **2026-11-27: what support told us.** Glare is not the most common fault, but it happens. Two causes:
  - **disco lights** in some venues point at the board from time to time, so the glare comes and goes;
  - **sunlight through windows.** At installation the sun is not a problem, but its position changes over
    the day and the seasons, so glare can appear months later, at certain hours, in a particular season.
- **Consequences:**
  - Both causes come from the venue, not the camera. The technician's action for glare is to check the
    lighting (move or turn the light, close blinds, angle the machine), not to replace or refocus the camera.
  - A check at installation is not enough; the checker should run regularly.
  - One picture can't tell temporary glare (disco) from recurring glare (sun). That needs results logged
    with time and camera, outside `run.py`. Proposal, not built.
  - Coloured disco light may not reach 250 on the monochrome cameras, so it could be missed. Not tested;
    we have no such pictures yet.

- **2026-11-27: Decision: keep "largest white patch ≥ 0.04 of the oval" and accept missing small glare.**
  We expect no real glare pictures soon, so we chose between three options:

  | Option | Result | Problem |
  |---|---|---|
  | **A. Largest patch ≥ 0.04 (chosen)** | every real normal picture passes, large glare is caught | glare smaller than one board segment is missed |
  | B. Back to 0.01 (about one dart) | catches small spots | every real normal board is "glare": one white segment alone is 0.02–0.03 |
  | C. Add shape or location of the patch | could catch small spots without false alarms | no real glare pictures to tune or test it on |

  Why A:
  1. It is the only option based on real data: the biggest white piece of a normal board is up to 2.7 % of
     the oval, so 0.04 is the smallest limit that does not flag normal boards, with some margin.
  2. A checker that raises an alarm on every machine gets ignored, also for its blur and dark answers.
     Glare is not the most common fault (support), so false alarms on every board cost more than missing
     some small glare.
  3. Some small glare cannot be seen at all: inside a white segment the picture is already 255, so glare
     changes nothing. No rule on one picture can catch that.
  4. Sunlight and disco lights usually light up an area, not a dart-sized dot, and on real cameras glare
     that touches a white segment joins it into one larger patch, which is caught.
  5. C would be tuned only on our own synthetic spots, so it would prove nothing about real glare.

  In practice, 4 % is a bit more than the largest single area of a wedge (a full wedge is about 5 % of the
  board; double and treble pieces are well under 1 %). Colour does not matter: the size of the white patch
  decides, wherever it lies.
  Next step once real glare pictures exist: try C (round spot vs wedge-shaped segment, or white where the
  board should be dark); then `15-glare-9` goes back to `glare`.

## Almost black / almost white: dark (R3) and bright (R4)

- **2026-11-20: measured by the average brightness of the whole picture** (`mean_brightness`, 0 = black,
  255 = white). Dark if ≤ 25 (`dark_max_mean`), bright if ≥ 200 (`bright_min_mean`). Simple and enough for
  the "lamp off / camera covered" and "overexposed" cases.
- **2026-11-20: synthetic dark and bright pictures** made with `cv2.convertScaleAbs` (every pixel ×
  alpha + beta), listed in `frames/synthetic.json`. The first bright pictures only reached a mean of
  166–186. We made them brighter instead of lowering the limit, because a glare picture (glare-3) already
  has a mean of 177 inside the oval: a lower limit would turn glare into "bright".
- **Measured (2026-11-27):** normal pictures 61–124, dark 9–18, bright 210–234, so there is a clear gap on
  both sides of the limits.
- **Limitation (2026-11-27):** two real screenshots (`new_images` 4 and 10) have the lower half of the
  board black. The average over the whole picture still looks normal (≈ 67–70), so this is not caught.
  Proposal: check brightness per region (e.g. halves or a grid of the oval) and flag a large black region.
  First we will ask support what these two pictures show.

## Blocked view

- **2026-11-27: what support told us.** A blocked view happens mostly because the camera moves over time,
  so part of the picture shows the wooden part around the board instead of the board.
- **What our real examples show:** `frames/new_images/blocked_view-1..7` are prototype pictures of
  something *in front of* the camera: hands (2, 3, 4, 7), a dark object (1), a paper note (5), a fully
  covered lens (6). None shows a moved camera, the most common cause.
- **Consequence:** counting black pixels in the oval is not enough. It would catch 1 and 6, but skin and
  paper are bright, and wood is mid-grey with texture, so hands and a moved camera would be missed.
- **2026-11-27: Decision: focus on a moved camera (vibration over time, or a camera put back slightly
  wrong after replacement); leave hands and stickers aside.** Support named movement as the main cause,
  and the hand/sticker pictures were staged on the prototype, not seen in the field. Synthetic "moved"
  pictures will be made from the real production screenshots in `frames/new_images/`, because they show
  what the real cameras and their surroundings look like.
- **2026-11-27: synthetic "moved camera" pictures.** `tools/make_synthetic.py` shifts a real screenshot by
  a known share of its size and fills the strip that comes into view with dark grey (brightness 20 with
  small noise), like the dark area in the two real moved screenshots (14–24). Listed in
  `frames/synthetic.json`. For exploring we made 60 (3 screenshots × 4 directions × 3, 6, 10, 15, 25 %);
  4 of them are cases (see the correction below for their labels).
- **2026-11-27: first idea rejected: grid of cells with "board-like" contrast.** Split the oval into 6 × 6
  cells and count calm cells. It missed most movements up to 15 % (2 of 12 caught), because the number
  ring around the board also has contrast, so the oval still looks "busy" after a move.
- **2026-11-27: Decision: blocked view = the largest connected almost-black patch inside the oval.**
  Same idea as the glare patch, but for dark pixels (`check_blocked`, `largest_dark_share`).
  - A pixel is almost black at brightness ≤ 25 (`blocked_black_level`). At 35 or 45 the black segments of
    the prototype board already form patches of 10–15 %, so the board itself would look blocked.
  - Blocked if the patch is ≥ 3 % of the oval (`blocked_min_dark_share` 0.03). Normal, blurry and glare
    pictures reach at most 0.012; the real moved screenshots are 0.084 and 0.165. 0.03 is more than
    twice the highest normal value and well under both real faults.
  - On the 60 moved pictures: none caught up to 10 %, 10 of 12 at 15 %, 12 of 12 at 25 %
    (the grid caught 2 and 10).
  - Order: after glare and before blur, because a dark area has no edges and would also look blurry.
    A completely black picture is still `dark`, which is checked first.
- **2026-11-27: Correction: what counts as blocked is losing part of the scoring area, not dark in the oval.**
  Looking at the synthetic moved pictures, three of the four we had labelled blocked (left 15 %, up 15 %,
  down 25 %) still show the whole scoring area up to the double ring; the dark strip only reaches the
  number ring at the edge of our oval. No points are scored there, so these are OK pictures. We had
  judged "blocked" by our oval instead of by the scoring area, and also overestimated how early the
  double ring leaves the view.
  - With the same oval, a limit between 0.071 and 0.084 would separate them, but the gap is too small to defend.
  - **New rule:** measure the dark patch only inside a smaller oval, 0.8 × the size of our oval around
    the same centre (`blocked_roi_scale`), which follows the double ring on the real screenshots.
    Blocked if the patch is ≥ 1.5 % of it (`blocked_min_dark_share` 0.015).

    | Pictures | Scoring area lost? | Largest dark patch, 0.8 oval |
    |---|---|---|
    | all normal, blurry, glare pictures | no | ≤ 0.003 |
    | moved up 15 % / down 25 % / left 15 % (`ok-13`, `ok-14`, `ok-12`) | no | 0.000 / 0.000 / 0.009 |
    | real screenshot (`blocked_view-2`) | yes | 0.024 |
    | moved right 25 % (`blocked_view-3`) | yes | 0.073 |
    | real screenshot (`blocked_view-1`) | yes | 0.141 |

    0.015 sits between 0.009 and 0.024 (a factor of about 2.7 apart).
  - Cases: 30–31 real blocked screenshots, 32 synthetic blocked, 33–35 synthetic moved-but-OK. The OK
    ones check that a small move does not raise a false alarm.
- **Limitations:**
  - Only three examples where the scoring area is lost, two of them real. The limit should be checked
    again as soon as we get more real pictures of moved cameras.
  - 0.8 × our oval is an approximation of the double ring; it fits some boards better than others,
    like the oval itself.
  - The rule assumes the area that comes into view is dark, as in the two real examples. Light wood or
    a light wall would not be caught.
  - A small move that keeps the whole board visible may still give wrong scores if the system is
    calibrated to the old board position. One picture can't show that; it needs the position at
    installation. Question for support.
  - Hands and stickers in front of the camera are not handled (see the decision above).

- **2026-12-11: a dim or grainy picture says "can't judge" instead of "blocked view".**
  - **The problem:** two dim pictures (`noisy-3`, `low_contrast-1`, cases 48 and 53) were answered
    `blocked_view`. In a dim bar the board's own black segments fall under `blocked_black_level` (25) and
    join into one large dark patch, which looks exactly like a blocked area.
  - **Rejected: a lower black level.** We measured the largest dark patch at levels 5–25 and at levels
    relative to the picture's brightness. At every level the two dim pictures had a *larger* dark patch
    (0.052–0.053 at 25) than the real `blocked_view-2` (0.023), and from level 20 down `blocked_view-2`
    disappeared completely (0.000). No black level separates them.
  - **Chosen: `noisy` and `low_contrast` now come before `blocked_view` in `RULES`.** The real blocked
    views are far from both limits (noise 0.07–0.43, limit 1.3; contrast 187–243, limit 70), so they are
    still found. All 54 cases pass.
  - **For these codes nothing else is reported** (`NOTHING_ELSE_COUNTS` in `verdict.py`, like `dark` and
    `bright`): no blocked view or blurry in `also_found`, and no borderline remark about sharpness,
    because the picture can't be trusted for those checks.
  - **Trade-off:** a picture that is dim *and* really blocked now says "can't judge" instead of "blocked
    view". In a dim picture a dark patch can't be told apart from the board's own black segments, so
    "can't judge" is the honest answer, and the action (improve the light, check again) leads to the blocked
    view being found on the next picture.
  - **Fragile spot:** `noisy-3` passes with noise 1.37 against the limit 1.3, and contrast 71 against 70.

## Open questions for support

- Real glare pictures from these cameras (disco light and sunlight)?
- Are disco lights coloured or white, and how long does a flash stay on the board?
- How often will the checker run (once at installation, daily, continuously), and are results stored
  with time and camera?
- What do `new_images` 4 and 10 show, and is a black lower half a known fault?
- When a camera moves a little and the board is still fully visible, are the scores already wrong
  (calibration), or only when part of the board leaves the view?
- Is the area around the board always dark on the real machines, or can it be light (wood, wall)?
- Can we get raw camera frames instead of screenshots (original resolution, no crosshair overlay)?
