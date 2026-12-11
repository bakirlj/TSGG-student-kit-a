"""Deciding and explaining: turns the numbers measured in run.py into the answer.

The order of checks and how each value is compared with its limit live in RULES, the texts for
people in PROBLEMS. A value exactly at its limit is OK; a fault is strictly beyond it.
A check can have a grey zone (GREY_ZONES): close to its limit, on either side, the answer is
"borderline" instead of a sure OK or fault, because a human could judge either way there.
"""

# One row per fault, in the order they are checked: the first fault found becomes "code".
# (code, which measurement, which number in it, limit in policy.json, fault if value is "<" or ">" the limit)
RULES = [
    ("dark",         "exposure", "mean_brightness",    "dark_max_mean",          "<"),
    ("bright",       "exposure", "mean_brightness",    "bright_min_mean",        ">"),
    ("glare",        "glare",    "largest_blob_share", "glare_min_blob_share",   ">"),
    # Can't judge: before blocked view and blurry, because a grainy or dim picture can't be trusted
    # for either. In a dim bar the board's own black segments fall under blocked_black_level and look
    # like a blocked area, and grain looks like sharp detail. So we say "can't judge" instead of a
    # possibly wrong answer.
    ("noisy",        "blur",     "noise",              "blur_max_noise",         ">"),
    ("low_contrast", "blur",     "contrast",           "blur_min_contrast",      "<"),
    ("blocked_view", "blocked",  "largest_dark_share", "blocked_min_dark_share", ">"),
    ("blurry",       "blur",     "sharpness",          "blur_min_sharpness",     "<"),
]

# Answers that make the later checks meaningless, so those are not reported as extra problems:
# an almost black or white picture has no edges / is one big patch, and a grainy or dim picture
# can't be judged for blocked view or blur.
NOTHING_ELSE_COUNTS = ("dark", "bright", "noisy", "low_contrast")

# Grey zone per check, as a share of its limit (policy key). 0.10 with limit 200 = 180 to 220.
# Only blur has one now: for the other checks the data showed no real grey zone (see DECISIONS).
GREY_ZONES = {"blurry": "blur_grey_zone"}

# Short phrase per problem, used to sum up several problems in one sentence.
PHRASES = {
    "dark": "the picture is almost black",
    "bright": "the picture is almost white",
    "glare": "there is a bright reflection on the board",
    "blocked_view": "part of the board is hidden",
    "noisy": "the picture is too grainy to judge sharpness",
    "low_contrast": "the picture is too dim to judge sharpness",
    "blurry": "the picture is blurry",
    "borderline": "the sharpness is too close to the limit to be sure",
}

# Title, explanation and what to do, per problem. {value}, {limit} and {pct} (value as % of the
# limit) are filled in; {how} is a word for how bad it is (see severity()).
PROBLEMS = {
    "dark": ("Too dark",
             "The picture is almost black: average brightness {value:.0f} out of 255, it should be above {limit}.",
             "Check that the camera and the board lights are on and that nothing covers the lens."),
    "bright": ("Too bright",
               "The picture is almost white: average brightness {value:.0f} out of 255, it should be below {limit}.",
               "Check for strong light shining straight into the camera."),
    "glare": ("Glare",
              "{how}: a bright reflection covers {value:.1%} of the board (we allow up to {limit:.1%}). "
              "Darts landing in that spot may not be seen.",
              "Find the light hitting the board (disco lights, sunlight through a window) and move, dim or "
              "shade it. If it comes and goes, check again at another time of day."),
    "blocked_view": ("Blocked view",
                     "Part of the board is hidden: a dark area covers {value:.1%} of the scoring area "
                     "(we allow up to {limit:.1%}). The camera has probably been knocked or has moved.",
                     "Check the camera mount and realign the camera so the whole board is visible."),
    "noisy": ("Can't judge: grainy",
              "The picture is so grainy that we can't tell whether it is sharp: grain looks like sharp detail "
              "to the checker (noise {value:.1f}, we allow up to {limit}). Please have a look at the picture yourself.",
              "Improve the lighting around the board: in a dim room the camera picture becomes grainy."),
    "low_contrast": ("Can't judge: too dim",
                     "The picture is so dim and flat that we can't judge its sharpness "
                     "(contrast {value:.0f}, it should be at least {limit}). Please have a look at the picture yourself.",
                     "Improve the lighting around the board, then check the picture again."),
    "blurry": ("Blurry",
               "The board looks {how}. Its sharpness score is {value:.0f}, while a sharp picture scores at "
               "least {limit:.0f} (this picture reaches {pct:.0f}% of that).",
               "Clean the lens first. If it is still blurry, refocus the camera and check that it is mounted firmly."),
    "borderline": ("Can't judge: borderline",
                   "The sharpness score ({value:.0f}) is very close to the limit ({limit:.0f}). The picture may "
                   "well be fine, but it is too close to call automatically.",
                   "Have a look at the picture: if the wires and numbers are crisp, nothing needs to be done. "
                   "If not, clean the lens and check the focus."),
}


