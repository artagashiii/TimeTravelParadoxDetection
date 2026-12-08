"""Interactive timeline editor using the same validation and optimization engine."""
import json
from math import prod
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from timeline import diagnose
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

    repaired_timeline = None

    def load():
        nonlocal repaired_timeline
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json"), ("All files", "*")])
        if path:
            try:
                content = Path(path).read_text(encoding="utf-8")
                editor.delete("1.0", "end")
                editor.insert("1.0", content)
                repaired_timeline = None
            except OSError as error:
                messagebox.showerror("Open failed", str(error))

    def save(content):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            try:
                Path(path).write_text(content, encoding="utf-8")
            except OSError as error:
                messagebox.showerror("Save failed", str(error))

    def export_repair():
        if repaired_timeline is None:
            messagebox.showinfo("Repair unavailable", "Run Optimize timeline to prepare a repair.")
            return
        save(json.dumps(repaired_timeline, indent=2) + "\n")

    def run(repair=False):
        nonlocal repaired_timeline
        repaired_timeline = None
        try:
            data = json.loads(editor.get("1.0", "end-1c"))
            result = diagnose(data)
            if repair:
                # Exact search can grow exponentially; keep desktop demos bounded.
                if len(data["actions"]) > 18:
                    raise ValueError("Desktop repair supports up to 18 actions; use optimizer.py for larger inputs.")
                options = [a.get("repair_options", []) for a in data["actions"]]
                if all(isinstance(group, list) for group in options) and any(options):
                    if prod(2 + len(group) for group in options) > 2 ** 14:
                        raise ValueError("Use optimizer.py for more than 16,384 repair configurations.")
                repair_result = optimize(data)
                if repair_result["feasible"]:
                    repaired_timeline = repair_result["solutions"][0]["timeline"]
                result = {"analysis": result, "repair": repair_result}
            content = json.dumps(result, indent=2)
        except (ValueError, TypeError, KeyError, OverflowError) as error:
            content = "Invalid input: " + str(error)
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", content)
        output.configure(state="disabled")

    for label, command in [("Open JSON", load),
                           ("Save JSON", lambda: save(editor.get("1.0", "end-1c"))),
                           ("Detect paradox", run), ("Optimize timeline", lambda: run(True)),
                           ("Export repair", export_repair)]:
        ttk.Button(toolbar, text=label, command=command).pack(side="left", padx=4)
    root.mainloop()


if __name__ == "__main__":
    main()
