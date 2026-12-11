#!/usr/bin/env python3
"""Check pictures and show the answers as a web page (report.html), opened in the browser.

Usage, from the repo root (or drop pictures/folders onto check.bat):
    python report.py frames/ok-1.png frames/blurry-3.png    # chosen pictures
    python report.py frames                                 # every picture in a folder
    python report.py                                        # every picture in frames/

Each picture goes through run.py, exactly like bb conform does, so the page shows the
checker's real answer: the verdict, why, what to do, and every number with its limit.
"""
import base64
import html
import json
import os
import subprocess
import sys
import webbrowser
from datetime import datetime

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".bmp")
OUT = os.path.join(HERE, "report.html")

# "can't judge" codes get their own colour: not a fault of the camera, the picture is too poor or too close to tell
UNSURE = {"noisy", "low_contrast", "borderline"}
TITLES = {None: "OK", "blurry": "Blurry", "glare": "Glare", "blocked_view": "Blocked view",
          "dark": "Too dark", "bright": "Too bright", "noisy": "Can't judge: grainy",
          "low_contrast": "Can't judge: too dim", "borderline": "Can't judge: borderline",
          "unreadable": "Could not check", "error": "Could not check"}


def collect(args):
    """The pictures to check: files as given, folders expanded to the pictures inside them."""
    paths = []
    for arg in args or [os.path.join(HERE, "frames")]:
        if os.path.isdir(arg):
            paths += sorted(os.path.join(arg, f) for f in os.listdir(arg) if f.lower().endswith(IMAGE_TYPES))
        else:
            paths.append(arg)
    return paths


def check(path, policy):
    """Run the real checker on one picture; returns its answer, or an error answer."""
    request = json.dumps({"input": {"frame": os.path.abspath(path)}, "policy": policy})
    result = subprocess.run([sys.executable, os.path.join(HERE, "run.py")], input=request,
                            capture_output=True, text=True, cwd=HERE)
    if result.returncode != 0:
        reason = (result.stderr.strip().splitlines() or ["unknown error"])[-1]
        reason = reason.split(": ", 1)[-1]   # drop Python's error type, e.g. "AssertionError: "
        return {"code": "error", "args": {"message": f"This file could not be checked: {reason}"}}
    return json.loads(result.stdout)


def thumbnail(path):
    """Small JPEG of the picture, embedded in the page, so report.html works on its own."""
    img = cv2.imread(path)
    if img is None:
        return ""
    h, w = img.shape[:2]
    img = cv2.resize(img, (480, round(h * 480 / w)), interpolation=cv2.INTER_AREA)
    ok, data = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return "data:image/jpeg;base64," + base64.b64encode(data.tobytes()).decode() if ok else ""


def status(code):
    if code is None:
        return "ok"
    if code in UNSURE:
        return "unsure"
    return "fault"


def fmt(value):
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".") if abs(value) < 1 else f"{value:.1f}"
    return html.escape(str(value))


