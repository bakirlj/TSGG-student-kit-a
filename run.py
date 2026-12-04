#!/usr/bin/env python3
"""Camera checker: reads {"input": ..., "policy": ...} on stdin and writes one JSON answer on stdout.
checks.py measures, verdict.py decides and explains; this file only reads the input and writes the answer."""
import json
import sys

import cv2

from checks import to_work_size, check_blur, check_glare, check_exposure, check_blocked
from verdict import build_answer, unreadable_answer

request = json.load(sys.stdin)
data, policy = request["input"], request["policy"]

# data["frame"] is a path such as "frames/blurry-1.png", relative to the root of your repo.
img = cv2.imread(data["frame"])
if img is None:
    # Missing, damaged or not an image: answer in the normal format instead of crashing
    json.dump(unreadable_answer(data["frame"]), sys.stdout)
    sys.exit(0)

gray = to_work_size(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), policy)
measurements = {"blur": check_blur(gray, policy),
                "glare": check_glare(gray, policy),
                "exposure": check_exposure(gray, policy),
                "blocked": check_blocked(gray, policy)}

json.dump(build_answer(measurements, policy), sys.stdout)
