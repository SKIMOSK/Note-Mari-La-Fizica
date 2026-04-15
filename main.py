import tkinter as tk
from tkinter import ttk


def main() -> None:
    root = tk.Tk()
    root.title("Note Mari La Fizica")
    root.geometry("600x400")

    frame = ttk.Frame(root, padding=20)
    frame.pack(fill=tk.BOTH, expand=True)

    label = ttk.Label(frame, text="Note Mari La Fizica", font=("Helvetica", 16))
    label.pack(pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()