def glare_size(value):
    """Words for how big the glare is, so the technician knows how urgent it is. The code stays "glare":
    we chose words, not a grey zone, because what makes glare unclear is how soft it is, and patch size
    doesn't measure that (see decisions.md, 2026-12-11). Shares of the oval: under 7 % is a spot about the
    size of one wedge, over 15 % covers several wedges."""
    if value < 0.07:
        return "Small glare spot"
    if value < 0.15:
        return "Glare covers a clear part of the board"
    return "Large glare, much of the board can't be read"


def severity(value, limit):
    """A word for how far below the limit the sharpness is."""
    share = value / limit if limit else 0
    if share < 0.25:
        return "very blurry, badly out of focus"
    if share < 0.6:
        return "clearly blurry"
    return "slightly blurry"


def evaluate(measurements, policy):
    """Every check with its value, limit and status ("ok", "close" or "fault");
    plus the sure faults and the close calls, both in rule order."""
    checks = {}
    for code, group, number, limit_name, fault_if in RULES:
        value = measurements[group][number]
        limit = policy[limit_name]
        beyond = value < limit if fault_if == "<" else value > limit
        zone = policy.get(GREY_ZONES.get(code), 0) * abs(limit)
        status = "close" if abs(value - limit) <= zone else ("fault" if beyond else "ok")
        checks[code] = {"value": value, "limit": limit, "status": status, "fault": status == "fault"}
    faults = [code for code in checks if checks[code]["status"] == "fault"]
    close = [code for code in checks if checks[code]["status"] == "close"]
    return checks, faults, close


def explain(code, check):
    """One problem as {code, title, text, action} for people."""
    title, text, action = PROBLEMS[code]
    pct = 100 * check["value"] / check["limit"] if check["limit"] else 0
    how = glare_size(check["value"]) if code == "glare" else severity(check["value"], check["limit"])
    return {"code": code, "title": title, "text": text.format(pct=pct, how=how, **check), "action": action}


def summary(codes):
    """One sentence that names every problem: 'Two problems: X, and Y.'"""
    phrases = [PHRASES[c] for c in codes]
    if len(phrases) == 1:
        return phrases[0][0].upper() + phrases[0][1:] + "."
    words = {2: "Two", 3: "Three", 4: "Four"}.get(len(phrases), str(len(phrases)))
    return f"{words} problems: " + ", ".join(phrases[:-1]) + ", and " + phrases[-1] + "."


def build_answer(measurements, policy):
    checks, faults, close = evaluate(measurements, policy)
    # A sure fault always wins over a close call; a close call only decides when nothing is surely wrong.
    if faults:
        code = faults[0]
    elif close:
        code = "borderline"
    else:
        code = None
    also_found = [] if code in NOTHING_ELSE_COUNTS else [f for f in faults if f != code]

    if code is None:
        problems = []
        short = "The picture looks OK."
        message = short + " Every check is well within its limit."
    else:
        listed = [code] + also_found
        problems = [explain("borderline" if c == "borderline" else c,
                            checks["blurry"] if c == "borderline" else checks[c]) for c in listed]
        # A close call next to a sure fault is still worth mentioning.
        if code != "borderline" and code not in NOTHING_ELSE_COUNTS and "blurry" in close:
            problems.append(explain("borderline", checks["blurry"]))
            listed.append("borderline")
        short = summary(listed)
        message = short + " " + " ".join(p["text"] for p in problems)
    return {"code": code,
            "args": {"summary": short,      # one sentence naming every problem
                     "message": message,    # the summary plus every explanation, as one text
                     "action": " ".join(p["action"] for p in problems) or None,
                     "problems": problems,  # one entry per problem: code, title, text, action
                     "action": " ".join(p["action"] for p in problems) or None,
                     "problems": problems,
                     "also_found": also_found,
                     "close_calls": close,
                     "checks": checks,
                     "measurements": measurements}}  # every number each check measured, under its own name


def unreadable_answer(frame, reason="missing, damaged or not an image"):
    """Answer when the picture can't be read; reason says why in plain words (see checks.read_picture).
    Same keys as build_answer, so every reader can rely on one shape; there is nothing to measure."""
    text = f"The picture {frame} could not be read: {reason}." if frame else f"No picture could be checked: {reason}."
    action = "Check that the camera is sending pictures, then try again."
    return {"code": "unreadable",
            "args": {"summary": "The picture could not be read.",
                     "message": text,
                     "action": action,
                     "problems": [{"code": "unreadable", "title": "Could not check", "text": text, "action": action}],
                     "also_found": [],
                     "close_calls": [],
                     "checks": {},
                     "measurements": {}}}
