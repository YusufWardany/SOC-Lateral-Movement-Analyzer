"""
tests.py
Automatic test record for the SOC Lateral Movement Analyzer.

Run:   python tests.py
Output: a PASS/FAIL table on screen and results/test_results.md
"""

import os

from network import (Network, NetworkError, build_default_network,
                     build_large_network, load_network, normalize_name)
from search import bfs_path, ucs_path, bfs_reachable

HERE = os.path.dirname(os.path.abspath(__file__))
NET_DIR = os.path.join(HERE, "networks")
RESULTS = []          # (id, category, name, expected, actual, passed)


def record(tid, category, name, expected, actual, passed):
    RESULTS.append((tid, category, name, expected, actual, passed))


def expect_error(func):
    """Return the error message if func raises NetworkError, else None."""
    try:
        func()
    except NetworkError as e:
        return str(e)
    return None


def all_simple_path_costs(net, start, goal):
    """Brute force: cost of every simple path (only for small networks).
    Used to prove that UCS really returns the cheapest path."""
    costs = []

    def dfs(node, visited, cost):
        if node == goal:
            costs.append(cost)
            return
        for nxt, c in net.neighbours(node):
            if nxt not in visited:
                visited.add(nxt)
                dfs(nxt, visited, cost + c)
                visited.remove(nxt)

    dfs(start, {start}, 0)
    return costs


