"""
search.py
Search algorithms used by the SOC Lateral Movement Analyzer.

  * bfs_reachable(...)  -> all devices an attacker could reach (attack scope)
  * bfs_path(...)       -> path with the FEWEST connections (hops)
  * ucs_path(...)       -> path with the LOWEST total cost  (main algorithm)

Every search function returns a SearchResult object that stores:
  path, total cost, number of hops, states checked (expanded),
  states generated, repeated states skipped and runtime.

Only the Python standard library is used:
  collections.deque  -> FIFO queue for BFS
  heapq              -> priority queue for UCS
  time               -> runtime measurement
"""

from collections import deque
import heapq
import time


class SearchResult:
    def __init__(self, algorithm, start, goal):
        self.algorithm = algorithm
        self.start = start
        self.goal = goal
        self.path = []              # empty list = no path found
        self.cost = None
        self.hops = None
        self.states_checked = 0     # nodes taken from the frontier and expanded
        self.states_generated = 0   # nodes added to the frontier
        self.repeated_skipped = 0   # repeated states that were ignored
        self.expansion_order = []   # order of expanded nodes (used by the GUI)
        self.runtime_ms = 0.0

    @property
    def found(self):
        return len(self.path) > 0

    def path_text(self):
        if not self.found:
            return "No path found"
        return " -> ".join(self.path)

    def summary(self):
        lines = ["[" + self.algorithm + "] " + self.start + " -> " + self.goal]
        if self.found:
            lines.append("  Path          : " + self.path_text())
            lines.append("  Path length   : " + str(self.hops) + " connection(s)")
            lines.append("  Total cost    : " + str(self.cost))
        else:
            lines.append("  Result        : NO PATH FOUND - " + self.goal +
                         " cannot be reached from " + self.start)
        lines.append("  States checked: " + str(self.states_checked))
        lines.append("  Runtime       : " + format(self.runtime_ms, ".4f") + " ms")
        return "\n".join(lines)


# ---------------------------------------------------------------------- #
# BFS - attack scope (all reachable devices)
# ---------------------------------------------------------------------- #
def bfs_reachable(network, start):
    """Return a dict {device: hops_from_start} for every reachable device
    (the start itself is not included)."""
    distance = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for nxt, _cost in network.neighbours(current):
            if nxt not in distance:          # repeated state -> skip
                distance[nxt] = distance[current] + 1
                queue.append(nxt)
    del distance[start]
    return distance


# ---------------------------------------------------------------------- #
# BFS - fewest hops
# ---------------------------------------------------------------------- #
def bfs_path(network, start, goal):
    result = SearchResult("BFS", start, goal)
    t0 = time.perf_counter()

    if start == goal:
        result.path = [start]
    else:
        parent = {start: None}               # also works as the visited set
        queue = deque([start])
        result.states_generated = 1
        found = False
        while queue and not found:
            current = queue.popleft()
            result.states_checked += 1
            result.expansion_order.append(current)
            for nxt, _cost in network.neighbours(current):
                if nxt in parent:
                    result.repeated_skipped += 1
                    continue
                parent[nxt] = current
                result.states_generated += 1
                if nxt == goal:              # goal test when generated
                    found = True
                    break
                queue.append(nxt)
        if found:
            result.path = _rebuild(parent, goal)

    result.runtime_ms = (time.perf_counter() - t0) * 1000
    _finish(network, result)
    return result


# ---------------------------------------------------------------------- #
# UCS - lowest total cost
# ---------------------------------------------------------------------- #
def ucs_path(network, start, goal):
    result = SearchResult("UCS", start, goal)
    t0 = time.perf_counter()

    counter = 0                               # tie-breaker for equal costs
    frontier = [(0, counter, start)]
    best_cost = {start: 0}
    parent = {start: None}
    explored = set()
    result.states_generated = 1

    while frontier:
        g, _, current = heapq.heappop(frontier)
        if current in explored:               # old/duplicate queue entry
            result.repeated_skipped += 1
            continue
        explored.add(current)
        result.states_checked += 1
        result.expansion_order.append(current)

        if current == goal:                   # goal test when expanded
            result.path = _rebuild(parent, goal)
            break

        for nxt, step in network.neighbours(current):
            if nxt in explored:
                result.repeated_skipped += 1
                continue
            new_cost = g + step
            if nxt not in best_cost or new_cost < best_cost[nxt]:
                best_cost[nxt] = new_cost
                parent[nxt] = current
                counter += 1
                heapq.heappush(frontier, (new_cost, counter, nxt))
                result.states_generated += 1
            else:
                result.repeated_skipped += 1

    result.runtime_ms = (time.perf_counter() - t0) * 1000
    _finish(network, result)
    return result


ALGORITHMS = {"BFS": bfs_path, "UCS": ucs_path}


def run(network, algorithm, start, goal):
    algorithm = algorithm.upper()
    if algorithm not in ALGORITHMS:
        raise ValueError("Unknown algorithm: " + algorithm)
    return ALGORITHMS[algorithm](network, start, goal)


def compare(network, start, goal, repeat=1):
    """Run BFS and UCS on the same problem.
    repeat > 1 runs each search several times and keeps the average runtime
    (makes very small runtimes more reliable)."""
    results = []
    for name in ("BFS", "UCS"):
        total = 0.0
        res = None
        for _ in range(max(1, repeat)):
            res = run(network, name, start, goal)
            total += res.runtime_ms
        res.runtime_ms = total / max(1, repeat)
        results.append(res)
    return results


# ---------------------------------------------------------------------- #
# helpers
# ---------------------------------------------------------------------- #
def _rebuild(parent, goal):
    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


def _finish(network, result):
    if result.found:
        result.hops = len(result.path) - 1
        result.cost = network.path_cost(result.path)
