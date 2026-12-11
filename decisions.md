# Summary of decisions (2026-12-11)

## Glare and blocked view

- **Glare** = the largest connected white patch (≥ 250) covers ≥ 4 % of the oval. A total-white rule
  failed because a normal board's own white segments are 12–20 % white. Accepted: glare smaller than
  one board segment is missed (`glare-9` expects OK).
- **Blocked view** = the largest almost-black patch (≤ 25) covers ≥ 1.5 % of a smaller oval (0.8×,
  about the double ring). Built for the main real cause, a moved camera. Hands and stickers are left aside.
- **Dark / bright** = average brightness ≤ 25 / ≥ 200. These report no other faults.
- Dim or grainy pictures say "can't judge" instead of a false "blocked view".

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
    reason, the numbers and what to do. `run.py` (JSON in, JSON out) is the interface for full automation.
  - *Compromise:* running it automatically needs the company's system (Game Core), which is outside our scope.
- **Three outcomes instead of two:** OK, fault, or "can't judge, please have a look" (borderline, noisy,
  low contrast). An honest "not sure" is better than a confident wrong answer.
- **One fault in `code`, the rest in `also_found`;** a sure fault beats a close call.
- **Same setup everywhere:** exact versions (numpy 2.5.5, OpenCV 4.11, Python 3.12–3.15)
- **Compromises we accept:**
  - one oval for all cameras;
  - one picture per check (no history);
  - many synthetic test pictures, because real faulty pictures were rare;
  - thresholds set by our own eye on a small set, because we don't know the real systems logic and thresholds.
- **Next steps:** more real pictures to re-check the thresholds, an oval or reference picture per camera,
  glare detection by shape, and checking several frames over time.
