#!/usr/bin/env python3
"""Camera checker: reads {"input": ..., "policy": ...} on stdin and writes one JSON answer on stdout.
checks.py measures, verdict.py decides and explains; this file only reads the input and writes the answer."""
import json
import sys

from checks import read_picture, to_work_size, check_blur, check_glare, check_exposure, check_blocked
from verdict import build_answer, unreadable_answer

# A broken request (not JSON, no "input"/"frame") gets the normal answer format, not a Python traceback.
# A missing policy key still crashes on purpose: that is our own setup error and bb conform must show it.
try:
    # Read bytes, not text: json then detects UTF-8 itself (so a name like "bilde_ø.png" survives on Windows)
    # and also accepts the BOM that PowerShell adds when you pipe into python.
    request = json.loads(sys.stdin.buffer.read())
    frame, policy = request["input"]["frame"], request["policy"]
    if not isinstance(frame, str):
        raise TypeError("frame must be a path")
except (ValueError, KeyError, TypeError):
    json.dump(unreadable_answer(None, "the request was not in the expected format"), sys.stdout)
    sys.exit(0)

# frame is a path such as "frames/blurry-1.png", relative to the root of your repo.
gray, reason = read_picture(frame)
if gray is None:
    # Missing, empty, damaged or not an image: answer in the normal format instead of crashing
    json.dump(unreadable_answer(frame, reason), sys.stdout)
    sys.exit(0)

gray = to_work_size(gray, policy)
measurements = {"blur": check_blur(gray, policy),
                "glare": check_glare(gray, policy),
                "exposure": check_exposure(gray, policy),
                "blocked": check_blocked(gray, policy)}

json.dump(build_answer(measurements, policy), sys.stdout)
