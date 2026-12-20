"""
compare.py
Phase 3 comparison: BFS vs UCS on several scenarios.

Measures (as required for search / route projects):
  path length, path cost, states checked and runtime.

Run:   python compare.py
Output: table on screen + results/comparison_results.md + results/comparison_results.csv
"""

import os

from network import build_default_network, build_large_network, load_network
from search import compare

HERE = os.path.dirname(os.path.abspath(__file__))
REPEAT = 200          # each search is repeated and the runtime is averaged


def scenarios():
    default = build_default_network()
    sample = load_network(os.path.join(HERE, "networks", "sample_network.txt"))
    large = build_large_network(200)
    return [
        ("S1", "Default", "Direct connection", default, "PC-01", "PC-02"),
        ("S2", "Default", "Multiple paths (Phase 1 ex.2)", default, "PC-01", "DC-01"),
        ("S3", "Default", "Deep critical target", default, "PC-01", "DB-01"),
        ("S4", "Default", "Mail server from PC-03", default, "PC-03", "MAIL-01"),
        ("S5", "Default", "No path (isolated PC-05)", default, "PC-01", "PC-05"),
        ("S6", "File", "Loaded network", sample, "PC-10", "DC-02"),
        ("S7", "Large-200", "Large network to DC", large, "PC-001", "DC-01"),
        ("S8", "Large-200", "Large network mid nodes", large, "PC-050", "PC-150"),
    ]


def main():
    rows = []
    for sid, netname, desc, net, s, g in scenarios():
        bfs, ucs = compare(net, s, g, repeat=REPEAT)
        for r in (bfs, ucs):
            rows.append({
                "id": sid, "network": netname, "scenario": desc,
                "start": s, "goal": g, "alg": r.algorithm,
                "path": r.path_text(),
                "length": r.hops if r.found else "-",
                "cost": r.cost if r.found else "-",
                "states": r.states_checked,
                "runtime": format(r.runtime_ms, ".4f"),
            })

    # ---- screen ----
    fmt = "{:<4}{:<10}{:<17}{:<5}{:>7}{:>6}{:>8}{:>13}"
    print(fmt.format("ID", "Network", "Start->Goal", "Alg", "Length", "Cost",
                     "States", "Runtime(ms)"))
    print("-" * 70)
    for r in rows:
        print(fmt.format(r["id"], r["network"], r["start"] + "->" + r["goal"],
                         r["alg"], str(r["length"]), str(r["cost"]),
                         str(r["states"]), r["runtime"]))

    # ---- summary numbers ----
    found = [r for r in rows if r["cost"] != "-"]
    bfs_c = sum(r["cost"] for r in found if r["alg"] == "BFS")
    ucs_c = sum(r["cost"] for r in found if r["alg"] == "UCS")
    bfs_s = sum(r["states"] for r in rows if r["alg"] == "BFS")
    ucs_s = sum(r["states"] for r in rows if r["alg"] == "UCS")
    print("-" * 70)
    print("Total cost   BFS " + str(bfs_c) + "  vs  UCS " + str(ucs_c))
    print("Total states BFS " + str(bfs_s) + "  vs  UCS " + str(ucs_s))

    # ---- files ----
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    keys = ["id", "network", "scenario", "start", "goal", "alg", "path",
            "length", "cost", "states", "runtime"]
    with open(os.path.join(HERE, "results", "comparison_results.csv"), "w",
              encoding="utf-8") as f:
        f.write(",".join(keys) + "\n")
        for r in rows:
            f.write(",".join('"' + str(r[k]) + '"' for k in keys) + "\n")
    with open(os.path.join(HERE, "results", "comparison_results.md"), "w",
              encoding="utf-8") as f:
        f.write("# BFS vs UCS Comparison\n\n")
        f.write("Runtime is the average of " + str(REPEAT) + " runs.\n\n")
        f.write("| ID | Network | Start -> Goal | Alg | Path | Length | Cost | States checked | Runtime (ms) |\n")
        f.write("|---|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            path = r["path"] if len(r["path"]) < 60 else r["path"][:57] + "..."
            f.write("| " + " | ".join([r["id"], r["network"], r["start"] + " -> " + r["goal"],
                                      r["alg"], path, str(r["length"]), str(r["cost"]),
                                      str(r["states"]), r["runtime"]]) + " |\n")
        f.write("\nTotal cost (paths found): BFS " + str(bfs_c) + ", UCS " + str(ucs_c) + "\n\n")
        f.write("Total states checked: BFS " + str(bfs_s) + ", UCS " + str(ucs_s) + "\n")
    print("Saved results/comparison_results.md and .csv")
    return rows


if __name__ == "__main__":
    main()
