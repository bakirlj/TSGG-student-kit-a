# Dartboard Camera Checker

Checks pictures from dartboard cameras and tells you whether each one is **OK**,
or **what is wrong and why**, with the numbers behind it.

It finds:

- **Blurry**: the board is out of focus
- **Glare**: a bright reflection covers part of the board
- **Blocked view**: something is in front of the camera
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

### 2. Check that you have Python 3.11, 3.12, 3.13 or 3.14

Open a terminal and type:

| Windows | Linux / macOS |
|---|---|
| `py --list` | `python3 --version` |

If one of those versions is there, go to step 3. **3.12 is recommended** (it is what the tests use).

If not, install Python 3.12. You can keep other versions installed next to it.

- **Windows:** download it from [python.org](https://www.python.org/downloads/).
  In the installer, tick **"Add python.exe to PATH"**.
  Or run `winget install Python.Python.3.12`.
- **Ubuntu / Debian:** `sudo apt install python3 python3-venv`
  (Ubuntu 22.04 and older ship Python 3.10, which is too old: install 3.12 from the deadsnakes PPA or python.org)
- **Fedora:** `sudo dnf install python3`
- **macOS:** `brew install python@3.12`, or download it from [python.org](https://www.python.org/downloads/)

### 3. Check your pictures

#### Windows

Drag pictures or a folder onto **`check.bat`**.
Double-click it to check every picture in the `frames` folder.

The first time only, it asks to install what it needs (numpy and OpenCV, about 100 MB).
Answer **Y**. They go into a `.venv` folder inside the project, so nothing else on your computer changes.
If `requirements.txt` changes later, it notices and offers to set it up again.

#### Linux / macOS

In the project folder, set it up once:

```
python3 -m venv .venv                  # or python3.12 -m venv .venv, if python3 is too old
source .venv/bin/activate
pip install -r requirements.txt
```

Then check your pictures:

```
source .venv/bin/activate              # once per new terminal
python report.py                       # every picture in frames/
python report.py my-picture.png        # chosen pictures
python report.py path/to/folder        # every picture in a folder
```

The report opens in your browser. It is also saved as `report.html` in the project folder.

---

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| *This needs Python 3.11, 3.12, 3.13 or 3.14* | Python is missing, too old/new, or not on PATH | Install Python 3.12 (step 2), then try again |
| *No matching distribution found for numpy==2.3.5* | Your Python is not 3.11 to 3.14 | Make `.venv` with Python 3.12 (step 2) |
| Typing `python` opens the Microsoft Store | That is a Windows placeholder, not real Python | Install Python (step 2). `check.bat` skips the placeholder on its own |
| *ensurepip is not available* / venv fails (Linux) | The venv module is a separate package on Debian/Ubuntu | `sudo apt install python3-venv`, delete `.venv`, try again |
| *No module named cv2* (Linux / macOS) | The `.venv` is not active in this terminal | Run `source .venv/bin/activate` first |
| *Setup failed* | No internet, or the download was interrupted | Check the connection and run it again. Still failing: delete `.venv` and retry |
| *No pictures found* | The dropped files are not pictures, or the folder is empty | Use `.png`, `.jpg` or `.bmp` files |
| The report doesn't open | No default browser is set | Open `report.html` in the project folder yourself |

---

## Supported versions

Everyone uses the same library versions, pinned in `requirements.txt`:

| | Version |
|---|---|
| Python | 3.11, 3.12, 3.13 or 3.14 (CI and recommended: **3.12**) |
| numpy | **2.3.5** exactly |
| OpenCV (`opencv-python-headless`) | **4.11.0.86** exactly |

All test cases pass with these on Python 3.12 and 3.13. Other library versions may give
slightly different numbers, or not work at all (OpenCV 5 changed some functions),
so always install from `requirements.txt`.

To move to newer versions: change `requirements.txt`, run `bb conform`, and commit
only if all cases still pass. `check.bat` then sets up the new versions on every PC by itself.

---

## For developers

### Setting it up by hand

```
py -3.12 -m venv .venv          # Windows   (Linux / macOS: python3.12 -m venv .venv)
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

### Running from the command line

```
python report.py frames/ok-1.png        # HTML report
python show.py frames/ok-1.png          # same answers, printed in the terminal
python run.py < input.json              # raw JSON answer, one picture
```

`run.py` reads `{"input": {"frame": "path/to/picture.png"}, "policy": {...}}` on stdin
(the `policy` is the contents of `policy.json`) and writes the answer as JSON on stdout.
This is how other programs should call the checker.

Set `NO_BROWSER=1` to stop `report.py` from opening the browser.

### Tests

The test cases are in `cases/`. Run them with [Babashka](https://babashka.org/):

```
bb conform
```

### Project layout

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
