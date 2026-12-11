"""Show the checker's answer for pictures, readable for people: pictures with a fault first, then OK ones.

Usage, from the repo root:
    python show.py frames/glare-5.png frames/ok-8.png   # some pictures
    python show.py frames                               # every picture in a folder
    python show.py frames --full                        # the whole JSON answer for each picture
"""
import json
import os
import re
import subprocess
import sys

from verdict import RULES

PICTURE_TYPES = (".png", ".jpg", ".jpeg", ".bmp")
# Faults are listed in the order the checker tests them; "unreadable" and run errors come last.
FAULT_ORDER = [rule[0] for rule in RULES] + ["borderline", "unreadable", "error"]

# Colours only in a real terminal, so text piped into a file stays clean. NO_COLOR=1 turns them off.
USE_COLOUR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
if USE_COLOUR and os.name == "nt":
    os.system("")  # makes the Windows console understand colour codes


def green(text):
    return f"\033[32m{text}\033[0m" if USE_COLOUR else text


def red(text):
    return f"\033[31m{text}\033[0m" if USE_COLOUR else text


def yellow(text):
    return f"\033[33m{text}\033[0m" if USE_COLOUR else text


def natural(name):
    """Sort key that puts blurry-2 before blurry-10 (numbers compared as numbers, not letter by letter)."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]


def pictures(paths):
    """The pictures to check: files as given, folders replaced by the pictures inside them."""
    found = []
    for path in paths:
        if os.path.isdir(path):
            found += sorted((os.path.join(path, name).replace("\\", "/") for name in os.listdir(path)
                             if name.lower().endswith(PICTURE_TYPES)), key=natural)
        else:
            found.append(path)
    return found


def check(frame, policy):
    """Run run.py on one picture, exactly as bb conform does. Returns its answer, or an "error" answer."""
    request = json.dumps({"input": {"frame": frame}, "policy": policy})
    result = subprocess.run([sys.executable, "run.py"], input=request, capture_output=True, text=True)
    if result.returncode != 0:
        last_line = result.stderr.strip().splitlines()[-1] if result.stderr.strip() else "no output"
        return {"code": "error", "args": {"message": f"run.py failed: {last_line}"}}
    return json.loads(result.stdout)


def print_answer(frame, answer):
    args = answer["args"]
    unsure = answer["code"] in ("noisy", "low_contrast", "borderline")   # "can't judge", not a camera fault
    verdict = (yellow if unsure else red)(answer["code"]) if answer["code"] else green("OK")
    print(f"{frame}: {verdict}")
    print(f"  {args.get('summary', args['message'])}")
    # One block per problem: what is wrong, then what to do about it
    for problem in args.get("problems", []):
        print(f"  - {problem['title']}: {problem['text']}")
        print(f"    What to do: {problem['action']}")
    marks = {"fault": red("FAULT"), "close": yellow("CLOSE"), "ok": green("ok")}
    for name, item in args.get("checks", {}).items():
        mark = marks[item.get("status", "fault" if item["fault"] else "ok")]
        print(f"    {name:13s} {item['value']:>9} (limit {item['limit']}) {mark}")
    print()


def print_group(title, results, full, colour):
    if not results:
        return
    print(colour("=" * 70))
    print(colour(f" {title} ({len(results)})"))
    print(colour("=" * 70))
    print()
    for frame, answer in results:
        if full:
            print(frame)
            print(json.dumps(answer, indent=2), "\n")
        else:
            print_answer(frame, answer)


def main():
    with open("policy.json", encoding="utf-8") as f:
        policy = json.load(f)
    full = "--full" in sys.argv
    frames = pictures([a for a in sys.argv[1:] if a != "--full"])
    if not frames:
        sys.exit(__doc__)

    results = [(frame, check(frame, policy)) for frame in frames]
    unsure_codes = ("noisy", "low_contrast", "borderline")   # "can't judge": not a camera fault
    faults = [r for r in results if r[1]["code"] and r[1]["code"] not in unsure_codes]
    unsure = [r for r in results if r[1]["code"] in unsure_codes]
    ok = [r for r in results if not r[1]["code"]]
    order = lambda r: (FAULT_ORDER.index(r[1]["code"]) if r[1]["code"] in FAULT_ORDER
                       else len(FAULT_ORDER), natural(r[0]))
    faults.sort(key=order)
    unsure.sort(key=order)
    ok.sort(key=lambda r: natural(r[0]))

    print_group("FAULTS", faults, full, red)
    print_group("CAN'T JUDGE (please have a look)", unsure, full, yellow)
    print_group("OK", ok, full, green)
    n_fault, n_unsure, n_ok = f"{len(faults)} with a fault", f"{len(unsure)} can't judge", f"{len(ok)} OK"
    print(f"{len(results)} pictures: {red(n_fault)}, {yellow(n_unsure)}, {green(n_ok)}")


if __name__ == "__main__":
    main()
