#!/usr/bin/env python3
"""Camera checker: reads {"input": ..., "policy": ...} on stdin and writes one JSON answer on stdout.
Each check_* function only measures and returns numbers; the decision is made once, at the bottom."""
import json
import sys

import cv2
import numpy as np


def make_roi(h, w, policy, scale=1.0):
    """Region of interest: the oval around the scoring area, as fractions of the picture (policy "roi").
    Returns a True/False grid of size h x w: True inside the oval. Shared by every check,
    so they all look at the same part of the board. Without "roi" in the policy, the whole picture is used.
    scale < 1 makes the same oval smaller around the same centre (0.8 = about the double ring)."""
    roi_cfg = policy.get("roi")
    if not roi_cfg:
        return np.ones((h, w), bool)
    roi = np.zeros((h, w), np.uint8)
    center = (round(roi_cfg["cx"] * w), round(roi_cfg["cy"] * h))
    axes = (round(roi_cfg["rx"] * scale * w), round(roi_cfg["ry"] * scale * h))
    cv2.ellipse(roi, center, axes, 0, 0, 360, 1, -1)
    return roi.astype(bool)


def check_blur(gray, policy):
    # gray is already shrunk to work_width (640) by to_work_size, so every camera is measured
    # on the same scale. No resizing here.
    h, w = gray.shape # Gives us the current height and width

    # Oval mask around the scoring area (same oval as the other checks)
    inside = make_roi(h, w, policy) #True inside oval, false otherwise

    # Leave out a dark blocked area (e.g. wood/cabinet after the camera moved a bit). It is flat,
    # has no edges, and would pull the average sharpness down although the board itself is sharp.
    # Only the largest dark patch is removed, and only if it is a real area (>= 0.5 % of the oval),
    # so the board's own black segments still count. Its border is removed too (dilate), because
    # the edge between board and dark area is not about focus.
    dark = ((gray <= policy["blocked_black_level"]) & inside).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(dark, connectivity=8)
    if n > 1:
        biggest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        if stats[biggest, cv2.CC_STAT_AREA] >= 0.005 * inside.sum():
            blocked_area = cv2.dilate((labels == biggest).astype(np.uint8), np.ones((7, 7), np.uint8))
            visible = inside & (blocked_area == 0)
            if visible.sum() > 0.2 * inside.sum():   # keep the whole oval if almost nothing is left
                inside = visible

    # the brightness that 1% of the pixels are darker than, and
    # the brightness that 99% are darker than
    lo, hi = np.percentile(gray[inside], [1, 99])
    stretched = (gray.astype(np.float64) - lo) * (255.0 / max(hi - lo, 1))
    stretched = np.clip(stretched, 0, 255)

    # Median 3x3: replaces each pixel by the middle value of its 3x3 neighbourhood. That removes
    # single noisy pixels (grain from a dim bar) but keeps real edges, so noise can't fake sharpness.
    denoised = cv2.medianBlur(stretched.astype(np.uint8), 3).astype(np.float64)

    lap = cv2.Laplacian(denoised, cv2.CV_64F)
    sharpness = float(lap[inside].var())

    # We compute the Laplacian on the whole picture then cut out the oval
    # Reason being if we cut and then measure, the cut would be super
    # sharp between the edge and the cut. So it would give false information

    # Can we trust the sharpness number? Heavy noise can still get through the median filter,
    # and low contrast makes it worse, because the stretch above amplifies the noise too.
    # contrast: how much of the 0-255 brightness range the oval uses (dim bar = low)
    contrast = float(hi - lo)
    # noise: Immerkaer (1996) fast noise estimate. This 3x3 kernel cancels flat areas and
    # straight edges, so what is left is mostly noise. Result is roughly the noise strength in
    # brightness steps (0-255 scale), measured on the picture before stretching.
    # Only the flattest 30% of the oval is used: there, real detail can't be mistaken for noise.
    smooth = cv2.GaussianBlur(gray.astype(np.float64), (0, 0), 1.5)
    gradient = np.hypot(cv2.Sobel(smooth, cv2.CV_64F, 1, 0), cv2.Sobel(smooth, cv2.CV_64F, 0, 1))
    flat = inside & (gradient <= np.percentile(gradient[inside], 30))
    kernel = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], float)
    residual = np.abs(cv2.filter2D(gray.astype(np.float64), -1, kernel))
    noise = float(np.sqrt(np.pi / 2) * residual[flat].mean() / 6)
    reliable = contrast >= policy["blur_min_contrast"] and noise <= policy["blur_max_noise"]

    return {"sharpness": round(sharpness, 1),
            "contrast": round(contrast, 1),
            "noise": round(noise, 2),
            "reliable": reliable}


