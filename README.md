# SOC Lateral Movement & Attack Scope Analyzer

[![Python tests](https://github.com/YusufWardany/SOC-Lateral-Movement-Analyzer/actions/workflows/tests.yml/badge.svg)](https://github.com/YusufWardany/SOC-Lateral-Movement-Analyzer/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![Tests](https://img.shields.io/badge/tests-16%20passing-brightgreen)

An interactive browser dashboard that answers two questions a SOC analyst asks right after a workstation is compromised:

1. **How far can the attacker spread?** (Attack Scope, using **BFS**)
2. **What is the cheapest route to a critical asset?** (Attack Path, using **Uniform Cost Search**)

It models a company network as a weighted graph and shows the results on a live network map, with BFS and UCS side by side so the trade-offs are visible.

> **AIE111 Final Project** · Alamein International University
> **Team:** Yusuf Yasser Said · Youssef Ahmed Saed

> **Scope:** This is an educational network *simulation*. It does not monitor real traffic, detect live intrusions, or execute or block attacks.

![Dashboard overview](screenshots/web_01_overview.png)

---

## Why it matters

Lateral movement is how an intruder turns one compromised machine into a domain-wide incident. Defenders need to know which assets are exposed and which route an attacker is most likely to take. This project turns those questions into a visual, explainable model:

- **Edge cost** represents how hard a hop is for the attacker (lower = easier).
- **Critical assets** (Domain Controller, File Server, Database) are flagged with a star.
- **Reachability** shows the blast radius of a single compromised device.

## Features

| Feature | What it does |
|---|---|
| **Attack path (UCS)** | Finds the lowest-total-cost route from the compromised device to the target |
| **Attack path (BFS)** | Finds the route with the fewest hops |
| **BFS vs UCS comparison** | Shows both routes on the map with cost, hops, states checked and runtime |
| **Attack scope** | Lists every reachable device, the exposure percentage and critical assets at risk |
| **Search animation** | Replays the order in which devices are explored |
| **Custom networks** | Upload or drag-and-drop a `.txt` network definition |
| **Input validation** | Handles unknown devices, negative costs, self-links and unreachable targets without crashing |
| **Light and dark themes** | Both fully supported |

## Screenshots

### Lowest-cost attack path (UCS): `PC-01 → DB-01`
![UCS attack path](screenshots/web_02_ucs_attack_path.png)

### BFS vs UCS: the shortest route is not the cheapest
For `PC-01 → DC-01`, BFS takes 2 hops at cost 9, while UCS takes 3 hops at cost 6. UCS finds a route 3 cost units cheaper but checks 5 states instead of 2.

![BFS vs UCS](screenshots/web_03_bfs_vs_ucs.png)

### Attack scope: blast radius of `PC-01`
8 of 10 other devices are reachable (80% exposure), including all 3 critical assets. `PC-05` and `PC-06` are isolated from the main network.

![Attack scope](screenshots/web_04_attack_scope.png)

### Unreachable target handled gracefully
![No path found](screenshots/web_05_no_path.png)

### Dark mode
![Dark mode](screenshots/web_06_dark_mode.png)

---

## Quick start

**Requirements:** Python 3.11+. No third-party packages are needed.

```bash
git clone https://github.com/YusufWardany/SOC-Lateral-Movement-Analyzer.git
cd SOC-Lateral-Movement-Analyzer
python web_gui.py
```

The dashboard opens at `http://127.0.0.1:8000`. If the port is busy, the app tries the next free one and prints the address in the terminal.

**Windows:** double-click `run_dashboard.bat`.

### Using the dashboard

1. Pick the **compromised device** and the **target** (or left-click a node to set the start and right-click or Shift+click to set the target).
2. Choose **UCS** or **BFS** and press **Find attack path**.
3. Use **Compare**, **Attack scope** or **Animate** for deeper analysis.

### Other ways to run it

| Option | How |
|---|---|
| Google Colab | Open `docs/SOC_Lateral_Movement_Colab.ipynb`, choose **Runtime → Run all**, then open the link from `run_in_colab()` |
| Render (public URL) | Deploy with the included `render.yaml` Blueprint; the app binds to the `PORT` variable automatically |
| Console | `python main.py` (menu) or `python main.py --demo` |
| Desktop GUI | `python gui.py` (Tkinter) |

> Render's free plan sleeps after 15 minutes of inactivity and its filesystem is ephemeral, so it suits demos, not production.

---

## How it works

The network is an undirected weighted graph: devices are nodes, connections are edges, and the edge weight is the cost of moving between two devices.

| Algorithm | Used for | Optimizes | Guarantee |
|---|---|---|---|
| **BFS** | Attack scope, fewest-hop path | Number of connections | Fewest hops; not always the lowest cost |
| **UCS** | Lowest-cost attack path | Total edge cost | Lowest total cost |

Both searches track visited states so repeated states are not re-explored, and both report **path, hops, total cost, states checked and runtime**.

### Benchmark results

Taken from `results/comparison_results.md` (runtime averaged over 200 runs):

| Scenario | BFS (cost / hops) | UCS (cost / hops) |
|---|---|---|
| `PC-01 → DC-01` (default network) | 9 / 2 | **6** / 3 |
| `PC-01 → DB-01` (default network) | 14 / 3 | **11** / 4 |
| `PC-10 → DC-02` (file network) | 13 / 3 | **11** / 4 |
| `PC-001 → DC-01` (200-device network) | 20 / 3 | **13** / 5 |

Across all scenarios where a path exists, total cost is **79 for BFS vs 64 for UCS**. The price of that optimality is work: UCS checked **170 states vs 44 for BFS**. BFS is cheaper to run; UCS finds the easier route for the attacker.

## Network file format

```text
# DEVICE_A  DEVICE_B  COST
PC-01  PC-02  3
PC-02  DC-01  6
PC-05
@POS PC-01 80 230
```

A line with one name creates an isolated device. `@POS` optionally sets a position on the map. Costs must be positive numbers. Samples are in `networks/`.

## Testing

```bash
python tests.py      # 16 automated test cases
python compare.py    # BFS vs UCS benchmark, written to results/
```

The suite covers normal paths, unreachable targets, large networks and invalid input (negative costs, missing files, self-connections, non-numeric costs). Tests also run on every push through GitHub Actions.

## Repository structure

```text
.
├── web_gui.py          # browser dashboard + HTTP server
├── network.py          # graph model, validation, file loading
├── search.py           # BFS, UCS and result metrics
├── main.py             # console version
├── gui.py              # optional Tkinter GUI
├── tests.py            # 16 automated tests
├── compare.py          # BFS/UCS benchmark
├── networks/           # sample and invalid network files
├── results/            # test and benchmark output
├── screenshots/        # dashboard screenshots
├── docs/               # project report (PDF/DOCX) and Colab notebook
├── render.yaml         # Render deployment config
└── run_dashboard.bat   # one-click launcher for Windows
```

## Tech stack

Python standard library only (`http.server`, `heapq`, `collections`, `json`, `threading`) for the backend and algorithms, with HTML, CSS, JavaScript and SVG for the interface. There is nothing to install.

## Documentation

The full project report is in [`docs/Project_Report.pdf`](docs/Project_Report.pdf).
