"""
main.py
SOC Lateral Movement & Attack Scope Analyzer - command line version.

Run:
    python main.py            -> interactive menu
    python main.py --demo     -> runs the three Phase 1 examples automatically
"""

import sys

from network import (Network, NetworkError, build_default_network,
                     load_network, device_type, is_critical)
from search import bfs_reachable, run, compare

LINE = "=" * 64


# ---------------------------------------------------------------------- #
# printing helpers
# ---------------------------------------------------------------------- #
def show_network(net):
    print(LINE)
    print("NETWORK: " + net.name + "  (" + str(len(net)) + " devices, " +
          str(len(net.edges())) + " connections)")
    print(LINE)
    for d in net.devices():
        links = ", ".join(n + "(" + str(c) + ")" for n, c in net.neighbours(d))
        tag = " [CRITICAL]" if is_critical(d) else ""
        print("  " + d.ljust(8) + " " + device_type(d).ljust(18) + tag)
        print("           links: " + (links if links else "none (isolated)"))
    print()


def show_scope(net, start):
    reach = bfs_reachable(net, start)
    print(LINE)
    print("ATTACK SCOPE from compromised device " + start)
    print(LINE)
    if not reach:
        print("  No other device can be reached from " + start + ".")
        return
    by_hops = {}
    for d, h in reach.items():
        by_hops.setdefault(h, []).append(d)
    for h in sorted(by_hops):
        print("  " + str(h) + " hop(s): " + ", ".join(sorted(by_hops[h])))
    crit = sorted(d for d in reach if is_critical(d))
    unreachable = sorted(d for d in net.devices() if d not in reach and d != start)
    print()
    print("  Reachable devices : " + str(len(reach)) + " of " + str(len(net) - 1))
    print("  Critical at risk  : " + (", ".join(crit) if crit else "none"))
    print("  Not reachable     : " + (", ".join(unreachable) if unreachable else "none"))
    print()


def print_table(results):
    head = ["Algorithm", "Path", "Length", "Cost", "States", "Runtime(ms)"]
    rows = []
    for r in results:
        rows.append([r.algorithm, r.path_text(),
                     str(r.hops) if r.found else "-",
                     str(r.cost) if r.found else "-",
                     str(r.states_checked), format(r.runtime_ms, ".4f")])
    widths = [max(len(head[i]), max(len(row[i]) for row in rows)) for i in range(len(head))]
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(sep)
    print("| " + " | ".join(head[i].ljust(widths[i]) for i in range(len(head))) + " |")
    print(sep)
    for row in rows:
        print("| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(row))) + " |")
    print(sep)


def explain_comparison(bfs, ucs):
    if not bfs.found:
        print("  Neither algorithm found a path: the target is in a different, "
              "unconnected part of the network.")
    elif bfs.path == ucs.path:
        print("  Both algorithms chose the same path.")
    else:
        print("  BFS chose the route with fewer connections (" + str(bfs.hops) +
              " hops, cost " + str(bfs.cost) + ").")
        print("  UCS chose the cheaper route (" + str(ucs.hops) + " hops, cost " +
              str(ucs.cost) + ") - " + str(bfs.cost - ucs.cost) + " lower.")
    print()


# ---------------------------------------------------------------------- #
# input helpers (handle wrong input without crashing)
# ---------------------------------------------------------------------- #
def ask(prompt):
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit("Bye.")


def ask_device(net, role):
    while True:
        text = ask("Enter " + role + " (or 'list', 'back'): ").strip()
        if text.lower() == "back":
            return None
        if text.lower() == "list":
            print("  " + ", ".join(net.devices()))
            continue
        try:
            return net.validate_device(text, role)
        except NetworkError as e:
            print("  ! " + str(e))


def ask_start_goal(net):
    start = ask_device(net, "compromised (start) device")
    if start is None:
        return None, None
    goal = ask_device(net, "target device")
    if goal is None:
        return None, None
    if start == goal:
        print("  ! Start and target are the same device - nothing to search.")
        return None, None
    return start, goal


# ---------------------------------------------------------------------- #
# menu
# ---------------------------------------------------------------------- #
MENU = """
---------------- SOC Lateral Movement Analyzer ----------------
 1) Show network
 2) Attack scope - reachable devices (BFS)
 3) Find path with UCS (lowest cost)
 4) Find path with BFS (fewest connections)
 5) Compare BFS vs UCS
 6) Load network from file
 7) Reset to default network
 0) Exit
---------------------------------------------------------------"""


def main_menu():
    net = build_default_network()
    print("Loaded: " + net.name)
    while True:
        print(MENU)
        choice = ask("Choose an option: ").strip()
        if choice == "1":
            show_network(net)
        elif choice == "2":
            start = ask_device(net, "compromised (start) device")
            if start:
                show_scope(net, start)
        elif choice in ("3", "4"):
            start, goal = ask_start_goal(net)
            if start:
                res = run(net, "UCS" if choice == "3" else "BFS", start, goal)
                print(res.summary())
        elif choice == "5":
            start, goal = ask_start_goal(net)
            if start:
                bfs, ucs = compare(net, start, goal, repeat=50)
                print_table([bfs, ucs])
                explain_comparison(bfs, ucs)
        elif choice == "6":
            name = ask("File name (e.g. networks/sample_network.txt): ").strip()
            try:
                net = load_network(name)
                print("  Loaded " + str(len(net)) + " devices.")
            except NetworkError as e:
                print("  ! Could not load network: " + str(e))
        elif choice == "7":
            net = build_default_network()
            print("  Default network restored.")
        elif choice == "0":
            print("Bye.")
            break
        else:
            print("  ! Invalid option '" + choice + "'. Please enter a number 0-7.")


def demo():
    net = build_default_network()
    show_network(net)
    show_scope(net, "PC-01")
    for title, s, g in [("Example 1 - Direct connection", "PC-01", "PC-02"),
                        ("Example 2 - Multiple paths", "PC-01", "DC-01"),
                        ("Example 3 - No available path", "PC-01", "PC-05")]:
        print(LINE)
        print(title + ":  " + s + " -> " + g)
        print(LINE)
        bfs, ucs = compare(net, s, g, repeat=50)
        print_table([bfs, ucs])
        explain_comparison(bfs, ucs)
    print(LINE)
    print("Invalid input example: 'SERVER-99'")
    try:
        net.validate_device("SERVER-99", "target device")
    except NetworkError as e:
        print("  ! " + str(e))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        main_menu()
