from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk


TOOLS = {
    "AnyToAny": ("аудио", "видео", "конвертер", "audio", "video", "convert", "mp3", "wav", "ogg", "flac", "m4a", "aac"),
    "CoolTaskManager": ("процессы", "задачи", "диспетчер", "мониторинг", "process", "task", "hardware"),
}


def find_tools(query):
    words = query.casefold().split()
    return [
        name for name, tags in TOOLS.items()
        if all(any(word in text for text in (name.casefold(), *tags)) for word in words)
    ]


class Launcher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SwissK")
        self.geometry("420x225")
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
        for widget in self.results.winfo_children():
            widget.destroy()
        matches = find_tools(self.query.get())
        for name in matches:
            ctk.CTkButton(
                self.results, text=name, anchor="w", height=32,
                command=lambda name=name: self.open_tool(name),
            ).pack(fill="x", pady=3)
        if not matches:
            ctk.CTkLabel(self.results, text="Инструменты не найдены").pack(fill="x")

    def open_first_result(self, _event):
        matches = find_tools(self.query.get())
        if matches:
            self.open_tool(matches[0])

    def clear_search(self, _event):
        self.query.set("")

    def open_tool(self, name):
        frozen = getattr(sys, "frozen", False)
        if frozen:
            dist = Path(sys.executable).resolve().parent.parent
        else:
            root = Path(__file__).resolve().parent
            dist = root / "dist"
        executable = dist / name / f"{name}.exe"
        if executable.is_file():
            command = [str(executable)]
            directory = executable.parent
        elif not frozen and name == "AnyToAny":
            script = root / name / "main.py"
            command = [sys.executable, str(script)]
            directory = script.parent
        else:
            messagebox.showwarning("Инструмент не собран", f"Соберите {name} через build_all.ps1.", parent=self)
            return

        try:
            subprocess.Popen(command, cwd=directory, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as exc:
            messagebox.showerror("Ошибка запуска", f"{name}\n{exc}", parent=self)


if __name__ == "__main__":
    Launcher().mainloop()
