"""Maze pathfinding demo: classical BFS vs Grover-style amplitude amplification.

Shown inside the Bits & Qubits tab, replacing the counter view until the
user clicks the Back button.
"""
import math
import tkinter as tk
from collections import deque
from tkinter import ttk

# 10 rows x 15 cols snake-style maze, guaranteed solvable.
MAZE = [
    "S..............",
    "##############.",
    "...............",
    ".##############",
    "...............",
    "##############.",
    "...............",
    ".##############",
    "...............",
    "..............E",
]

EXPLANATION_RO = (
    "De ce qubiții sunt mai rapizi decât biții în căutare?\n\n"
    "Un calculator clasic care folosește biți trebuie să verifice fiecare celulă, una câte una. "
    "Algoritmul BFS explorează vecinii pas cu pas: pentru N celule, în cel mai rău caz are nevoie "
    "de aproximativ N pași pentru a găsi drumul — complexitate O(N).\n\n"
    "Un calculator cuantic care folosește qubiți poate exista simultan într-o suprapunere a tuturor "
    "pozițiilor posibile din labirint. Algoritmul lui Grover folosește această suprapunere pentru a "
    "amplifica amplitudinea soluției corecte printr-un proces numit „amplificarea amplitudinii”. "
    "În loc de N pași, algoritmul cuantic găsește răspunsul în aproximativ √N pași — complexitate O(√N).\n\n"
    "Pentru un labirint cu 100 de celule deschise, BFS-ul clasic poate avea nevoie de ~100 de pași, "
    "în timp ce Grover ar avea nevoie de doar ~10 pași. Această accelerare cuadratică devine "
    "enormă pentru probleme de dimensiuni mari, cum sunt căutarea în baze de date neordonate, "
    "factorizarea sau simularea moleculelor."
)


