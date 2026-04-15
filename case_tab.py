"""The Kilometer Case tab: CS2-style case-opening simulation."""
import random
import time
import tkinter as tk
from tkinter import ttk

# (key, display name, rarity color)
RARITIES = [
    ("mil-spec", "Mil-Spec", "#4b69ff"),
    ("restricted", "Restricted", "#8847ff"),
    ("classified", "Classified", "#d32ce6"),
    ("covert", "Covert", "#eb4b4b"),
    ("rare-special", "Rare Special", "#ffd700"),
]

# Real CS2 Kilowatt-style drop rates.
DEFAULT_ODDS = {
    "mil-spec": 79.92,
    "restricted": 15.98,
    "classified": 3.20,
    "covert": 0.64,
    "rare-special": 0.26,
}

# The Kilometer Case loot pool. Shape ids drive the black silhouette drawing.
LOOT_POOL = [
    ("mil-spec", "rifle_a"),
    ("mil-spec", "rifle_b"),
    ("mil-spec", "smg"),
    ("mil-spec", "pistol"),
    ("restricted", "shotgun"),
    ("restricted", "rifle_a"),
    ("restricted", "smg"),
    ("classified", "sniper"),
    ("classified", "rifle_b"),
    ("covert", "rifle_a"),
    ("covert", "sniper"),
    ("rare-special", "knife"),
]

RARITY_COLORS = {key: color for key, _, color in RARITIES}
RARITY_NAMES = {key: name for key, name, _ in RARITIES}


class CaseTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.odds_vars = {}
        self.sum_var = tk.StringVar(value="Total: 100.00%")
        self.result_var = tk.StringVar(value="")
        self._animating = False
        self._build_ui()
        self._update_sum()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        header = ttk.Frame(self)
        header.pack(fill=tk.X, padx=10, pady=(10, 4))
        ttk.Label(header, text="The Kilometer Case", font=("Helvetica", 18, "bold")).pack()
        ttk.Label(
            header,
            text="A Kilowatt-derived case. Set the drop chances, then open.",
            font=("Helvetica", 10),
        ).pack()

        odds_frame = ttk.LabelFrame(self, text="Drop Chances (%)", padding=10)
        odds_frame.pack(fill=tk.X, padx=10, pady=6)

        for i, (key, name, color) in enumerate(RARITIES):
            swatch = tk.Canvas(
                odds_frame, width=22, height=22, bg=color,
                highlightthickness=1, highlightbackground="black",
            )
            swatch.grid(row=i, column=0, padx=6, pady=2)
            ttk.Label(odds_frame, text=name, width=14).grid(row=i, column=1, sticky="w")

            var = tk.StringVar(value=f"{DEFAULT_ODDS[key]:.2f}")
            var.trace_add("write", lambda *_a: self._update_sum())
            entry = ttk.Entry(odds_frame, textvariable=var, width=10)
            entry.grid(row=i, column=2, padx=6)
            self.odds_vars[key] = var

        self.sum_label = ttk.Label(
            odds_frame, textvariable=self.sum_var, font=("Helvetica", 10, "bold")
        )
        self.sum_label.grid(row=len(RARITIES), column=0, columnspan=3, pady=(8, 2))

        btns = ttk.Frame(odds_frame)
        btns.grid(row=len(RARITIES) + 1, column=0, columnspan=3, pady=4)
        ttk.Button(btns, text="Reset odds", command=self._reset).pack(side=tk.LEFT, padx=4)
        ttk.Button(btns, text="Normalize to 100%", command=self._normalize).pack(side=tk.LEFT, padx=4)
        self.open_btn = ttk.Button(btns, text="Open Case", command=self._open_case)
        self.open_btn.pack(side=tk.LEFT, padx=4)

        # Reel animation canvas
        reel_frame = ttk.LabelFrame(self, text="Case Opening", padding=4)
        reel_frame.pack(fill=tk.X, padx=10, pady=6)
        self.canvas = tk.Canvas(reel_frame, bg="#141414", height=150, highlightthickness=0)
        self.canvas.pack(fill=tk.X)

        ttk.Label(self, textvariable=self.result_var, font=("Helvetica", 12, "bold")).pack(pady=(2, 4))

        # Loot pool preview
        pool_frame = ttk.LabelFrame(self, text="Loot Pool", padding=4)
        pool_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 10))
        self.pool_canvas = tk.Canvas(pool_frame, bg="#222222", highlightthickness=0)
        self.pool_canvas.pack(fill=tk.BOTH, expand=True)
        self.pool_canvas.bind("<Configure>", lambda _e: self._draw_pool())

    # ----------------------------------------------------------- odds logic
    def _get_odds(self):
        out = {}
        for key, var in self.odds_vars.items():
            try:
                out[key] = max(0.0, float(var.get()))
            except ValueError:
                out[key] = 0.0
        return out

    def _update_sum(self):
        total = sum(self._get_odds().values())
        self.sum_var.set(f"Total: {total:.2f}%")
        if abs(total - 100.0) < 0.01:
            self.sum_label.configure(foreground="#1a7a1a")
            if not self._animating:
                self.open_btn.state(["!disabled"])
        else:
            self.sum_label.configure(foreground="#b00020")
            self.open_btn.state(["disabled"])

    def _reset(self):
        for key, default in DEFAULT_ODDS.items():
            self.odds_vars[key].set(f"{default:.2f}")

    def _normalize(self):
        odds = self._get_odds()
        total = sum(odds.values())
        if total <= 0:
            self._reset()
            return
        for key, var in self.odds_vars.items():
            var.set(f"{odds[key] * 100.0 / total:.2f}")

    # ------------------------------------------------------------ rolling
    def _roll_item(self, odds):
        rarities = list(odds.keys())
        weights = [odds[r] for r in rarities]
        if sum(weights) <= 0:
            return random.choice(LOOT_POOL)
        chosen = random.choices(rarities, weights=weights)[0]
        pool = [it for it in LOOT_POOL if it[0] == chosen] or LOOT_POOL
        return random.choice(pool)

    # ---------------------------------------------------------- animation
    def _open_case(self):
        if self._animating:
            return
        self._animating = True
        self.open_btn.state(["disabled"])
        odds = self._get_odds()
        winning = self._roll_item(odds)
        self.result_var.set("Opening...")

        ITEM_W = 120
        GAP = 8
        strip_len = 60
        winning_index = 50
        strip = [
            winning if i == winning_index else self._roll_item(odds)
            for i in range(strip_len)
        ]

        self.update_idletasks()
        canvas_w = max(self.canvas.winfo_width(), 600)
        target_offset = winning_index * (ITEM_W + GAP) + ITEM_W / 2 - canvas_w / 2
        duration_ms = 4500
        start = time.time()

        def tick():
            elapsed = (time.time() - start) * 1000
            t = min(elapsed / duration_ms, 1.0)
            eased = 1 - (1 - t) ** 5  # ease-out quint
            offset = eased * target_offset
            self._draw_strip(strip, offset, ITEM_W, GAP, highlight_idx=winning_index if t >= 1.0 else None)
            if t < 1.0:
                self.after(16, tick)
            else:
                self.result_var.set(f"You got: {RARITY_NAMES[winning[0]]}")
                self._animating = False
                self._update_sum()  # re-enable open button if odds still valid

        tick()

    def _draw_strip(self, strip, offset, item_w, gap, highlight_idx=None):
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 1)
        h = 150
        top = 15
        for i, (rarity, shape) in enumerate(strip):
            x = i * (item_w + gap) - offset
            if x + item_w < -20 or x > w + 20:
                continue
            _draw_item(c, x, top, item_w, 120, rarity, shape, highlighted=(i == highlight_idx))
        # Center indicator
        cx = w / 2
        c.create_line(cx, 0, cx, h, fill="#ffd24b", width=2)
        c.create_polygon(cx - 7, 0, cx + 7, 0, cx, 10, fill="#ffd24b", outline="")
        c.create_polygon(cx - 7, h, cx + 7, h, cx, h - 10, fill="#ffd24b", outline="")

    def _draw_pool(self):
        c = self.pool_canvas
        c.delete("all")
        w = max(c.winfo_width(), 1)
        if w < 20:
            return
        item_w, item_h, pad = 110, 90, 10
        x, y = pad, pad
        for rarity, shape in LOOT_POOL:
            if x + item_w > w:
                x = pad
                y += item_h + pad
            _draw_item(c, x, y, item_w, item_h, rarity, shape)
            # Tiny rarity label at the bottom
            c.create_text(
                x + item_w / 2, y + item_h - 7,
                text=RARITY_NAMES[rarity], fill="white",
                font=("Helvetica", 7, "bold"),
            )
            x += item_w + pad


# --------------------------------------------------------------- drawing
def _darken(hex_color, factor=0.6):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{int(r*factor):02x}{int(g*factor):02x}{int(b*factor):02x}"


