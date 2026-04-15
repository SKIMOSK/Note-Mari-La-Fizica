import tkinter as tk
from tkinter import ttk

from case_tab import CaseTab
from quantum_tab import QuantumTab
from sound import SoundManager


def main() -> None:
    root = tk.Tk()
    root.title("Kilometer Case & Quantum Simulator")
    root.geometry("1020x840")
    root.minsize(880, 740)

    style = ttk.Style()
    for theme in ("clam", "vista", "default"):
        if theme in style.theme_names():
            style.theme_use(theme)
            break

    sound = SoundManager(root)

    notebook = ttk.Notebook(root)
    notebook.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

    case_tab = CaseTab(notebook, sound)
    quantum_tab = QuantumTab(notebook, sound)

    notebook.add(case_tab, text="Probabilities")
    notebook.add(quantum_tab, text="Bits & Qubits")

    root.mainloop()


if __name__ == "__main__":
    main()