class MazeFrame(ttk.Frame):
    def __init__(self, parent, on_back, sound):
        super().__init__(parent)
        self.on_back = on_back
        self.sound = sound
        self._parse_maze()
        self._running = False
        self._build_ui()
        self.bind("<Configure>", lambda _e: self._draw_maze())

    # -------------------------------------------------------------- setup
    def _parse_maze(self):
        self.rows = len(MAZE)
        self.cols = len(MAZE[0])
        self.grid = [[c for c in row] for row in MAZE]
        self.start = None
        self.end = None
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                if ch == "S":
                    self.start = (r, c)
                elif ch == "E":
                    self.end = (r, c)
        # Precompute BFS path for the Grover visualization.
        self.solution_path = self._compute_path()
        self.path_set = set(self.solution_path)
        self.open_cells = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if self.grid[r][c] != "#"
        ]

    def _compute_path(self):
        """Standard BFS path reconstruction."""
        prev = {self.start: None}
        q = deque([self.start])
        while q:
            cur = q.popleft()
            if cur == self.end:
                break
            r, c = cur
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < self.rows
                    and 0 <= nc < self.cols
                    and self.grid[nr][nc] != "#"
                    and (nr, nc) not in prev
                ):
                    prev[(nr, nc)] = cur
                    q.append((nr, nc))
        path = []
        node = self.end
        while node is not None:
            path.append(node)
            node = prev.get(node)
        path.reverse()
        return path

    # ----------------------------------------------------------------- UI
    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill=tk.X, padx=10, pady=(10, 4))
        ttk.Button(top, text="\u2190 Back", command=self._back).pack(side=tk.LEFT, padx=4)
        ttk.Label(top, text="Maze: Classical BFS vs Quantum Grover",
                  font=("Helvetica", 14, "bold")).pack(side=tk.LEFT, padx=14)

        ctrl = ttk.Frame(self)
        ctrl.pack(fill=tk.X, padx=10, pady=4)
        self.bfs_btn = ttk.Button(ctrl, text="Run Classical (BFS)", command=self._run_bfs)
        self.bfs_btn.pack(side=tk.LEFT, padx=4)
        self.grover_btn = ttk.Button(ctrl, text="Run Quantum (Grover)", command=self._run_grover)
        self.grover_btn.pack(side=tk.LEFT, padx=4)
        ttk.Button(ctrl, text="Reset", command=self._reset).pack(side=tk.LEFT, padx=4)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status_var, font=("Helvetica", 10, "italic")).pack(pady=2)

        self.canvas = tk.Canvas(self, bg="#0f0f14", highlightthickness=0, height=340)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        expl_frame = ttk.LabelFrame(self, text="Explicație (Romanian)", padding=8)
        expl_frame.pack(fill=tk.X, padx=10, pady=(6, 10))
        ttk.Label(
            expl_frame, text=EXPLANATION_RO, wraplength=920, justify="left"
        ).pack(anchor="w")

        # Per-cell visual state: "visited", "frontier", "path", or amplitude float
        self.cell_state = {}
        self._reset(silent=True)

    # -------------------------------------------------------------- draw
    def _cell_metrics(self):
        w = max(self.canvas.winfo_width(), 1)
        h = max(self.canvas.winfo_height(), 1)
        cell = max(8, min(w // self.cols, h // self.rows))
        grid_w = cell * self.cols
        grid_h = cell * self.rows
        x0 = (w - grid_w) // 2
        y0 = (h - grid_h) // 2
        return cell, x0, y0

    def _draw_maze(self):
        c = self.canvas
        c.delete("all")
        cell, x0, y0 = self._cell_metrics()
        for r in range(self.rows):
            for col in range(self.cols):
                ch = self.grid[r][col]
                x = x0 + col * cell
                y = y0 + r * cell
                if ch == "#":
                    fill = "#333340"
                else:
                    fill = self._cell_fill(r, col, ch)
                c.create_rectangle(x, y, x + cell, y + cell, fill=fill, outline="#1a1a22")
                if ch == "S":
                    c.create_text(x + cell / 2, y + cell / 2, text="S",
                                  fill="white", font=("Helvetica", max(8, cell // 2), "bold"))
                elif ch == "E":
                    c.create_text(x + cell / 2, y + cell / 2, text="E",
                                  fill="white", font=("Helvetica", max(8, cell // 2), "bold"))

    def _cell_fill(self, r, col, ch):
        state = self.cell_state.get((r, col))
        if state == "path":
            return "#2ad26a"
        if state == "frontier":
            return "#ffdb4b"
        if state == "visited":
            return "#4682e6"
        if isinstance(state, float):
            # Quantum amplitude visualization: green intensity.
            t = max(0.0, min(1.0, state))
            r_ = int(20 + t * 40)
            g_ = int(40 + t * 210)
            b_ = int(60 + t * 70)
            return f"#{r_:02x}{g_:02x}{b_:02x}"
        # Base colors
        if ch == "S":
            return "#1a7a1a"
        if ch == "E":
            return "#b00020"
        return "#1b1b26"

    # --------------------------------------------------------- controls
    def _back(self):
        self._running = False
        self.on_back()

    def _reset(self, silent=False):
        self._running = False
        self.cell_state = {}
        self.status_var.set("Ready")
        self.bfs_btn.state(["!disabled"])
        self.grover_btn.state(["!disabled"])
        self._draw_maze()

    def _lock_buttons(self):
        self.bfs_btn.state(["disabled"])
        self.grover_btn.state(["disabled"])

    def _unlock_buttons(self):
        self.bfs_btn.state(["!disabled"])
        self.grover_btn.state(["!disabled"])

    # --------------------------------------------------------- classical
    def _run_bfs(self):
        if self._running:
            return
        self._running = True
        self._lock_buttons()
        self.cell_state = {}
        self.status_var.set("Classical BFS: exploring cell by cell…")
        self._draw_maze()

        prev = {self.start: None}
        queue = deque([self.start])
        order = []
        while queue:
            cur = queue.popleft()
            order.append(cur)
            if cur == self.end:
                break
            r, c = cur
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < self.rows
                    and 0 <= nc < self.cols
                    and self.grid[nr][nc] != "#"
                    and (nr, nc) not in prev
                ):
                    prev[(nr, nc)] = cur
                    queue.append((nr, nc))

        path = []
        node = self.end
        while node is not None:
            path.append(node)
            node = prev.get(node)
        path.reverse()

        self._animate_bfs(order, path, 0)

    def _animate_bfs(self, order, path, idx):
        if not self._running:
            self._unlock_buttons()
            return
        if idx >= len(order):
            # Finished exploration; reveal path
            self.status_var.set(
                f"Classical BFS: path found in {len(order)} cell visits — O(N)"
            )
            self._animate_path(path, 0, quantum=False)
            return
        r, c = order[idx]
        if (r, c) not in (self.start, self.end):
            self.cell_state[(r, c)] = "visited"
        self._draw_maze()
        self.sound.maze_classical_tick()
        self.after(45, lambda: self._animate_bfs(order, path, idx + 1))

    def _animate_path(self, path, idx, quantum):
        if not self._running:
            self._unlock_buttons()
            return
        if idx >= len(path):
            self.sound.maze_found()
            kind = "Grover" if quantum else "BFS"
            extra = ""
            if quantum:
                n_open = len(self.open_cells)
                iters = max(1, int(math.pi / 4 * math.sqrt(n_open)))
                extra = f" — ~{iters} iterations (\u221aN)"
            else:
                extra = f" — {len([s for s in self.cell_state.values() if s == 'visited'])} cells visited (N)"
            self.status_var.set(f"{kind} found the path{extra}")
            self._running = False
            self._unlock_buttons()
            return
        r, c = path[idx]
        if (r, c) not in (self.start, self.end):
            self.cell_state[(r, c)] = "path"
        self._draw_maze()
        if quantum:
            self.sound.maze_quantum_tick()
        else:
            self.sound.maze_classical_tick()
        self.after(55, lambda: self._animate_path(path, idx + 1, quantum))

    # ----------------------------------------------------------- quantum
    def _run_grover(self):
        if self._running:
            return
        self._running = True
        self._lock_buttons()
        self.cell_state = {}
        n_open = len(self.open_cells)
        # Optimal Grover iteration count: ~ (pi/4) * sqrt(N)
        max_iters = max(3, int(math.pi / 4 * math.sqrt(n_open)))
        self.status_var.set(
            f"Quantum Grover: amplifying solution amplitude ({max_iters} iterations)…"
        )
        # Initialize uniform superposition over open cells.
        base = 1.0 / n_open
        for cell in self.open_cells:
            self.cell_state[cell] = base
        self._draw_maze()
        self._animate_grover(0, max_iters)

    def _animate_grover(self, it, max_iters):
        if not self._running:
            self._unlock_buttons()
            return
        if it >= max_iters:
            self.status_var.set(
                f"Quantum Grover: {max_iters} iterations \u2014 solution localised (\u221aN)"
            )
            self._animate_path(self.solution_path, 0, quantum=True)
            return
        # After iteration k, P(solution cell) grows ~ sin^2((2k+1) * theta)
        # with theta ~ sqrt(|solution|/N). Simplified linear-in-sin^2 schedule:
        n_open = len(self.open_cells)
        sol_count = max(1, len(self.path_set))
        theta = math.asin(math.sqrt(sol_count / n_open))
        amp_sol_angle = (2 * it + 1) * theta
        p_sol = min(1.0, math.sin(amp_sol_angle) ** 2)
        # Distribute remaining probability evenly across non-solution cells.
        non_sol = n_open - sol_count
        p_non = max(0.0, (1.0 - p_sol) / max(1, non_sol))
        # Normalize per-cell into 0..1 visual scale (solution saturates fastest).
        vis_scale = max(p_sol, 1.0 / n_open)
        for cell in self.open_cells:
            if cell in self.path_set:
                self.cell_state[cell] = p_sol / vis_scale
            else:
                self.cell_state[cell] = p_non / vis_scale * 0.6
        self._draw_maze()
        self.sound.maze_quantum_tick()
        self.after(220, lambda: self._animate_grover(it + 1, max_iters))
