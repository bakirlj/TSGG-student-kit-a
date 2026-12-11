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

### 2. Check that you have Python 3.9 or newer

Open a terminal and type:

| Windows | Linux / macOS |
|---|---|
| `py --version` | `python3 --version` |

If it shows **Python 3.9** or higher, go to step 3.

If not, install Python:

- **Windows:** download it from [python.org](https://www.python.org/downloads/).
  In the installer, tick **"Add python.exe to PATH"**.
  Or run `winget install Python.Python.3.12`.
- **Ubuntu / Debian:** `sudo apt install python3 python3-venv`
- **Fedora:** `sudo dnf install python3`
- **macOS:** `brew install python`, or download it from [python.org](https://www.python.org/downloads/)

### 3. Check your pictures

**Windows:** drag pictures or a folder onto **`check.bat`**.
Double-click it to check every picture in the `frames` folder.

**Linux / macOS:** in the project folder, run:

```
bash check.sh                       # every picture in frames/
bash check.sh my-picture.png        # chosen pictures
bash check.sh path/to/folder        # every picture in a folder
```

**The first time only**, it asks to install what it needs (numpy and OpenCV, about 100 MB).
Answer **Y**. They go into a `.venv` folder inside the project, so nothing else on your computer changes.

The report then opens in your browser. It is also saved as `report.html` in the project folder.

---

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| *Python 3.9 or newer was not found* | Python is missing, too old, or not on PATH | Do step 2, then try again |
| Typing `python` opens the Microsoft Store | That is a Windows placeholder, not real Python | Install Python (step 2). `check.bat` skips the placeholder on its own |
| *Could not create .venv* (Linux) | The venv module is a separate package on Debian/Ubuntu | `sudo apt install python3-venv` |
| *Setup failed* | The download broke or was interrupted | Delete the `.venv` folder and run it again |
| *No pictures found* | The dropped files are not pictures, or the folder is empty | Use `.png`, `.jpg` or `.bmp` files |
| The report doesn't open | No default browser is set | Open `report.html` in the project folder yourself |
| *Permission denied* on `./check.sh` | The script is not marked as runnable | Use `bash check.sh`, or run `chmod +x check.sh` once |

---

## Supported versions

| | Tested | Works |
|---|---|---|
| Python | 3.12 (CI), 3.13 | 3.9 or newer |
| numpy | 1.26.4, 2.5 | 1.26 or newer |
| OpenCV | 4.11, 5.1 | 4.x or newer |

`requirements.txt` pins the versions used in CI (Python 3.12). Those exact versions
don't exist for Python 3.13 and newer, so the scripts then install the newest ones instead.

---

## For developers

### Setting it up by hand

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

On Python 3.13 or newer, use `pip install numpy opencv-python-headless` instead.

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
| `check.bat` / `check.sh` | One-click start: finds Python, sets up `.venv`, runs `report.py` |
| `cases/` | Test cases: picture plus expected answer |
| `frames/` | Example pictures |
