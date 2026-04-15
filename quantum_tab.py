"""The Bits & Qubits tab: classical binary counter + qubit simulator + qubit counter.

A button swaps the tab contents for a maze-pathfinding demo (classical BFS
vs Grover-style amplitude amplification). A Back button returns.
"""
import cmath
import colorsys
import math
import random
import tkinter as tk
from tkinter import ttk

from maze_frame import MazeFrame

# --- Romanian descriptive paragraphs (the only localised text on this tab) ---
CLASSICAL_EXPLANATION_RO = (
    "Biții clasici stochează informația ca o singură valoare binară: 0 sau 1. "
    "Un registru de n biți reprezintă exact una dintre cele 2\u207f stări posibile "
    "la un moment dat. În numărătoarea binară, fiecare poziție o dublează pe "
    "precedenta: bitul cel mai din dreapta comută la fiecare pas, următorul la "
    "fiecare doi pași, următorul la fiecare patru, și așa mai departe. Folosește "
    "butoanele Step sau Auto de mai jos pentru a enumera fiecare stare de la "
    "00\u20260 până la 11\u20261, în ordine strict secvențială."
)

QUANTUM_EXPLANATION_RO = (
    "Biții cuantici, sau qubiții, sunt unitățile fundamentale ale informației cuantice. "
    "Spre deosebire de biții clasici, care trebuie să fie strict 0 sau 1, un qubit "
    "trăiește într-o suprapunere a ambelor stări simultan, descrisă de un vector "
    "complex de amplitudini |\u03c8\u27e9 = \u03b1|0\u27e9 + \u03b2|1\u27e9, unde "
    "|\u03b1|\u00b2 + |\u03b2|\u00b2 = 1. Magnitudinile la pătrat dau probabilitatea "
    "fiecărui rezultat la măsurare. Măsurarea este distructivă: suprapunerea se "
    "prăbușește ireversibil într-o singură stare definită, restul amplitudinilor "
    "fiind șterse. Cu n qubiți întrepătrunși, sistemul se extinde pe 2\u207f stări "
    "de bază simultan, fiecare purtând propria amplitudine \u2014 acest spațiu "
    "exponențial stă la baza accelerărilor din algoritmii Shor și Grover. "
    "Simulatorul de mai jos permite atât generarea unei stări \u03c8 aleatoare, "
    "cât și construirea progresivă a unei suprapuneri uniforme prin aplicarea "
    "porții Hadamard pe fiecare qubit. Înălțimea barei reprezintă probabilitatea, "
    "iar nuanța codifică faza complexă. Măsurarea colapsează registrul într-un "
    "singur șir de biți clasic, ponderat după acele probabilități."
)


