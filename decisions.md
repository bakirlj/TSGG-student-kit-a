# Summary of decisions (2026-12-11)

## Glare and blocked view

- **Glare** = the largest connected white patch (pixels ≥ 250) covers more than 4 % of the oval. A
  total-white rule failed because a normal board's own white segments are 12–20 % white. Accepted: glare
  smaller than one board segment is missed (`glare-9` expects OK). The text says how big the glare is
  (small spot / clear part / large). Rejected: a "can't judge" zone above 4 %, because patch size
  doesn't show how soft the glare is: it would mark the clear, burned-out `glare-8` as unsure.
- **Blocked view** = the largest almost-black patch (pixels ≤ 25) covers more than 1.5 % of a smaller oval
  (0.8×, about the double ring). Built for the main real cause, a moved camera. Hands and stickers are left aside.
- **Dark / bright** = average brightness below 25 / above 200.
- **Dim or grainy pictures say "can't judge" instead of a false "blocked view".** Trade-off: a really
  blocked camera in a dim bar also gets "can't judge"; a person then looks at it anyway.

## Blur

- **Measure:** Laplacian variance (how strong the edges are) inside the shared oval, on a 640-wide
  grayscale picture. Before measuring: contrast stretch (1st–99th percentile), so a dim board is not
  called blurry, and a 3×3 median filter, so noise doesn't look like sharpness.
- **Threshold 200,** chosen by eye: we labelled the pictures ourselves and put the limit in the gap
  (lowest OK 215, highest blurry 167).
- **Grey zone ±10 % (180–220) → "borderline":** a close call is shown to a person, not guessed. 
- **Safeguards:** the blocked area is left out of the measurement; a picture that is too noisy (> 1.3)
  or too low in contrast (< 70) answers "can't judge", because its sharpness can't be trusted.
- **Rejected:** a grid of cells (the oval is simpler and fits the board); measuring at half size
  (resists noise, but misses slight blur).
- **Limits:** tuned on few real pictures, most blurry ones made with Gaussian blur; glare can lower
  the sharpness score.

## Whole project

- **Change request: "as little human interaction as possible: put pictures in, get what is wrong and why."**
  - *Our wish:* a full app, or fully automatic checks on the machines.
  - *What we did:* drag and drop onto `check.bat`, which opens an HTML report with the verdict, the
    reason, the numbers and what to do.
  - *Compromise:* running it automatically needs the company's system (Game Core), which is outside our scope.
- **Three outcomes instead of two:** OK, fault, or "can't judge, please have a look" (borderline, noisy,
  low contrast). An honest "not sure" is better than a confident wrong answer.
- **One fixed oval where the board should be:** it does not follow the board, so a moved camera shows up.
  Every picture is first shrunk to 640 px wide, so the limits don't depend on camera resolution.
- **At the limit = OK:** a fault only when a value is beyond its limit, the same for every check.
  Only blur has a grey zone, which comes first: a sharpness of exactly 200 is "borderline".
- **One fault in `code`, the rest in `also_found`;** a sure fault beats a close call. After dark, bright,
  noisy or low contrast nothing else is reported, because the other checks can't be trusted then.
- **Bad input:** a missing or damaged picture answers "unreadable" with the reason, never a crash. 
- **Same setup everywhere:** exact versions (numpy 2.5.5, OpenCV 4.11, Python 3.12–3.15), so everyone
  gets the same numbers as CI.
- **Compromises we accept:**
  - one oval for all cameras;
  - one picture per check (no history);
  - many synthetic test pictures, because real faulty pictures were rare;
  - thresholds set by our own eye on a small set, because we don't know the real system's logic and thresholds.
- **Next steps:** more real pictures to re-check the thresholds, an oval or reference picture per camera,
  glare detection by shape, and checking several frames over time.
