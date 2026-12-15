# Dartboard Camera Checker

Checks pictures from dartboard cameras and tells you whether each one is **OK**,
or **what is wrong and why**, with the numbers behind it.

It finds:

- **Blurry**: the board is out of focus
- **Glare**: a bright reflection covers part of the board
- **Blocked view**: part of the board is hidden
- **Too dark / too bright**: wrong exposure
- **Noisy / low contrast**: the picture can't be judged reliably

When a picture is close to the limit, it says so ("please have a look") instead of guessing.

The answers open as a web page in your browser, with every picture, its verdict,
and what to do about it.

---

## Getting started

### 1. Download the project

Click **Code > Download ZIP** on GitHub and unzip it, or clone it:

```
git clone https://github.com/bakirlj/TSGG-student-kit-a.git
```

### 2. Check that you have Python 3.12, 3.13, 3.14 or 3.15

Open a terminal and type:

| Windows | Linux / macOS |
|---|---|
| `py --list` | `python3 --version` |

If one of those versions is there, go to step 3. **3.12 is recommended** (it is what the tests use).

If not, install Python 3.12. You can keep other versions installed next to it.

- **Windows:** download it from [python.org](https://www.python.org/downloads/).
  In the installer, tick **"Add python.exe to PATH"**.
  Or run `winget install Python.Python.3.12`.
- **Linux:** see *Linux / macOS* in step 3. It also covers a Python that is too old or too new.
- **macOS:** `brew install python@3.12`, or download it from [python.org](https://www.python.org/downloads/)

### 3. Check your pictures

#### Windows

Drag pictures or a folder onto **`check.bat`**.
Double-click it to check every picture in the `frames` folder.

The first time only, it asks to install what it needs (numpy and OpenCV, about 100 MB).
Answer **Y**. They go into a `.venv` folder inside the project, so nothing else on your computer changes.
If `requirements.txt` changes later, it notices and offers to set it up again.

#### Linux / macOS

Set it up once, in the project folder. Pick **A** or **B**.

**A. Your `python3 --version` is 3.12, 3.13, 3.14 or 3.15**

First make sure the venv module is there (it is a separate package on some systems):

| System | Command |
|---|---|
| Ubuntu / Debian / Mint | `sudo apt install python3-venv` |
| Fedora / Arch / macOS | nothing to do |

Then:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**B. Your Python is older or newer (or A failed)**

Use [uv](https://docs.astral.sh/uv/). It downloads Python 3.12 for this project only.
It needs no `sudo` and leaves your system Python alone:

```
curl -LsSf https://astral.sh/uv/install.sh | sh      # then open a new terminal
rm -rf .venv
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

**Check the setup.** This should print `numpy 2.5.5 opencv 4.11.0`:

```
.venv/bin/python -c "import numpy, cv2; print('numpy', numpy.__version__, 'opencv', cv2.__version__)"
```

**Then check your pictures:**

```
.venv/bin/python report.py                       # every picture in frames/
.venv/bin/python report.py my-picture.png        # chosen pictures
.venv/bin/python report.py path/to/folder        # every picture in a folder
```

Always start it with `.venv/bin/python`, not plain `python3`.
That makes sure it uses the project's own versions, not whatever is installed on the computer.

The report opens in your browser. It is also saved as `report.html` in the project folder.

---

## Supported versions

Everyone uses the same library versions, pinned in `requirements.txt`:

| | Version |
|---|---|
| Python | 3.12, 3.13, 3.14 or 3.15 (CI and recommended: **3.12**) |
| numpy | **2.5.5** exactly |
| OpenCV (`opencv-python-headless`) | **4.11.0.86** exactly |

All test cases pass with these on Python 3.12 and 3.13. Other library versions may give
slightly different numbers, or not work at all (OpenCV 5 changed some functions),
so always install from `requirements.txt`.

To move to newer versions: change `requirements.txt`, run `bb conform`, and commit
only if all cases still pass. `check.bat` then sets up the new versions on every PC by itself.

---

## Project layout

| File | What it does |
|---|---|
| `checks.py` | Measures the picture (sharpness, glare, exposure, blocked area, noise, contrast) |
| `verdict.py` | Turns the measurements into a verdict and the messages |
| `policy.json` | All the limits (thresholds) in one place |
| `run.py` | JSON in, JSON out: the main entry point |
| `report.py` | Builds the HTML report |
| `show.py` | Prints the answers in the terminal |
| `check.bat` | Windows one-click start: finds Python, sets up `.venv`, runs `report.py` |
| `cases/` | Test cases: picture plus expected answer |
| `frames/` | Example pictures |
| `rules.md` | Every rule in plain words, with its limit, example pictures with their numbers, and what to do |
| `decisions.md` | The choices we made and why, what we rejected, and the compromises we accept |

---

## AI usage

We used an AI assistant (Claude, through Claude Code) during this project. This is what it was used for:

**Ideas and advice**
- Bouncing ideas: how to measure blur without model training (Laplacian variance), and how to
  handle noise, dim pictures, glare and blocked views.
- Explaining OpenCV and NumPy concepts, since we were new to both.
- Advice on picking thresholds, the "borderline" grey zone, and the order in which faults are reported.
- Reviewing our code and merges for bugs, and finding why tests failed.

**Code generation**
- Parts of `checks.py` (the blur check: contrast stretch, noise estimate, leaving the blocked area out),
  first explained step by step and then written or improved with AI help.
- `verdict.py` (rules and user-friendly messages), `report.py` (the HTML report), `check.bat`,
  and changes to `show.py`.
- Choosing library versions that work on every supported Python, and testing them.

**Test pictures and cases**
- Helper scripts that change pictures: they add blur (Gaussian blur at different strengths),
  glare and noise to good pictures, so we had test pictures for each fault.
  These scripts were removed after the pictures were made.
- Many of the test cases in `cases/`.