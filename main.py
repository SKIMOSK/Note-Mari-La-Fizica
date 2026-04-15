import tkinter as tk
from tkinter import ttk

from case_tab import CaseTab
from quantum_tab import QuantumTab


def main() -> None:
    root = tk.Tk()
    root.title("Kilometer Case & Quantum Simulator")
    root.geometry("960x760")
    root.minsize(820, 680)

    style = ttk.Style()
    # Use a cross-platform theme; falls back silently if unavailable.
    for theme in ("clam", "vista", "default"):
        if theme in style.theme_names():
            style.theme_use(theme)
            break

    notebook = ttk.Notebook(root)
    notebook.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

    case_tab = CaseTab(notebook)
    quantum_tab = QuantumTab(notebook)

    notebook.add(case_tab, text="Probabilities")
    notebook.add(quantum_tab, text="Bits & Qubits")

    root.mainloop()


if __name__ == "__main__":
    main()
