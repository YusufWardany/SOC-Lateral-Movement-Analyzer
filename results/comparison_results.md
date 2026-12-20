# BFS vs UCS Comparison

Runtime is the average of 200 runs.

| ID | Network | Start -> Goal | Alg | Path | Length | Cost | States checked | Runtime (ms) |
|---|---|---|---|---|---|---|---|---|
| S1 | Default | PC-01 -> PC-02 | BFS | PC-01 -> PC-02 | 1 | 3 | 1 | 0.0008 |
| S1 | Default | PC-01 -> PC-02 | UCS | PC-01 -> PC-02 | 1 | 3 | 3 | 0.0018 |
| S2 | Default | PC-01 -> DC-01 | BFS | PC-01 -> PC-02 -> DC-01 | 2 | 9 | 2 | 0.0015 |
| S2 | Default | PC-01 -> DC-01 | UCS | PC-01 -> PC-03 -> PC-04 -> DC-01 | 3 | 6 | 5 | 0.0034 |
| S3 | Default | PC-01 -> DB-01 | BFS | PC-01 -> PC-02 -> DC-01 -> DB-01 | 3 | 14 | 4 | 0.0024 |
| S3 | Default | PC-01 -> DB-01 | UCS | PC-01 -> PC-03 -> PC-04 -> DC-01 -> DB-01 | 4 | 11 | 9 | 0.0066 |
| S4 | Default | PC-03 -> MAIL-01 | BFS | PC-03 -> PC-04 -> DC-01 -> MAIL-01 | 3 | 7 | 5 | 0.0034 |
| S4 | Default | PC-03 -> MAIL-01 | UCS | PC-03 -> PC-04 -> DC-01 -> MAIL-01 | 3 | 7 | 7 | 0.0051 |
| S5 | Default | PC-01 -> PC-05 | BFS | No path found | - | - | 9 | 0.0046 |
| S5 | Default | PC-01 -> PC-05 | UCS | No path found | - | - | 9 | 0.0068 |
| S6 | File | PC-10 -> DC-02 | BFS | PC-10 -> PC-11 -> FS-02 -> DC-02 | 3 | 13 | 4 | 0.0027 |
| S6 | File | PC-10 -> DC-02 | UCS | PC-10 -> PC-11 -> PC-13 -> FS-02 -> DC-02 | 4 | 11 | 6 | 0.0053 |
| S7 | Large-200 | PC-001 -> DC-01 | BFS | PC-001 -> PC-002 -> PC-199 -> DC-01 | 3 | 20 | 10 | 0.0118 |
| S7 | Large-200 | PC-001 -> DC-01 | UCS | PC-001 -> PC-114 -> PC-113 -> PC-112 -> PC-175 -> DC-01 | 5 | 13 | 56 | 0.1037 |
| S8 | Large-200 | PC-050 -> PC-150 | BFS | PC-050 -> PC-151 -> PC-150 | 2 | 13 | 9 | 0.0104 |
| S8 | Large-200 | PC-050 -> PC-150 | UCS | PC-050 -> PC-151 -> PC-150 | 2 | 13 | 75 | 0.1326 |

Total cost (paths found): BFS 79, UCS 64

Total states checked: BFS 44, UCS 170
