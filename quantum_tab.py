"""The Bits & Qubits tab: classical binary counter plus a qubit simulator."""
import cmath
import colorsys
import math
import random
import tkinter as tk
from tkinter import ttk

CLASSICAL_EXPLANATION = (
    "Classical bits store information as a single binary value: 0 or 1. An n-bit register "
    "represents exactly one of 2\u207f possible states at any moment. Counting in binary, "
    "each position doubles the previous one: the rightmost bit toggles every step, the next "
    "every two steps, the next every four, and so on. Use Step or Auto below to enumerate "
    "every state from 00\u20260 up to 11\u20261 in order."
)

QUANTUM_EXPLANATION = (
    "Quantum bits, or qubits, are the fundamental units of quantum information. Unlike classical bits "
    "which must be strictly 0 or 1, a qubit inhabits a superposition of both states simultaneously, "
    "described by a complex amplitude vector |\u03c8\u27e9 = \u03b1|0\u27e9 + \u03b2|1\u27e9 where "
    "|\u03b1|\u00b2 + |\u03b2|\u00b2 = 1. Squared magnitudes give the probability of each outcome when "
    "measured. Measurement is destructive: the superposition collapses irreversibly into a single "
    "definite state, with all other amplitudes erased. With n entangled qubits the system spans 2\u207f "
    "basis states at once, each carrying its own amplitude \u2014 this exponential state space underlies "
    "the speedups of Shor's factoring and Grover's search. This simulator assigns random normalised "
    "amplitudes (total probability = 1); bar height is probability, bar hue encodes the complex phase. "
    "Measure collapses the register into one classical bitstring, weighted by those probabilities."
)


class QuantumTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.classical_state = 0
        self.classical_running = False
        self.amplitudes = []
        self._build_ui()
        self._new_quantum()
        self._reset_classical()

    # ------------------------------------------------------------- UI
    def _build_ui(self):
        # Classical section
        c_frame = ttk.LabelFrame(self, text="Classical Bits \u2014 Binary Counting", padding=10)
        c_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

        ttk.Label(c_frame, text=CLASSICAL_EXPLANATION, wraplength=880, justify="left").pack(anchor="w")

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
        ttk.Button(ctrl, text="Reset", command=self._reset_classical).pack(side=tk.LEFT, padx=2)

        self.c_display_var = tk.StringVar(value="000")
        ttk.Label(c_frame, textvariable=self.c_display_var, font=("Courier", 22, "bold")).pack(pady=4)

        self.c_canvas = tk.Canvas(c_frame, bg="#141414", height=50, highlightthickness=0)
        self.c_canvas.pack(fill=tk.X, pady=(0, 2))
        self.c_canvas.bind("<Configure>", lambda _e: self._draw_classical())

        # Quantum section
        q_frame = ttk.LabelFrame(self, text="Quantum Bits \u2014 Superposition & Measurement", padding=10)
        q_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))

        ttk.Label(q_frame, text=QUANTUM_EXPLANATION, wraplength=880, justify="left").pack(anchor="w")

        qctrl = ttk.Frame(q_frame)
        qctrl.pack(fill=tk.X, pady=(6, 2))
        ttk.Label(qctrl, text="Qubits:").pack(side=tk.LEFT)
        self.q_bits_var = tk.IntVar(value=3)
        ttk.Spinbox(
            qctrl, from_=1, to=5, textvariable=self.q_bits_var, width=4,
            command=self._new_quantum,
        ).pack(side=tk.LEFT, padx=(4, 10))
        ttk.Button(qctrl, text="Randomize \u03c8", command=self._new_quantum).pack(side=tk.LEFT, padx=2)
        ttk.Button(qctrl, text="Measure", command=self._measure).pack(side=tk.LEFT, padx=2)

        self.q_result_var = tk.StringVar(value="Superposition (unmeasured)")
        ttk.Label(q_frame, textvariable=self.q_result_var, font=("Helvetica", 11, "italic")).pack(pady=3)

        self.q_canvas = tk.Canvas(q_frame, bg="#141414", highlightthickness=0, height=220)
        self.q_canvas.pack(fill=tk.BOTH, expand=True, pady=4)
        self.q_canvas.bind("<Configure>", lambda _e: self._draw_quantum())

    # ------------------------------------------------------ classical
    def _step_classical(self):
        n = max(1, self.c_bits_var.get())
        self.classical_state = (self.classical_state + 1) % (1 << n)
        self.c_display_var.set(format(self.classical_state, f"0{n}b"))
        self._draw_classical()

    def _reset_classical(self):
        self.classical_state = 0
        n = max(1, self.c_bits_var.get())
        self.c_display_var.set(format(self.classical_state, f"0{n}b"))
        self._draw_classical()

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

    # --------------------------------------------------------- quantum
    def _new_quantum(self):
        n = max(1, self.q_bits_var.get())
        size = 1 << n
        amps = [complex(random.gauss(0, 1), random.gauss(0, 1)) for _ in range(size)]
        norm = math.sqrt(sum(abs(a) ** 2 for a in amps))
        if norm == 0:
            amps = [complex(1.0, 0.0)] + [complex(0, 0)] * (size - 1)
        else:
            amps = [a / norm for a in amps]
        self.amplitudes = amps
        self.q_result_var.set("Superposition (unmeasured)")
        self._draw_quantum()

    def _measure(self):
        if not self.amplitudes:
            return
        probs = [abs(a) ** 2 for a in self.amplitudes]
        choice = random.choices(range(len(probs)), weights=probs)[0]
        n = max(1, self.q_bits_var.get())
        bits = format(choice, f"0{n}b")
        self.amplitudes = [
            complex(1.0, 0.0) if i == choice else complex(0, 0)
            for i in range(len(probs))
        ]
        self.q_result_var.set(f"Measured: |{bits}\u27e9 \u2014 superposition collapsed")
        self._draw_quantum()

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

        # Axes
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


def _phase_color(phase):
    hue = ((phase + math.pi) / (2 * math.pi)) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hue, 0.65, 0.95)
    return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