def check_glare(gray, policy):
    h, w = gray.shape
    # Only pixels inside the oval are measured
    roi = make_roi(h, w, policy)
    roi_size = int(roi.sum())

    white = (gray >= policy["glare_white_level"]) & roi  # white pixels inside the oval only
    bright_share = float(white.sum() / roi_size)  # share of the oval, from 0 to 1

    mask = white.astype(np.uint8) # 0/1 numbers for white pixels for OpenCV
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n > 1:
        biggest = int(stats[1:, cv2.CC_STAT_AREA].max())
    else:
        biggest = 0
    largest_blob_share = biggest / roi_size

    return {"bright_share": round(bright_share, 4),
            "largest_blob_share": round(largest_blob_share, 4)}


def check_exposure(gray, policy):
    # Average brightness of the whole picture: 0 = black, 255 = white
    return {"mean_brightness": round(float(gray.mean()), 1)}


def check_blocked(gray, policy):
    # A moved camera shows a dark area (wood / cabinet around the board) where the board should be.
    # Only the scoring area counts: a smaller oval, about up to the double ring (blocked_roi_scale),
    # so dark in the outer number ring after a small move is not a fault.
    h, w = gray.shape
    roi = make_roi(h, w, policy, policy["blocked_roi_scale"])
    dark = (gray <= policy["blocked_black_level"]) & roi # almost black pixels inside the scoring area
    n, labels, stats, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8), connectivity=8)
    biggest = int(stats[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
    return {"largest_dark_share": round(biggest / int(roi.sum()), 4)}

def to_work_size(gray, policy):
    # All checks measure the same picture size, so thresholds don't depend on camera resolution.
    # Only shrink: enlarging adds no detail, it just makes the picture softer.
    h, w = gray.shape
    width = policy["work_width"]
    if w <= width:
        return gray
    return cv2.resize(gray, (width, round(h * width / w)), interpolation=cv2.INTER_AREA)

request = json.load(sys.stdin)
data, policy = request["input"], request["policy"]

# data["frame"] is a path such as "frames/blurry-1.png", relative to the root of your repo.
img = cv2.imread(data["frame"])
assert img is not None, "Couldn't find any image, check the file name and folder"

gray = to_work_size(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), policy)
blur = check_blur(gray, policy)
glare = check_glare(gray, policy)
exposure = check_exposure(gray, policy)
blocked = check_blocked(gray, policy)

# Decide. Whole-picture faults first: a black picture has no edges, so it would also look "blurry";
# a white picture is one huge white patch, so it would also look like "glare".
# Then glare (a white patch can also make the picture look soft), then blocked view (a dark area
# has no edges either), then blur.
# Only the largest white patch decides glare: on real cameras the board's white segments are
# saturated too, so the total white share (bright_share) is high on normal pictures. It stays in args.
if exposure["mean_brightness"] <= policy["dark_max_mean"]:
    code = "dark"
elif exposure["mean_brightness"] >= policy["bright_min_mean"]:
    code = "bright"
elif glare["largest_blob_share"] >= policy["glare_min_blob_share"]:
    code = "glare"
elif blocked["largest_dark_share"] >= policy["blocked_min_dark_share"]:
    code = "blocked_view"
elif blur["sharpness"] < policy["blur_min_sharpness"]:
    code = "blurry"
else:
    code = None

# Each check's numbers stay under its own name, so two checks can never overwrite each other's keys
answer = {"code": code, "args": {**blur, **glare, **exposure, **blocked}}

json.dump(answer, sys.stdout)