class QuantumTab(ttk.Frame):
    def __init__(self, parent, sound):
        super().__init__(parent)
        self.sound = sound

        # Main container is swapped with the maze frame on demand.
        self.main_view = ttk.Frame(self)
        self.maze_view = None  # lazy

        self.classical_state = 0
        self.classical_running = False

        self.amplitudes = []       # Current quantum state vector (list[complex])
        self.q_step_count = 0      # Counter: how many H gates have been applied
        self.q_auto_running = False

        self._build_ui()
        self._reset_classical()
        self._reset_quantum_counter()
        self._show_main()

    # ================================================================ UI
    def _build_ui(self):
        self._build_main()

    def _build_main(self):
        parent = self.main_view

        # ---------------- Classical section ----------------
        c_frame = ttk.LabelFrame(parent, text="Classical Bits \u2014 Binary Counting", padding=10)
        c_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

        ttk.Label(
            c_frame, text=CLASSICAL_EXPLANATION_RO,
            wraplength=920, justify="left",
        ).pack(anchor="w")

        ctrl = ttk.Frame(c_frame)
        ctrl.pack(fill=tk.X, pady=(6, 2))
        ttk.Label(ctrl, text="Bits:").pack(side=tk.LEFT)
        self.c_bits_var = tk.IntVar(value=3)
        ttk.Spinbox(
            ctrl, from_=1, to=6, textvariable=self.c_bits_var, width=4,
            command=self._reset_classical,
        ).pack(side=tk.LEFT, padx=(4, 10))
        ttk.Button(ctrl, text="Step", command=self._step_classical).pack(side=tk.LEFT, padx=2)
        self.auto_btn = ttk.Button(ctrl, text="Auto", command=self._toggle_auto)
        self.auto_btn.pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl, text="Reset", command=self._reset_classical_with_sound).pack(side=tk.LEFT, padx=2)

        self.c_display_var = tk.StringVar(value="000")
        ttk.Label(c_frame, textvariable=self.c_display_var, font=("Courier", 22, "bold")).pack(pady=4)

        self.c_canvas = tk.Canvas(c_frame, bg="#141414", height=50, highlightthickness=0)
        self.c_canvas.pack(fill=tk.X, pady=(0, 2))
        self.c_canvas.bind("<Configure>", lambda _e: self._draw_classical())

        # ---------------- Quantum section ----------------
        q_frame = ttk.LabelFrame(parent, text="Quantum Bits \u2014 Superposition, Counting & Measurement", padding=10)
        q_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))

        ttk.Label(
            q_frame, text=QUANTUM_EXPLANATION_RO,
            wraplength=920, justify="left",
        ).pack(anchor="w")

        # Row 1: qubit count + random/measure
        qctrl = ttk.Frame(q_frame)
        qctrl.pack(fill=tk.X, pady=(6, 2))
        ttk.Label(qctrl, text="Qubits:").pack(side=tk.LEFT)
        self.q_bits_var = tk.IntVar(value=3)
        ttk.Spinbox(
            qctrl, from_=1, to=5, textvariable=self.q_bits_var, width=4,
            command=self._on_qubits_changed,
        ).pack(side=tk.LEFT, padx=(4, 10))
        ttk.Button(qctrl, text="Randomize \u03c8", command=self._randomize_quantum).pack(side=tk.LEFT, padx=2)
        ttk.Button(qctrl, text="Measure", command=self._measure).pack(side=tk.LEFT, padx=2)
        ttk.Separator(qctrl, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)
        ttk.Button(qctrl, text="Open Maze Demo \u2192", command=self._show_maze).pack(side=tk.LEFT, padx=2)

        # Row 2: qubit counter controls (Step / Auto / Reset)
        qcount = ttk.Frame(q_frame)
        qcount.pack(fill=tk.X, pady=(2, 2))
        ttk.Label(qcount, text="Qubit Counter:", font=("Helvetica", 9, "bold")).pack(side=tk.LEFT)
        ttk.Button(qcount, text="Step", command=self._qcount_step).pack(side=tk.LEFT, padx=2)
        self.q_auto_btn = ttk.Button(qcount, text="Auto", command=self._qcount_toggle_auto)
        self.q_auto_btn.pack(side=tk.LEFT, padx=2)
        ttk.Button(qcount, text="Reset", command=self._reset_quantum_counter).pack(side=tk.LEFT, padx=2)

        self.q_result_var = tk.StringVar(value="Superposition (unmeasured)")
        ttk.Label(q_frame, textvariable=self.q_result_var, font=("Helvetica", 11, "italic")).pack(pady=3)

        self.q_canvas = tk.Canvas(q_frame, bg="#141414", highlightthickness=0, height=220)
        self.q_canvas.pack(fill=tk.BOTH, expand=True, pady=4)
        self.q_canvas.bind("<Configure>", lambda _e: self._draw_quantum())

    # =========================================================== view swap
    def _show_main(self):
        if self.maze_view is not None:
            self.maze_view.pack_forget()
        self.main_view.pack(fill=tk.BOTH, expand=True)

    def _show_maze(self):
        self.main_view.pack_forget()
        if self.maze_view is None:
            self.maze_view = MazeFrame(self, on_back=self._show_main, sound=self.sound)
        self.maze_view.pack(fill=tk.BOTH, expand=True)

    # ============================================================ classical
    def _step_classical(self):
        n = max(1, self.c_bits_var.get())
        self.classical_state = (self.classical_state + 1) % (1 << n)
        self.c_display_var.set(format(self.classical_state, f"0{n}b"))
        self.sound.bit_tick()
        self._draw_classical()

    def _reset_classical(self):
        self.classical_state = 0
        n = max(1, self.c_bits_var.get())
        self.c_display_var.set(format(self.classical_state, f"0{n}b"))
        self._draw_classical()

    def _reset_classical_with_sound(self):
        self.sound.bit_reset()
        self._reset_classical()

    def _toggle_auto(self):
        self.classical_running = not self.classical_running
        self.auto_btn.configure(text="Stop" if self.classical_running else "Auto")
        if self.classical_running:
            self._auto_tick()

    def _auto_tick(self):
        if not self.classical_running:
            return
        self._step_classical()
        self.after(450, self._auto_tick)

    def _draw_classical(self):
        c = self.c_canvas
        c.delete("all")
        n = max(1, self.c_bits_var.get())
        w = max(c.winfo_width(), 1)
        h = 50
        if w < 20:
            return
        bits = format(self.classical_state, f"0{n}b")
        box_w = min(44.0, (w - 20) / n)
        total = box_w * n
        start_x = (w - total) / 2
        for i, bit in enumerate(bits):
            x = start_x + i * box_w
            on = bit == "1"
            color = "#4bff80" if on else "#2a2a2a"
            c.create_rectangle(x + 2, 5, x + box_w - 2, h - 5, fill=color, outline="white")
            c.create_text(
                x + box_w / 2, h / 2, text=bit,
                fill="black" if on else "#cccccc",
                font=("Courier", 14, "bold"),
            )

    # ============================================================ quantum
    def _on_qubits_changed(self):
        # Changing qubit count resets the quantum counter to |0...0>.
        self._reset_quantum_counter()

    def _randomize_quantum(self):
        n = max(1, self.q_bits_var.get())
        size = 1 << n
        amps = [complex(random.gauss(0, 1), random.gauss(0, 1)) for _ in range(size)]
        norm = math.sqrt(sum(abs(a) ** 2 for a in amps))
        if norm == 0:
            amps = [complex(1.0, 0.0)] + [complex(0, 0)] * (size - 1)
        else:
            amps = [a / norm for a in amps]
        self.amplitudes = amps
        self.q_step_count = -1  # undefined after a random state
        self.q_result_var.set("Random superposition (unmeasured)")
        self._draw_quantum()

    def _measure(self):
        if not self.amplitudes:
            return
        probs = [abs(a) ** 2 for a in self.amplitudes]
        total = sum(probs)
        if total <= 0:
            return
        probs = [p / total for p in probs]
        choice = random.choices(range(len(probs)), weights=probs)[0]
        n = max(1, self.q_bits_var.get())
        bits = format(choice, f"0{n}b")
        self.amplitudes = [
            complex(1.0, 0.0) if i == choice else complex(0, 0)
            for i in range(len(probs))
        ]
        self.q_result_var.set(f"Measured: |{bits}\u27e9 \u2014 superposition collapsed")
        self.sound.qubit_measure()
        self._draw_quantum()

    # ----- Qubit counter (progressive Hadamard) -----
    def _reset_quantum_counter(self):
        n = max(1, self.q_bits_var.get())
        size = 1 << n
        # Ground state |0...0>
        self.amplitudes = [complex(1.0, 0.0)] + [complex(0, 0)] * (size - 1)
        self.q_step_count = 0
        self._stop_q_auto()
        self._update_q_status()
        self.sound.qubit_reset()
        self._draw_quantum()

    def _qcount_step(self):
        n = max(1, self.q_bits_var.get())
        if self.q_step_count < 0:
            # State is random; restart from |0...0> before applying H again.
            self._reset_quantum_counter_silent()
        if self.q_step_count >= n:
            return  # full uniform superposition already reached
        self.amplitudes = _apply_hadamard(self.amplitudes, self.q_step_count, n)
        self.q_step_count += 1
        self.sound.qubit_step(self.q_step_count)
        self._update_q_status()
        self._draw_quantum()
        if self.q_step_count >= n:
            self._stop_q_auto()

    def _reset_quantum_counter_silent(self):
        n = max(1, self.q_bits_var.get())
        size = 1 << n
        self.amplitudes = [complex(1.0, 0.0)] + [complex(0, 0)] * (size - 1)
        self.q_step_count = 0

    def _qcount_toggle_auto(self):
        if self.q_auto_running:
            self._stop_q_auto()
        else:
            n = max(1, self.q_bits_var.get())
            if self.q_step_count >= n:
                self._reset_quantum_counter_silent()
            self.q_auto_running = True
            self.q_auto_btn.configure(text="Stop")
            self._q_auto_tick()

    def _q_auto_tick(self):
        if not self.q_auto_running:
            return
        n = max(1, self.q_bits_var.get())
        if self.q_step_count >= n:
            self._stop_q_auto()
            return
        self._qcount_step()
        self.after(600, self._q_auto_tick)

    def _stop_q_auto(self):
        self.q_auto_running = False
        if hasattr(self, "q_auto_btn"):
            self.q_auto_btn.configure(text="Auto")

    def _update_q_status(self):
        n = max(1, self.q_bits_var.get())
        if self.q_step_count < 0:
            return
        states_in_super = 1 << self.q_step_count
        total_states = 1 << n
        if self.q_step_count == 0:
            self.q_result_var.set(
                f"Step 0/{n}: |0\u2026\u27e9 \u2014 1 state, classical"
            )
        elif self.q_step_count < n:
            self.q_result_var.set(
                f"Step {self.q_step_count}/{n}: {states_in_super} of {total_states} "
                f"basis states in superposition (H applied to qubit {self.q_step_count - 1})"
            )
        else:
            self.q_result_var.set(
                f"Step {n}/{n}: uniform superposition \u2014 all {total_states} "
                f"states counted simultaneously. Measure to collapse."
            )

    # --------------------------------------------------------- drawing
    def _draw_quantum(self):
        c = self.q_canvas
        c.delete("all")
        if not self.amplitudes:
            return
        n = max(1, self.q_bits_var.get())
        size = len(self.amplitudes)
        w = max(c.winfo_width(), 1)
        h = max(c.winfo_height(), 1)
        if w < 40 or h < 40:
            return

        pad_l, pad_r, pad_t, pad_b = 52, 12, 14, 32
        area_w = w - pad_l - pad_r
        area_h = h - pad_t - pad_b
        bar_w = area_w / size

        c.create_line(pad_l, h - pad_b, w - pad_r, h - pad_b, fill="white")
        c.create_line(pad_l, pad_t, pad_l, h - pad_b, fill="white")
        c.create_text(pad_l - 6, pad_t, text="1.0", fill="white", anchor="e", font=("Helvetica", 8))
        c.create_text(pad_l - 6, h - pad_b, text="0", fill="white", anchor="e", font=("Helvetica", 8))
        c.create_text(pad_l - 28, pad_t + area_h / 2, text="P", fill="white", font=("Helvetica", 10, "bold"))

        for i, amp in enumerate(self.amplitudes):
            prob = abs(amp) ** 2
            bar_h = prob * area_h
            x0 = pad_l + i * bar_w + 2
            x1 = pad_l + (i + 1) * bar_w - 2
            y0 = h - pad_b - bar_h
            y1 = h - pad_b
            phase = cmath.phase(amp) if prob > 1e-9 else 0.0
            c.create_rectangle(x0, y0, x1, y1, fill=_phase_color(phase), outline="white")
            if size <= 16:
                bits = format(i, f"0{n}b")
                c.create_text((x0 + x1) / 2, h - pad_b + 12, text=f"|{bits}\u27e9",
                              fill="white", font=("Courier", 8))
            if size <= 8 and prob > 0.02:
                c.create_text((x0 + x1) / 2, max(y0 - 8, pad_t + 4),
                              text=f"{prob:.2f}", fill="white", font=("Helvetica", 8))


def _apply_hadamard(amps, qubit, n):
    """Apply single-qubit Hadamard on `qubit` within an n-qubit state vector.

    Qubit index 0 corresponds to the least-significant bit of the basis index.
    """
    size = 1 << n
    sq2 = math.sqrt(2.0)
    new = [complex(0, 0)] * size
    mask = 1 << qubit
    for i in range(size):
        if i & mask == 0:
            a = amps[i]
            b = amps[i | mask]
            new[i] = (a + b) / sq2
            new[i | mask] = (a - b) / sq2
    return new


def _phase_color(phase):
    hue = ((phase + math.pi) / (2 * math.pi)) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hue, 0.65, 0.95)
    return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
