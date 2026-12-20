# SOC Lateral Movement & Attack Scope Analyzer

**AIE111 Final Project · Alamein International University**  
Team: Yusuf Yasser Said · Youssef Ahmed Saed

A browser-based dashboard for a simulated company network. It uses **BFS** to show the devices reachable from a compromised workstation and **Uniform Cost Search (UCS)** to find the lowest-cost route to a target. The dashboard compares both algorithms and visualizes routes on an interactive network map.

> **Project scope:** This is an educational network simulation. It does not monitor real network traffic, detect live intrusions, or block/execute attacks.

## Browser dashboard

The web interface is the main way to use the project. It includes:

- Interactive network topology with device types and critical-server indicators.
- Start and target selection.
- Find Path using UCS or BFS.
- Side-by-side BFS vs UCS comparison.
- Attack Scope showing reachable devices and critical assets at risk.
- Search animation showing the order in which devices are explored.
- Upload / drag-and-drop a `.txt` network definition.
- Light and dark themes.

## Run on Windows

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/). During setup, enable **Add Python to PATH**.
2. Open this project folder in File Explorer.
3. Create a file named `run_dashboard.bat` in the same folder (see the exact content below).
4. Double-click `run_dashboard.bat`. It starts the local web server and opens the dashboard in your browser.

### `run_dashboard.bat` content

```bat
@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 web_gui.py
) else (
    python web_gui.py
)

pause
```

The dashboard normally opens at `http://127.0.0.1:8000`. If port 8000 is busy, the app tries the next available port and prints the actual address in the command window. Press `Ctrl+C` in that window to stop it.

## Run from Google Colab

Open `docs/SOC_Lateral_Movement_Colab.ipynb` in Google Colab and choose **Runtime → Run all**. In the notebook's browser-dashboard section, the `run_in_colab()` cell starts the web server and displays a link. Click that link to open the dashboard in a new tab.

The Colab link is temporary: it works while that notebook runtime remains active. Use the hosted deployment below for a persistent public URL.

## Deploy a public web dashboard with Render

This repository includes `render.yaml` for a Render Blueprint deployment.

1. Push this repository to GitHub.
2. Sign in to [Render](https://render.com/) and connect your GitHub account.
3. Choose **New → Blueprint** and select this repository (or create a Web Service using the settings below).
4. Render reads `render.yaml` and deploys the Python web app.
5. When deployment succeeds, open the `onrender.com` URL shown in the Render dashboard.

Manual Web Service settings, if needed:

| Setting | Value |
|---|---|
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `python web_gui.py` |
| Health check path | `/api/network` |

The app binds to `0.0.0.0` and uses the `PORT` environment variable supplied by Render.

**Free-plan note:** Render's free web services spin down after 15 minutes without inbound traffic; the next visit can take about a minute to wake up. The free filesystem is ephemeral, so uploaded network files are not permanent. This is suitable for a demo, not production hosting.

## Run tests and comparisons

```bash
python tests.py
python compare.py
```

The test suite contains 16 cases. Comparison output is written to `results/`.

## Console and desktop alternatives

| Command | Purpose |
|---|---|
| `python web_gui.py` | Main browser dashboard |
| `python main.py` | Console menu |
| `python main.py --demo` | Run the sample scenarios |
| `python gui.py` | Optional Tkinter desktop GUI |
| `python tests.py` | Run automated tests |
| `python compare.py` | Run BFS vs UCS benchmark |

## Network file format

```text
# DEVICE_A  DEVICE_B  COST
PC-01  PC-02  3
PC-02  DC-01  6
PC-05
@POS PC-01 80 230
```

A one-device line creates an isolated device. `@POS` is optional and sets a position on the network map. Costs must be positive numbers.

## Repository structure

```text
.
├── web_gui.py                # browser dashboard + HTTP server
├── network.py                # graph model and network loading
├── search.py                 # BFS, UCS and result metrics
├── main.py                   # console version
├── gui.py                    # optional Tkinter GUI
├── tests.py                  # 16 automated tests
├── compare.py                # BFS/UCS benchmark
├── networks/                 # sample and invalid network files
├── results/                  # test and comparison results
├── screenshots/              # project screenshots
├── docs/                     # report and Colab notebook
├── render.yaml               # Render deployment configuration
└── requirements.txt          # no external dependencies
```

## Technologies

Python standard library (`http.server`, `threading`, `json`, `heapq`, `collections`) plus HTML, CSS, JavaScript and SVG for the browser interface.
