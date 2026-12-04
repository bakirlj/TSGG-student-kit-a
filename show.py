"""Show the checker's answer for one or more pictures, readable for people.

Usage, from the repo root:
    python show.py frames/glare-5.png
    python show.py frames/glare-5.png frames/ok-8.png --full    # --full: the whole JSON answer
"""
import json
import subprocess
import sys

with open("policy.json", encoding="utf-8") as f:
    policy = json.load(f)

full = "--full" in sys.argv
for frame in [a for a in sys.argv[1:] if a != "--full"]:
    request = json.dumps({"input": {"frame": frame}, "policy": policy})
    result = subprocess.run([sys.executable, "run.py"], input=request, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"{frame}: ERROR {result.stderr.strip().splitlines()[-1]}\n")
        continue
    answer = json.loads(result.stdout)
    if full:
        print(frame)
        print(json.dumps(answer, indent=2), "\n")
        continue
    args = answer["args"]
    print(f"{frame}: {answer['code'] or 'OK'}")
    print(f"  {args['message']}")
    if args["action"]:
        print(f"  What to do: {args['action']}")
    if args["also_found"]:
        print(f"  Also found: {', '.join(args['also_found'])}")
    for name, check in args["checks"].items():
        mark = "FAULT" if check["fault"] else "ok"
        print(f"    {name:13s} {check['value']:>9} (limit {check['limit']}) {mark}")
    print()