def card(path, answer):
    code, args = answer["code"], answer["args"]
    kind = status(code)
    e = html.escape
    def row(name, c):
        st = c.get("status", "fault" if c["fault"] else "ok")
        return (f'<tr class="{ {"fault": "bad", "close": "near"}.get(st, "") }"><td>{e(name.replace("_", " "))}</td>'
                f'<td>{fmt(c["value"])}</td><td>{fmt(c["limit"])}</td>'
                f'<td>{ {"close": "close to limit"}.get(st, st) }</td></tr>')
    rows = "".join(row(name, c) for name, c in args.get("checks", {}).items())
    # One block per problem: what is wrong and what to do. Several problems are each explained.
    problems = "".join(
        f'<div class="problem"><b>{e(p["title"])}</b><p>{e(p["text"])}</p>'
        f'<p class="action"><b>What to do:</b> {e(p["action"])}</p></div>'
        for p in args.get("problems", []))
    if not problems and args.get("action"):   # an answer without "problems" (e.g. from an older run.py)
        problems = f'<p class="msg">{e(args.get("message", ""))}</p><p class="action"><b>What to do:</b> {e(args["action"])}</p>'
    img = thumbnail(path)
    return f"""
    <article class="card {kind}" data-kind="{kind}">
      {f'<img src="{img}" alt="{e(os.path.basename(path))}">' if img else '<div class="noimg">no preview</div>'}
      <div class="body">
        <div class="head"><span class="badge">{e(TITLES.get(code, str(code)))}</span>
          <span class="file" title="{e(path)}">{e(os.path.basename(path))}</span></div>
        <p class="msg summary">{e(args.get("summary", args.get("message", "")))}</p>
        {problems}
        {f'<details><summary>Numbers behind the answer</summary><table><tr><th>check</th><th>value</th><th>limit</th><th></th></tr>{rows}</table></details>' if rows else ''}
      </div>
    </article>"""


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Camera check report</title>
<style>
  :root {{ --bg:#f4f5f7; --card:#fff; --text:#1d2330; --muted:#667085; --line:#e4e7ec;
          --ok:#12805c; --ok-bg:#e6f6ef; --fault:#c4320a; --fault-bg:#fdeee8; --unsure:#a15c07; --unsure-bg:#fef4e2; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --bg:#14171c; --card:#1d2128; --text:#e8eaed; --muted:#9aa3b2; --line:#2c323c;
            --ok:#4cc38a; --ok-bg:#16301f; --fault:#ff8a65; --fault-bg:#3a1d14; --unsure:#f5b14c; --unsure-bg:#3a2a12; }} }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }}
  header {{ padding:28px 24px 8px; max-width:1300px; margin:auto; }}
  h1 {{ margin:0 0 4px; font-size:24px; }}
  .sub {{ color:var(--muted); margin:0 0 18px; }}
  .filters {{ display:flex; gap:8px; flex-wrap:wrap; }}
  .filters button {{ border:1px solid var(--line); background:var(--card); color:var(--text); padding:7px 14px;
                     border-radius:999px; font:inherit; cursor:pointer; }}
  .filters button.on {{ background:var(--text); color:var(--bg); border-color:var(--text); }}
  main {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:18px; padding:16px 24px 40px;
          max-width:1300px; margin:auto; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden;
           box-shadow:0 1px 3px rgba(0,0,0,.06); border-top:5px solid var(--c); }}
  .card.ok {{ --c:var(--ok); --cb:var(--ok-bg); }} .card.fault, .card.error {{ --c:var(--fault); --cb:var(--fault-bg); }}
  .card.unsure {{ --c:var(--unsure); --cb:var(--unsure-bg); }}
  .card img, .noimg {{ display:block; width:100%; aspect-ratio:16/9; object-fit:cover; background:#000; }}
  .noimg {{ display:grid; place-items:center; color:#888; }}
  .body {{ padding:14px 16px 16px; }}
  .head {{ display:flex; align-items:center; gap:10px; margin-bottom:8px; }}
  .badge {{ background:var(--cb); color:var(--c); font-weight:600; padding:3px 10px; border-radius:999px; white-space:nowrap; }}
  .file {{ color:var(--muted); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
  .msg {{ margin:0 0 8px; }}
  .summary {{ font-weight:600; }}
  .problem {{ border-left:3px solid var(--c); padding:2px 0 2px 10px; margin:0 0 10px; font-size:14px; }}
  .problem p {{ margin:2px 0 6px; }}
  .action {{ margin:0 0 8px; padding:8px 10px; background:var(--bg); border-radius:8px; font-size:14px; }}
  details {{ font-size:14px; }} summary {{ cursor:pointer; color:var(--muted); }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; font-variant-numeric:tabular-nums; }}
  th, td {{ text-align:left; padding:4px 6px; border-bottom:1px solid var(--line); }}
  td:nth-child(2), td:nth-child(3), th:nth-child(2), th:nth-child(3) {{ text-align:right; }}
  tr.bad td {{ color:var(--fault); font-weight:600; }}
  tr.near td {{ color:var(--unsure); font-weight:600; }}
  @media (max-width:520px) {{ header, main {{ padding-left:16px; padding-right:16px; }} }}
</style></head>
<body>
<header>
  <h1>Camera check report</h1>
  <p class="sub">{count} picture(s) checked {when} &middot; {n_ok} OK &middot; {n_fault} with a fault &middot; {n_unsure} can't be judged</p>
  <div class="filters">
    <button class="on" data-f="all">All ({count})</button>
    <button data-f="fault">Faults ({n_fault})</button>
    <button data-f="unsure">Can't judge ({n_unsure})</button>
    <button data-f="ok">OK ({n_ok})</button>
  </div>
</header>
<main>{cards}</main>
<script>
  document.querySelectorAll(".filters button").forEach(b => b.onclick = () => {{
    document.querySelectorAll(".filters button").forEach(x => x.classList.toggle("on", x === b));
    document.querySelectorAll(".card").forEach(c => {{
      const k = c.dataset.kind === "error" ? "fault" : c.dataset.kind;
      c.style.display = b.dataset.f === "all" || b.dataset.f === k ? "" : "none";
    }});
  }});
</script>
</body></html>"""


def main():
    with open(os.path.join(HERE, "policy.json"), encoding="utf-8") as f:
        policy = json.load(f)
    paths = collect(sys.argv[1:])
    if not paths:
        sys.exit("No pictures found. Drop pictures or a folder onto check.bat, or pass them as arguments.")

    results = []
    for i, path in enumerate(paths, 1):
        print(f"checking {i}/{len(paths)}: {os.path.basename(path)}")
        results.append((path, check(path, policy)))

    kinds = [status(a["code"]) if a["code"] != "error" else "fault" for _, a in results]
    page = PAGE.format(count=len(results), when=datetime.now().strftime("on %Y-%m-%d at %H:%M"),
                       n_ok=kinds.count("ok"), n_fault=kinds.count("fault"), n_unsure=kinds.count("unsure"),
                       cards="".join(card(p, a) for p, a in results))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"\nReport saved to {OUT}")
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open("file:///" + OUT.replace("\\", "/"))


if __name__ == "__main__":
    main()
