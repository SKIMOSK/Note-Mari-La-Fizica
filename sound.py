"""Cross-platform sound helper.

Uses winsound.Beep on Windows (per-tone frequency + duration control),
falls back to the Tk bell on other platforms, or silence if neither works.
Each beep runs in a daemon thread so the UI never blocks.
"""
import platform
import threading

_IS_WINDOWS = platform.system() == "Windows"
try:
    import winsound  # type: ignore
    _HAS_WINSOUND = True
except ImportError:
    winsound = None  # type: ignore
    _HAS_WINSOUND = False


class SoundManager:
    def __init__(self, tk_root=None):
        self.root = tk_root
        self.enabled = True

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)

    def _play(self, freq_hz: int, duration_ms: int):
        if not self.enabled:
            return
        if _IS_WINDOWS and _HAS_WINSOUND:
            f = max(37, min(32767, int(freq_hz)))
            d = max(10, int(duration_ms))
            threading.Thread(
                target=winsound.Beep, args=(f, d), daemon=True
            ).start()
        elif self.root is not None:
            try:
                self.root.bell()
            except Exception:
                pass

    # ----- Case opening
    def case_tick(self):
        self._play(750, 20)

    def case_slow_tick(self):
        self._play(520, 35)

    def case_win(self):
        self._play(1400, 350)

    # ----- Classical bit counter
    def bit_tick(self):
        self._play(560, 35)

    def bit_reset(self):
        self._play(260, 90)

    # ----- Qubit counter
    def qubit_step(self, step_idx: int = 0):
        # Ascending pitch per step gives a "building up" feel.
        self._play(620 + step_idx * 130, 60)

    def qubit_reset(self):
        self._play(330, 90)

    def qubit_measure(self):
        self._play(1600, 220)

    # ----- Maze
    def maze_classical_tick(self):
        self._play(460, 15)

    def maze_quantum_tick(self):
        self._play(960, 30)

    def maze_found(self):
        self._play(1750, 380)