def _draw_item(canvas, x, y, w, h, rarity, shape, highlighted=False):
    color = RARITY_COLORS.get(rarity, "#888888")
    outline = "#ffffff" if highlighted else "#000000"
    width = 3 if highlighted else 2
    # Main body
    canvas.create_rectangle(x, y, x + w, y + h, fill=color, outline=outline, width=width)
    # Darker band at the bottom for depth
    canvas.create_rectangle(x, y + h - 8, x + w, y + h, fill=_darken(color), outline="")
    # Black silhouette of the item
    cx, cy = x + w / 2, y + h / 2 - 4
    _draw_silhouette(canvas, cx, cy, w * 0.72, h * 0.55, shape)


def _draw_silhouette(canvas, cx, cy, w, h, shape):
    """All drawings are black polygons/rectangles centered on (cx, cy)."""
    fill = "black"
    if shape == "rifle_a":  # AK-style
        pts = [
            cx - w / 2, cy - h / 8,
            cx + w / 2 - w / 6, cy - h / 8,
            cx + w / 2, cy - h / 20,
            cx + w / 2, cy + h / 20,
            cx + w / 10, cy + h / 20,
            cx + w / 14, cy + h / 3,
            cx - w / 14, cy + h / 3,
            cx - w / 10, cy + h / 20,
            cx - w / 2, cy + h / 20,
        ]
        canvas.create_polygon(pts, fill=fill)
        canvas.create_rectangle(cx - w / 2 - w / 6, cy - h / 20, cx - w / 2, cy + h / 20, fill=fill, outline="")
    elif shape == "rifle_b":  # M4-style
        canvas.create_rectangle(cx - w / 2, cy - h / 10, cx + w / 3, cy + h / 10, fill=fill, outline="")
        canvas.create_rectangle(cx + w / 3, cy - h / 22, cx + w / 2, cy + h / 22, fill=fill, outline="")
        canvas.create_rectangle(cx - w / 8, cy + h / 10, cx + w / 16, cy + h / 3, fill=fill, outline="")
    elif shape == "smg":
        canvas.create_rectangle(cx - w / 3, cy - h / 10, cx + w / 3, cy + h / 10, fill=fill, outline="")
        canvas.create_rectangle(cx - w / 20, cy + h / 10, cx + w / 10, cy + h / 3, fill=fill, outline="")
        canvas.create_rectangle(cx + w / 3, cy - h / 24, cx + w / 2, cy + h / 24, fill=fill, outline="")
    elif shape == "pistol":
        canvas.create_rectangle(cx - w / 4, cy - h / 8, cx + w / 4, cy + h / 20, fill=fill, outline="")
        canvas.create_polygon(
            cx - w / 8, cy + h / 20,
            cx + w / 20, cy + h / 20,
            cx - w / 20, cy + h / 3,
            cx - w / 6, cy + h / 3,
            fill=fill,
        )
    elif shape == "shotgun":
        canvas.create_rectangle(cx - w / 2, cy - h / 12, cx + w / 2, cy + h / 12, fill=fill, outline="")
        canvas.create_polygon(
            cx - w / 2, cy + h / 12,
            cx - w / 4, cy + h / 12,
            cx - w / 3, cy + h / 3,
            cx - w / 2, cy + h / 3,
            fill=fill,
        )
    elif shape == "sniper":
        canvas.create_rectangle(cx - w / 2, cy - h / 18, cx + w / 2, cy + h / 18, fill=fill, outline="")
        canvas.create_oval(cx - w / 10, cy - h / 3, cx + w / 10, cy - h / 18, fill=fill, outline="")
        canvas.create_rectangle(cx - w / 18, cy + h / 18, cx + w / 18, cy + h / 3, fill=fill, outline="")
    elif shape == "knife":
        pts = [
            cx - w / 3, cy,
            cx - w / 6, cy - h / 3,
            cx + w / 3, cy - h / 8,
            cx + w / 3, cy + h / 10,
            cx - w / 6, cy + h / 10,
            cx - w / 3, cy + h / 5,
        ]
        canvas.create_polygon(pts, fill=fill)
        canvas.create_rectangle(cx - w / 2, cy - h / 18, cx - w / 3, cy + h / 10, fill=fill, outline="")
    else:
        # Fallback: generic box
        canvas.create_rectangle(cx - w / 3, cy - h / 6, cx + w / 3, cy + h / 6, fill=fill, outline="")
