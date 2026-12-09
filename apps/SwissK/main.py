import json
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk


FROZEN = getattr(sys, "frozen", False)
SOURCE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = Path(sys.executable).resolve().parent if FROZEN else SOURCE_DIR.parents[1]
CATALOG_PATH = (SOURCE_DIR if FROZEN else PROJECT_ROOT) / "apps.json"
DIST_DIR = PROJECT_ROOT / "dist"


def find_tools(query, apps):
    words = query.casefold().split()
    return [
        name for name, app in apps.items()
        if name != "SwissK"
        and all(any(word in text.casefold() for text in (name, *app["tags"])) for word in words)
    ]


class Launcher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.apps = json.loads(CATALOG_PATH.read_text(encoding="utf-8-sig"))
        self.tooltip = None
        self.tooltip_timer = None
        self.title("SwissK")
        self.geometry("420x248")
        self.minsize(310, 180)

        ctk.CTkLabel(self, text="Поиск по названию или тегам", anchor="w").pack(fill="x", padx=12, pady=(8, 0))
        self.query = tk.StringVar()
        search = ctk.CTkEntry(self, height=36, textvariable=self.query)
        search.pack(fill="x", padx=12, pady=(0, 6))
        self.results = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.results.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.query.trace_add("write", self.update_results)
        self.bind("<Return>", self.open_first_result)
        self.bind("<Escape>", self.clear_search)
        self.update_results()
        self.after_idle(search.focus_set)

    def update_results(self, *_args):
        self.hide_tooltip()
        for widget in self.results.winfo_children():
            widget.destroy()
        matches = find_tools(self.query.get(), self.apps)
        for name in matches:
            button = ctk.CTkButton(
                self.results, text=name, anchor="w", height=32,
                command=lambda name=name: self.open_tool(name),
            )
            button.pack(fill="x", pady=3)
            button.bind("<Enter>", lambda event, name=name: self.schedule_tooltip(event, name), add="+")
            button.bind("<Leave>", self.hide_tooltip, add="+")
        if not matches:
            ctk.CTkLabel(self.results, text="Инструменты не найдены").pack(fill="x")

    def open_first_result(self, _event):
        matches = find_tools(self.query.get(), self.apps)
        if matches:
            self.open_tool(matches[0])

    def clear_search(self, _event):
        self.query.set("")

    def schedule_tooltip(self, event, name):
        self.hide_tooltip()
        self.tooltip_timer = self.after(200, self.show_tooltip, self.apps[name]["description"], event.x_root, event.y_root)

    def show_tooltip(self, description, x, y):
        self.tooltip_timer = None
        self.tooltip = tk.Toplevel(self)
        self.tooltip.withdraw()
        self.tooltip.overrideredirect(True)
        self.tooltip.attributes("-topmost", True)
        tk.Label(
            self.tooltip, text=description, justify="left", wraplength=260,
            bg="#252525", fg="#ffffff", padx=9, pady=6,
        ).pack()
        self.tooltip.update_idletasks()
        right = self.winfo_rootx() + self.winfo_width()
        bottom = self.winfo_rooty() + self.winfo_height()
        x = min(x + 12, right - self.tooltip.winfo_reqwidth())
        if y + 18 + self.tooltip.winfo_reqheight() <= bottom:
            y += 18
        else:
            y -= self.tooltip.winfo_reqheight() + 8
        self.tooltip.geometry(f"+{x}+{y}")
        self.tooltip.deiconify()

    def hide_tooltip(self, _event=None):
        if self.tooltip_timer is not None:
            self.after_cancel(self.tooltip_timer)
            self.tooltip_timer = None
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None

    def open_tool(self, name):
        self.hide_tooltip()
        executable = DIST_DIR / name / f"{name}.exe"
        script = PROJECT_ROOT / "apps" / name / "main.py" if not FROZEN else None
        if executable.is_file():
            command = [str(executable)]
            directory = executable.parent
        elif script is not None and script.is_file():
            command = [sys.executable, str(script)]
            directory = script.parent
        else:
            messagebox.showwarning(
                "Инструмент не собран", f"Выполните .\\build.ps1 -App {name}.", parent=self,
            )
            return

        try:
            subprocess.Popen(command, cwd=directory, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as exc:
            messagebox.showerror("Ошибка запуска", f"{name}\n{exc}", parent=self)


if __name__ == "__main__":
    Launcher().mainloop()
