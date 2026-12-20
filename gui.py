"""
gui.py  (Bonus)
Graphical interface for the SOC Lateral Movement & Attack Scope Analyzer.

Run:   python gui.py

How to use:
  * Choose the compromised device and the target from the lists
    (or LEFT-click a device = start, RIGHT-click a device = target).
  * "Find Path" runs the selected algorithm and highlights the route.
  * "Compare BFS vs UCS" runs both, draws both routes and fills the table.
  * "Attack Scope" colours every device the attacker can reach.
  * "Animate Search" shows the order in which the algorithm checks devices.
  * "Load Network" opens a network text file (see networks/sample_network.txt).

Uses only tkinter, which comes with Python.
"""

import math
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from network import (NetworkError, build_default_network, load_network,
                     device_type, is_critical)
from search import run, compare, bfs_reachable

# ---------------- colours (dark SOC theme) ----------------
BG = "#0f1720"
PANEL = "#16212c"
CARD = "#1d2a37"
TEXT = "#e6edf3"
MUTED = "#8b9bab"
EDGE = "#3a4b5c"
BFS_COLOR = "#f0a830"
UCS_COLOR = "#ff5c5c"
SCOPE_COLOR = "#e8c547"
START_COLOR = "#ff3b3b"
TARGET_COLOR = "#3bc4ff"
VISIT_COLOR = "#7d5cff"
NODE_COLORS = {"PC": "#2f7d5b", "DC": "#9b3fd1", "FS": "#c0662b",
               "DB": "#c0392b", "WEB": "#2b6cc0", "MAIL": "#2b9fa8"}
R = 24          # node radius


class AnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SOC Lateral Movement & Attack Scope Analyzer")
        self.root.configure(bg=BG)
        self.root.geometry("1300x820")
        self.root.minsize(1100, 680)

        self.net = build_default_network()
        self.pos = {}
        self.highlight = {}        # edge (a,b) -> colour
        self.node_fill = {}        # device -> override colour
        self.anim_job = None

        self._style()
        self._build_layout()
        self.reset_network(self.net)

    # ------------------------------------------------------------ #
    # layout
    # ------------------------------------------------------------ #
    def _style(self):
        s = ttk.Style()
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure("TCombobox", fieldbackground=CARD, background=CARD,
                    foreground=TEXT, arrowcolor=TEXT)
        s.configure("Treeview", background=CARD, fieldbackground=CARD,
                    foreground=TEXT, rowheight=24, font=("Segoe UI", 9))
        s.configure("Treeview.Heading", background=PANEL, foreground=TEXT,
                    font=("Segoe UI", 9, "bold"))

    def _button(self, parent, text, cmd, color="#2a6fdb"):
        b = tk.Button(parent, text=text, command=cmd, bg=color, fg="white",
                      activebackground=color, activeforeground="white",
                      relief="flat", font=("Segoe UI", 10, "bold"),
                      padx=8, pady=4, cursor="hand2")
        b.pack(fill="x", pady=3)
        return b

    def _label(self, parent, text, size=10, bold=False, color=TEXT):
        lbl = tk.Label(parent, text=text, bg=PANEL, fg=color, anchor="w",
                       font=("Segoe UI", size, "bold" if bold else "normal"))
        lbl.pack(fill="x")
        return lbl

    def _build_layout(self):
        # header
        head = tk.Frame(self.root, bg=BG)
        head.pack(fill="x", padx=14, pady=(10, 4))
        tk.Label(head, text="SOC Lateral Movement & Attack Scope Analyzer",
                 bg=BG, fg=TEXT, font=("Segoe UI", 16, "bold")).pack(side="left")
        self.net_label = tk.Label(head, text="", bg=BG, fg=MUTED,
                                  font=("Segoe UI", 10))
        self.net_label.pack(side="right")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=4)

        # ---- left: controls ----
        side = tk.Frame(body, bg=PANEL, width=270, padx=14, pady=12)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        self._label(side, "Compromised device (start)", bold=True)
        self.start_var = tk.StringVar()
        self.start_box = ttk.Combobox(side, textvariable=self.start_var)
        self.start_box.pack(fill="x", pady=(2, 8))

        self._label(side, "Target device", bold=True)
        self.goal_var = tk.StringVar()
        self.goal_box = ttk.Combobox(side, textvariable=self.goal_var)
        self.goal_box.pack(fill="x", pady=(2, 8))

        self._label(side, "Algorithm", bold=True)
        self.alg_var = tk.StringVar(value="UCS")
        for val, txt in (("UCS", "UCS - lowest total cost"),
                         ("BFS", "BFS - fewest connections")):
            tk.Radiobutton(side, text=txt, variable=self.alg_var, value=val,
                           bg=PANEL, fg=TEXT, selectcolor=CARD,
                           activebackground=PANEL, activeforeground=TEXT,
                           font=("Segoe UI", 10), highlightthickness=0,
                           bd=0).pack(anchor="w")

        tk.Frame(side, bg=PANEL, height=8).pack()
        self._button(side, "Find Path", self.find_path, "#c0392b")
        self._button(side, "Compare BFS vs UCS", self.compare_algorithms, "#8e44ad")
        self._button(side, "Attack Scope", self.attack_scope, "#b7950b")
        self._button(side, "Animate Search", self.animate, "#2a6fdb")
        tk.Frame(side, bg=PANEL, height=6).pack()
        self._button(side, "Load Network File", self.load_file, "#34495e")
        self._button(side, "Reset Default Network",
                     lambda: self.reset_network(build_default_network()), "#34495e")
        self._button(side, "Clear Highlights", self.clear, "#34495e")

        tk.Frame(side, bg=PANEL, height=8).pack()
        self._label(side, "Tip: left-click = start, right-click = target",
                    size=9, color=MUTED)
        self._legend(side)

        # ---- right: canvas + results ----
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self.canvas = tk.Canvas(right, bg="#0b1219", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<Button-1>", lambda e: self.on_click(e, "start"))
        self.canvas.bind("<Button-3>", lambda e: self.on_click(e, "goal"))
        self.canvas.bind("<Button-2>", lambda e: self.on_click(e, "goal"))  # macOS

        bottom = tk.Frame(right, bg=BG)
        bottom.pack(fill="x", pady=(8, 0))

        cols = ("alg", "path", "length", "cost", "states", "runtime")
        self.table = ttk.Treeview(bottom, columns=cols, show="headings", height=4)
        widths = (70, 310, 60, 50, 115, 100)
        names = ("Algorithm", "Path", "Length", "Cost", "States checked", "Runtime (ms)")
        for c, w, n in zip(cols, widths, names):
            self.table.heading(c, text=n)
            self.table.column(c, width=w, anchor="w" if c == "path" else "center")
        self.table.pack(side="left", fill="x", expand=True)

        self.info = tk.Text(bottom, height=7, width=50, bg=CARD, fg=TEXT,
                            relief="flat", font=("Consolas", 9), wrap="word",
                            padx=8, pady=6)
        self.info.pack(side="left", fill="both", padx=(8, 0))

        self.status = tk.Label(self.root, text="Ready", bg=PANEL, fg=MUTED,
                               anchor="w", font=("Segoe UI", 9), padx=10)
        self.status.pack(fill="x", side="bottom")

    def _legend(self, parent):
        box = tk.Frame(parent, bg=PANEL)
        box.pack(fill="x", pady=(8, 0))
        items = [("Workstation", NODE_COLORS["PC"]), ("Domain Controller", NODE_COLORS["DC"]),
                 ("File / DB server", NODE_COLORS["DB"]), ("Web / Mail", NODE_COLORS["WEB"]),
                 ("BFS path", BFS_COLOR), ("UCS path", UCS_COLOR),
                 ("Reachable (scope)", SCOPE_COLOR)]
        for txt, col in items:
            row = tk.Frame(box, bg=PANEL)
            row.pack(fill="x")
            tk.Canvas(row, width=14, height=14, bg=col, highlightthickness=0).pack(side="left", pady=2)
            tk.Label(row, text=" " + txt, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9)).pack(side="left")

    # ------------------------------------------------------------ #
    # drawing
    # ------------------------------------------------------------ #
    def compute_positions(self):
        """Use saved positions if every device has one, otherwise a circle."""
        devs = self.net.devices()
        w = max(self.canvas.winfo_width(), 400)
        h = max(self.canvas.winfo_height(), 300)
        if devs and all(d in self.net.positions for d in devs):
            xs = [self.net.positions[d][0] for d in devs]
            ys = [self.net.positions[d][1] for d in devs]
            minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
            sx = (w - 6 * R) / max(maxx - minx, 1)
            sy = (h - 5 * R) / max(maxy - miny, 1)
            sc = min(sx, sy)
            ox = (w - (maxx - minx) * sc) / 2
            oy = (h - (maxy - miny) * sc) / 2
            self.pos = {d: (ox + (self.net.positions[d][0] - minx) * sc,
                            oy + (self.net.positions[d][1] - miny) * sc) for d in devs}
        else:
            cx, cy = w / 2, h / 2
            rad = min(w, h) / 2 - 2 * R
            n = max(len(devs), 1)
            self.pos = {d: (cx + rad * math.cos(2 * math.pi * i / n - math.pi / 2),
                            cy + rad * math.sin(2 * math.pi * i / n - math.pi / 2))
                        for i, d in enumerate(devs)}

    def draw(self):
        c = self.canvas
        c.delete("all")
        self.compute_positions()
        small = len(self.net) > 40
        r = 6 if small else R

        # edges
        for a, b, cost in self.net.edges():
            x1, y1 = self.pos[a]
            x2, y2 = self.pos[b]
            col = self.highlight.get((a, b)) or self.highlight.get((b, a))
            c.create_line(x1, y1, x2, y2, fill=col or EDGE,
                          width=5 if col else 2, capstyle="round")
            if not small:
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                c.create_oval(mx - 11, my - 11, mx + 11, my + 11,
                              fill="#0b1219", outline=col or EDGE)
                c.create_text(mx, my, text=str(cost), fill=TEXT,
                              font=("Segoe UI", 9, "bold"))

        # nodes
        start, goal = self.start_var.get(), self.goal_var.get()
        for d in self.net.devices():
            x, y = self.pos[d]
            fill = self.node_fill.get(d) or NODE_COLORS.get(d.split("-")[0], "#555")
            outline, width = "#0b1219", 2
            if d == start:
                outline, width = START_COLOR, 4
            elif d == goal:
                outline, width = TARGET_COLOR, 4
            c.create_oval(x - r, y - r, x + r, y + r, fill=fill,
                          outline=outline, width=width)
            if not small:
                if is_critical(d):
                    c.create_text(x + r - 2, y - r + 2, text="★", fill="#ffd54a",
                                  font=("Segoe UI", 11, "bold"))
                light = fill in (SCOPE_COLOR, BFS_COLOR)
                c.create_text(x, y, text=d.split("-")[0],
                              fill="#1a1a1a" if light else "white",
                              font=("Segoe UI", 8, "bold"))
                c.create_text(x, y + r + 11, text=d, fill=TEXT,
                              font=("Segoe UI", 9, "bold"))
                if d == start:
                    c.create_text(x, y - r - 10, text="COMPROMISED",
                                  fill=START_COLOR, font=("Segoe UI", 8, "bold"))
                elif d == goal:
                    c.create_text(x, y - r - 10, text="TARGET",
                                  fill=TARGET_COLOR, font=("Segoe UI", 8, "bold"))

    # ------------------------------------------------------------ #
    # helpers
    # ------------------------------------------------------------ #
    def reset_network(self, net):
        self.stop_animation()
        self.net = net
        devs = net.devices()
        self.start_box["values"] = devs
        self.goal_box["values"] = devs
        pcs = [d for d in devs if d.startswith("PC")]
        self.start_var.set("PC-01" if "PC-01" in devs else (pcs[0] if pcs else devs[0]))
        crit = [d for d in devs if d.startswith("DC")]
        self.goal_var.set(crit[0] if crit else devs[-1])
        self.net_label.config(text=net.name.replace("\\", "/").split("/")[-1] + "  |  " + str(len(net)) + " devices, " +
                              str(len(net.edges())) + " connections")
        self.clear()

    def clear(self):
        self.stop_animation()
        self.highlight = {}
        self.node_fill = {}
        for row in self.table.get_children():
            self.table.delete(row)
        self.write_info("")
        self.draw()
        self.set_status("Ready")

    def write_info(self, text):
        self.info.config(state="normal")
        self.info.delete("1.0", "end")
        self.info.insert("end", text)
        self.info.config(state="disabled")

    def set_status(self, text):
        self.status.config(text=text)

    def get_inputs(self, need_goal=True):
        try:
            s = self.net.validate_device(self.start_var.get(), "start device")
            self.start_var.set(s)
            if not need_goal:
                return s, None
            g = self.net.validate_device(self.goal_var.get(), "target device")
            self.goal_var.set(g)
        except NetworkError as e:
            messagebox.showerror("Invalid input", str(e))
            return None, None
        if s == g:
            messagebox.showwarning("Invalid input",
                                   "Start and target are the same device.")
            return None, None
        return s, g

    def mark_path(self, path, color):
        for i in range(len(path) - 1):
            self.highlight[(path[i], path[i + 1])] = color

    def add_row(self, r):
        self.table.insert("", "end", values=(
            r.algorithm, r.path_text(),
            r.hops if r.found else "-", r.cost if r.found else "-",
            r.states_checked, format(r.runtime_ms, ".4f")))

    def on_click(self, event, which):
        for d, (x, y) in self.pos.items():
            if (event.x - x) ** 2 + (event.y - y) ** 2 <= (R + 4) ** 2:
                (self.start_var if which == "start" else self.goal_var).set(d)
                self.set_status(("Start" if which == "start" else "Target") +
                                " set to " + d + " (" + device_type(d) + ")")
                self.draw()
                return

    # ------------------------------------------------------------ #
    # actions
    # ------------------------------------------------------------ #
    def find_path(self):
        s, g = self.get_inputs()
        if not s:
            return
        self.clear()
        res = run(self.net, self.alg_var.get(), s, g)
        self.add_row(res)
        if res.found:
            self.mark_path(res.path, UCS_COLOR if res.algorithm == "UCS" else BFS_COLOR)
            self.write_info(res.algorithm + " result\n\nPath: " + res.path_text() +
                            "\nConnections: " + str(res.hops) +
                            "\nTotal cost: " + str(res.cost) +
                            "\nStates checked: " + str(res.states_checked))
            self.set_status(res.algorithm + ": path found, cost " + str(res.cost))
        else:
            self.write_info("NO PATH FOUND\n\n" + g + " cannot be reached from " + s +
                            ".\nThe two devices are in separate network segments.")
            self.set_status(res.algorithm + ": no path found")
            messagebox.showinfo("No path", "No path found from " + s + " to " + g + ".")
        self.draw()

    def compare_algorithms(self):
        s, g = self.get_inputs()
        if not s:
            return
        self.clear()
        bfs, ucs = compare(self.net, s, g, repeat=50)
        self.add_row(bfs)
        self.add_row(ucs)
        if not bfs.found:
            self.write_info("Neither algorithm found a path.\n" + g +
                            " is not connected to " + s + ".")
            self.set_status("Compare: no path")
        else:
            self.mark_path(bfs.path, BFS_COLOR)
            self.mark_path(ucs.path, UCS_COLOR)    # UCS drawn on top
            if bfs.path == ucs.path:
                msg = "Both algorithms chose the same path (cost " + str(ucs.cost) + ")."
            else:
                msg = ("BFS: " + str(bfs.hops) + " hops, cost " + str(bfs.cost) +
                       "\nUCS: " + str(ucs.hops) + " hops, cost " + str(ucs.cost) +
                       "\n\nUCS saves " + str(bfs.cost - ucs.cost) +
                       " cost units but checks " + str(ucs.states_checked) +
                       " states vs " + str(bfs.states_checked) + " for BFS.")
            self.write_info("BFS vs UCS\n\n" + msg)
            self.set_status("Compare finished (orange = BFS, red = UCS)")
        self.draw()

    def attack_scope(self):
        s, _ = self.get_inputs(need_goal=False)
        if not s:
            return
        self.clear()
        reach = bfs_reachable(self.net, s)
        for d in self.net.devices():
            if d in reach:
                self.node_fill[d] = SCOPE_COLOR
            elif d != s:
                self.node_fill[d] = "#3a3f46"
        for a, b, _c in self.net.edges():
            if (a in reach or a == s) and (b in reach or b == s):
                self.highlight[(a, b)] = "#6b5a1e"
        crit = sorted(d for d in reach if is_critical(d))
        safe = sorted(d for d in self.net.devices() if d not in reach and d != s)
        self.write_info("ATTACK SCOPE from " + s + "\n\nReachable: " + str(len(reach)) +
                        " of " + str(len(self.net) - 1) +
                        "\nCritical at risk: " + (", ".join(crit) or "none") +
                        "\nNot reachable: " + (", ".join(safe) or "none"))
        self.set_status("Attack scope: " + str(len(reach)) + " device(s) reachable from " + s)
        self.draw()

    def animate(self):
        s, g = self.get_inputs()
        if not s:
            return
        self.clear()
        res = run(self.net, self.alg_var.get(), s, g)
        order = res.expansion_order
        self.set_status("Animating " + res.algorithm + " ...")

        def step(i):
            if i < len(order):
                self.node_fill[order[i]] = VISIT_COLOR
                self.write_info(res.algorithm + " checking states...\n\nStep " +
                                str(i + 1) + ": " + order[i] +
                                "\n\nOrder: " + ", ".join(order[:i + 1]))
                self.draw()
                self.anim_job = self.root.after(600, step, i + 1)
            else:
                self.anim_job = None
                self.add_row(res)
                if res.found:
                    self.mark_path(res.path, UCS_COLOR if res.algorithm == "UCS" else BFS_COLOR)
                    self.set_status(res.algorithm + " done: " + res.path_text())
                else:
                    self.set_status(res.algorithm + " done: no path found")
                self.draw()

        step(0)

    def stop_animation(self):
        if self.anim_job is not None:
            self.root.after_cancel(self.anim_job)
            self.anim_job = None

    def load_file(self):
        name = filedialog.askopenfilename(
            title="Open network file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not name:
            return
        try:
            self.reset_network(load_network(name))
            self.set_status("Loaded " + name)
        except NetworkError as e:
            messagebox.showerror("Could not load network", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    AnalyzerApp(root)
    root.mainloop()
