"""Deciding and explaining: turns the numbers measured in run.py into the answer.

The order of checks and how each value is compared with its limit live in RULES, the texts for
people in MESSAGES and ACTIONS. A value exactly at its limit is OK; a fault is strictly beyond it.
"""

# One row per fault, in the order they are checked: the first fault found becomes "code".
# (code, which measurement, which number in it, limit in policy.json, fault if value is "<" or ">" the limit)
RULES = [
    ("dark",         "exposure", "mean_brightness",    "dark_max_mean",          "<"),
    ("bright",       "exposure", "mean_brightness",    "bright_min_mean",        ">"),
    ("glare",        "glare",    "largest_blob_share", "glare_min_blob_share",   ">"),
    ("blocked_view", "blocked",  "largest_dark_share", "blocked_min_dark_share", ">"),
    # Before blurry: if the picture is too grainy or too dim, the sharpness number can't be trusted
    # (noise looks like sharp detail), so we say that instead of a possibly wrong "OK" or "blurry".
    ("noisy",        "blur",     "noise",              "blur_max_noise",         ">"),
    ("low_contrast", "blur",     "contrast",           "blur_min_contrast",      "<"),
    ("blurry",       "blur",     "sharpness",          "blur_min_sharpness",     "<"),
]

# Text for people: what is wrong (with the number and the limit) and what a technician should do.
MESSAGES = {
    "dark": "The picture is almost black (average brightness {value:.0f}, limit {limit}).",
    "bright": "The picture is almost white (average brightness {value:.0f}, limit {limit}).",
    "glare": "A bright white patch covers {value:.1%} of the board (limit {limit:.1%}).",
    "blocked_view": "A dark area covers {value:.1%} of the scoring area (limit {limit:.1%}). "
                    "The camera has probably moved.",
    "noisy": "The picture is too grainy to judge sharpness (noise {value:.2f}, limit {limit}). "
             "Please take a look at the picture.",
    "low_contrast": "The picture is too dim to judge sharpness (contrast {value:.0f}, needs at least {limit}). "
                    "Please take a look at the picture.",
    "blurry": "The picture is blurry (sharpness {value:.0f}, needs at least {limit:.0f}).",
}
ACTIONS = {
    "dark": "Check that the camera and the board lights are on and that nothing covers the lens.",
    "bright": "Check for strong light shining straight into the camera.",
    "glare": "Find the light hitting the board (disco lights, sunlight through a window) and move, "
             "dim or shade it. If it comes and goes, check again at another time of day.",
    "blocked_view": "Check the camera mount and realign the camera so the whole board is visible.",
    "noisy": "Improve the lighting around the board: in a dim room the camera picture becomes grainy.",
    "low_contrast": "Improve the lighting around the board, then check the picture again.",
    "blurry": "Clean the lens. If it is still blurry, refocus the camera and check that it is mounted firmly.",
}


def evaluate(measurements, policy):
    """Every check with its value, limit and whether it is a fault; plus the faults found, in rule order."""
    checks = {}
    for code, group, number, limit_name, fault_if in RULES:
        value = measurements[group][number]
        limit = policy[limit_name]
        fault = value < limit if fault_if == "<" else value > limit
        checks[code] = {"value": value, "limit": limit, "fault": fault}
    faults = [code for code in checks if checks[code]["fault"]]
    return checks, faults


def build_answer(measurements, policy):
    checks, faults = evaluate(measurements, policy)
    code = faults[0] if faults else None
    # A dark or white picture makes the other checks meaningless (no edges, one big patch),
    # so their results are not reported as extra faults.
    also_found = [] if code in ("dark", "bright") else faults[1:]
    if code:
        message = MESSAGES[code].format(**checks[code])
        action = ACTIONS[code]
    else:
        message = "The picture looks OK."
        action = None
    return {"code": code,
            "args": {"message": message,
                     "action": action,
                     "also_found": also_found,
                     "checks": checks,
                     "measurements": measurements}}  # every number each check measured, under its own name


def unreadable_answer(frame):
    """Answer when the picture can't be read (missing, damaged or not an image).
    Same keys as build_answer, so every reader can rely on one shape; there is nothing to measure."""
    return {"code": "unreadable",
            "args": {"message": f"The picture {frame} could not be read (missing, damaged or not an image).",
                     "action": "Check that the camera is sending pictures, then try again.",
                     "also_found": [],
                     "checks": {},
                     "measurements": {}}}