def run_tests():
    net = build_default_network()

    # ---------------- NORMAL CASES ----------------
    r = ucs_path(net, "PC-01", "PC-02")
    record("T1", "Normal", "Direct connection PC-01 -> PC-02",
           "PC-01 -> PC-02, cost 3", r.path_text() + ", cost " + str(r.cost),
           r.path == ["PC-01", "PC-02"] and r.cost == 3)

    b = bfs_path(net, "PC-01", "DC-01")
    u = ucs_path(net, "PC-01", "DC-01")
    record("T2", "Normal", "Multiple paths PC-01 -> DC-01 (BFS)",
           "PC-01 -> PC-02 -> DC-01, cost 9", b.path_text() + ", cost " + str(b.cost),
           b.path == ["PC-01", "PC-02", "DC-01"] and b.cost == 9)
    record("T3", "Normal", "Multiple paths PC-01 -> DC-01 (UCS)",
           "PC-01 -> PC-03 -> PC-04 -> DC-01, cost 6", u.path_text() + ", cost " + str(u.cost),
           u.path == ["PC-01", "PC-03", "PC-04", "DC-01"] and u.cost == 6)

    reach = bfs_reachable(net, "PC-01")
    record("T4", "Normal", "Attack scope from PC-01",
           "8 reachable, PC-05/PC-06 not reachable",
           str(len(reach)) + " reachable, PC-05 in scope: " + str("PC-05" in reach),
           len(reach) == 8 and "PC-05" not in reach and "PC-06" not in reach)

    s = load_network(os.path.join(NET_DIR, "sample_network.txt"))
    u2 = ucs_path(s, "PC-10", "DC-02")
    record("T5", "Normal", "Network loaded from file PC-10 -> DC-02 (UCS)",
           "cost 11", u2.path_text() + ", cost " + str(u2.cost), u2.cost == 11)

    # ---------------- DIFFICULT CASES ----------------
    r = ucs_path(net, "PC-01", "PC-05")
    record("T6", "Difficult", "No path PC-01 -> PC-05 (separate segment)",
           "No path found (no crash)", r.path_text() + ", states checked " + str(r.states_checked),
           not r.found and r.states_checked == 9)

    r = ucs_path(net, "PC-01", "DC-01")
    record("T7", "Difficult", "Repeated states in a network with loops",
           "search ends, repeated states skipped",
           "skipped " + str(r.repeated_skipped) + ", checked " + str(r.states_checked),
           r.found and r.repeated_skipped > 0 and r.states_checked <= len(net))

    ok = True
    for a in net.devices():
        for g in net.devices():
            if a == g:
                continue
            costs = all_simple_path_costs(net, a, g)
            res = ucs_path(net, a, g)
            if costs:
                ok = ok and res.found and res.cost == min(costs)
            else:
                ok = ok and not res.found
    record("T8", "Difficult", "UCS optimal for ALL 110 device pairs",
           "UCS cost = brute-force minimum", "all pairs match" if ok else "mismatch", ok)

    big = build_large_network(200)
    b = bfs_path(big, "PC-001", "DC-01")
    u = ucs_path(big, "PC-001", "DC-01")
    record("T9", "Difficult", "Large network (200 devices) PC-001 -> DC-01",
           "both find a path, UCS cost <= BFS cost",
           "BFS cost " + str(b.cost) + " / UCS cost " + str(u.cost) +
           " (" + str(u.states_checked) + " states)",
           b.found and u.found and u.cost <= b.cost)

    r = ucs_path(net, "PC-01", "PC-01")
    record("T10", "Difficult", "Start equals target",
           "path of length 0", r.path_text() + ", length " + str(r.hops),
           r.path == ["PC-01"] and r.hops == 0)

    # ---------------- WRONG INPUT CASES ----------------
    msg = expect_error(lambda: net.validate_device("SERVER-99", "target device"))
    record("T11", "Invalid", "Unknown device name 'SERVER-99'",
           "clear error message", (msg or "NO ERROR")[:45] + "...", msg is not None)

    msg = expect_error(lambda: net.validate_device("   ", "start device"))
    record("T12", "Invalid", "Empty input", "error: please enter a name",
           msg or "NO ERROR", msg is not None)

    name = net.validate_device("pc01")
    record("T13", "Invalid", "Lower case / missing dash 'pc01'",
           "accepted as PC-01", name, name == "PC-01" and normalize_name(" pc_02 ") == "PC-02")

    msg = expect_error(lambda: load_network(os.path.join(NET_DIR, "broken_network.txt")))
    record("T14", "Invalid", "Network file with negative cost",
           "load rejected with line number", msg or "NO ERROR",
           msg is not None and "Line 3" in msg)

    msg = expect_error(lambda: load_network(os.path.join(NET_DIR, "missing.txt")))
    record("T15", "Invalid", "Network file that does not exist",
           "error, program keeps running", msg or "NO ERROR", msg is not None)

    t = Network()
    m1 = expect_error(lambda: t.add_connection("PC-01", "PC-01", 2))
    m2 = expect_error(lambda: t.add_connection("PC-01", "PC-02", "abc"))
    record("T16", "Invalid", "Self-connection and non-numeric cost",
           "both rejected", ("rejected" if m1 else "accepted") + " / " +
           ("rejected" if m2 else "accepted"), m1 is not None and m2 is not None)


def write_report():
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    path = os.path.join(HERE, "results", "test_results.md")
    passed = sum(1 for r in RESULTS if r[5])
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Test Results - SOC Lateral Movement Analyzer\n\n")
        f.write("Passed **" + str(passed) + " / " + str(len(RESULTS)) + "** tests.\n\n")
        f.write("| ID | Category | Test | Expected | Actual | Result |\n")
        f.write("|---|---|---|---|---|---|\n")
        for tid, cat, name, exp, act, ok in RESULTS:
            f.write("| " + " | ".join([tid, cat, name, exp, act.replace("|", "/"),
                                      "PASS" if ok else "FAIL"]) + " |\n")
    return path


if __name__ == "__main__":
    run_tests()
    print("ID   Category   Result  Test")
    print("-" * 70)
    for tid, cat, name, exp, act, ok in RESULTS:
        print(tid.ljust(5) + cat.ljust(11) + ("PASS" if ok else "FAIL").ljust(8) + name)
        if not ok:
            print("      expected: " + exp)
            print("      actual  : " + act)
    passed = sum(1 for r in RESULTS if r[5])
    print("-" * 70)
    print("Passed " + str(passed) + " / " + str(len(RESULTS)))
    print("Saved: " + write_report())
