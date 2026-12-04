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
FAULT_ORDER = [rule[0] for rule in RULES] + ["unreadable", "error"]

# Colours only in a real terminal, so text piped into a file stays clean. NO_COLOR=1 turns them off.
USE_COLOUR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
if USE_COLOUR and os.name == "nt":
    os.system("")  # makes the Windows console understand colour codes


def green(text):
    return f"\033[32m{text}\033[0m" if USE_COLOUR else text


def red(text):
    return f"\033[31m{text}\033[0m" if USE_COLOUR else text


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
    verdict = red(answer["code"]) if answer["code"] else green("OK")
    print(f"{frame}: {verdict}")
    print(f"  {args['message']}")
    if args.get("action"):
        print(f"  What to do: {args['action']}")
    if args.get("also_found"):
        print(f"  Also found: {red(', '.join(args['also_found']))}")
    for name, item in args.get("checks", {}).items():
        mark = red("FAULT") if item["fault"] else green("ok")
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
    faults = [r for r in results if r[1]["code"]]
    ok = [r for r in results if not r[1]["code"]]
    faults.sort(key=lambda r: (FAULT_ORDER.index(r[1]["code"]) if r[1]["code"] in FAULT_ORDER
                               else len(FAULT_ORDER), natural(r[0])))
    ok.sort(key=lambda r: natural(r[0]))

    print_group("FAULTS", faults, full, red)
    print_group("OK", ok, full, green)
    print(f"{len(results)} pictures: {red(f'{len(faults)} with a fault')}, {green(f'{len(ok)} OK')}")


if __name__ == "__main__":
    main()
