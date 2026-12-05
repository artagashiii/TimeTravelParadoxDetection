"""Interactive timeline editor using the same validation and optimization engine."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from timeline import analyze
from optimizer import optimize


def main():
    root = tk.Tk()
    root.title("Time Travel | Paradox Detection")
    root.geometry("1050x720")
    toolbar = ttk.Frame(root, padding=10)
    toolbar.pack(fill="x")
    panes = ttk.Panedwindow(root, orient="horizontal")
    panes.pack(fill="both", expand=True, padx=10, pady=10)
    left, right = ttk.Frame(panes), ttk.Frame(panes)
    panes.add(left, weight=1)
    panes.add(right, weight=1)
    ttk.Label(left, text="Timeline JSON — edit events, dependencies and actions").pack(anchor="w")
    editor = tk.Text(left, wrap="none", undo=True, width=48)
    editor.pack(fill="both", expand=True)
    ttk.Label(right, text="Analysis and optimal repairs").pack(anchor="w")
    output = tk.Text(right, wrap="word", width=48, state="disabled")
    output.pack(fill="both", expand=True)
    example = Path(__file__).parent / "examples" / "simple_cycle.json"
    editor.insert("1.0", example.read_text(encoding="utf-8"))

    def load():
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json"), ("All files", "*")])
        if path:
            try:
                content = Path(path).read_text(encoding="utf-8")
                editor.delete("1.0", "end")
                editor.insert("1.0", content)
            except OSError as error:
                messagebox.showerror("Open failed", str(error))

    def save():
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            try:
                Path(path).write_text(editor.get("1.0", "end-1c"), encoding="utf-8")
            except OSError as error:
                messagebox.showerror("Save failed", str(error))

    def run(repair=False):
        try:
            data = json.loads(editor.get("1.0", "end-1c"))
            result = analyze(data)
            if repair:
                # Exact search can grow exponentially; keep desktop demos bounded.
                if len(data["actions"]) > 18:
                    raise ValueError("Desktop repair supports up to 18 actions; use optimizer.py for larger inputs.")
                result = {"analysis": result, "repair": optimize(data)}
            content = json.dumps(result, indent=2)
        except (ValueError, TypeError, KeyError, OverflowError) as error:
            content = "Invalid input: " + str(error)
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", content)
        output.configure(state="disabled")

    for label, command in [("Open JSON", load), ("Save JSON", save),
                           ("Detect paradox", run), ("Optimize timeline", lambda: run(True))]:
        ttk.Button(toolbar, text=label, command=command).pack(side="left", padx=4)
    root.mainloop()


if __name__ == "__main__":
    main()
