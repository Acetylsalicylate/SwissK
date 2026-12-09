from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile
from threading import Thread
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD


BITRATES = ("64k", "128k", "160k", "192k", "256k", "320k")
AUDIO_CODECS = {
    "mp3": ("libmp3lame", "mp3"),
    "wav": ("pcm_s16le", "wav"),
    "ogg": ("libvorbis", "ogg"),
    "flac": ("flac", "flac"),
    "m4a": ("aac", "ipod"),
    "aac": ("aac", "adts"),
}
FILE_TYPES = (
    ("Аудио/Видео файлы", "*.wav *.mp3 *.ogg *.flac *.m4a *.aac *.mp4 *.mkv *.avi *.mov *.webm *.flv"),
    ("Все файлы", "*"),
)


def convert_file(ffmpeg, source, destination, target_format, bitrate):
    codec, container = AUDIO_CODECS[target_format]
    # Записываем рядом с результатом, чтобы ошибка не повредила исходный или выходной файл.
    with NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as file:
        temporary_path = Path(file.name)

    try:
        command = [
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(source), "-map", "0:a:0", "-c:a", codec,
        ]
        if target_format not in {"wav", "flac"}:
            command.extend(("-b:a", bitrate))
        command.extend(("-f", container, str(temporary_path)))
        result = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or f"FFmpeg завершился с кодом {result.returncode}")
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)


class FileQueue(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, background="#c8c8c8", borderwidth=0)
        self.files = {}
        self.tooltip = None
        self.tooltip_timer = None
        self.rows = ctk.CTkScrollableFrame(self, corner_radius=4, fg_color=("#ffffff", "#242424"))
        self.rows.pack(fill="both", expand=True, padx=1, pady=1)
        self.placeholder = ctk.CTkLabel(
            self, text="Перетащите файлы сюда\nили кликните дважды, чтобы выбрать",
            fg_color=("#ffffff", "#242424"), text_color=("#666666", "#aaaaaa"),
        )
        self.placeholder.place(relx=0.5, rely=0.5, anchor="center")
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self.drop_files)
        self.winfo_toplevel().bind("<Double-Button-1>", self.handle_double_click, add="+")

    def handle_double_click(self, event):
        widget = event.widget
        while widget is not None:
            if isinstance(widget, ctk.CTkButton):
                return
            if widget is self:
                self.add_files(filedialog.askopenfilenames(
                    parent=self, title="Выберите файлы", filetypes=FILE_TYPES,
                ))
                return
            widget = widget.master

    def drop_files(self, event):
        self.add_files(self.tk.splitlist(event.data))
        return "copy"

    def add_files(self, paths):
        for path in map(Path, paths):
            if path in self.files or not path.is_file():
                continue
            row = ctk.CTkFrame(self.rows, fg_color="transparent")
            row.pack(fill="x", padx=3, pady=2)
            delete = ctk.CTkButton(
                row, text="✕", width=22, height=22, corner_radius=11,
                fg_color="transparent", hover_color="#ff4d4d", text_color=("#666666", "#cccccc"),
                command=lambda path=path: self.remove_file(path),
            )
            delete.pack(side="right", padx=4)
            label = ctk.CTkLabel(row, text=path.name, anchor="w")
            label.pack(side="left", fill="x", expand=True, padx=4)
            label.bind("<Enter>", lambda event, path=path: self.schedule_tooltip(event, path))
            label.bind("<Leave>", self.hide_tooltip)
            self.files[path] = row
        if self.files:
            self.placeholder.place_forget()

    def remove_file(self, path):
        self.hide_tooltip()
        self.files.pop(path).destroy()
        if not self.files:
            self.placeholder.place(relx=0.5, rely=0.5, anchor="center")

    def clear(self):
        for path in tuple(self.files):
            self.remove_file(path)

    def schedule_tooltip(self, event, path):
        self.hide_tooltip()
        self.tooltip_timer = self.after(450, self.show_tooltip, path, event.x_root, event.y_root)

    def show_tooltip(self, path, x, y):
        self.tooltip_timer = None
        self.tooltip = tk.Toplevel(self)
        self.tooltip.overrideredirect(True)
        self.tooltip.geometry(f"+{x + 12}+{y + 16}")
        tk.Label(self.tooltip, text=str(path), bg="#ffffe0", fg="#202020", padx=6, pady=3).pack()

    def hide_tooltip(self, _event=None):
        if self.tooltip_timer is not None:
            self.after_cancel(self.tooltip_timer)
            self.tooltip_timer = None
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None


class ConverterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        TkinterDnD.require(self)
        self.title("Универсальный Конвертер Аудио/Видео")
        self.geometry("850x480")
        self.minsize(690, 410)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.output_dir = None
        self.events = Queue()
        self.worker = None
        self.grid_columnconfigure(0, weight=3, uniform="panel")
        self.grid_columnconfigure(1, weight=2, uniform="panel")
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=0, column=0, padx=(12, 6), pady=(10, 0), sticky="nsew")
        ctk.CTkLabel(
            left, text="Очередь файлов (перетащите сюда или кликните дважды):", anchor="w",
        ).pack(fill="x")
        self.file_list = FileQueue(left)
        self.file_list.pack(fill="both", expand=True, pady=6)
        ctk.CTkButton(left, text="Очистить всю очередь", command=self.file_list.clear).pack(fill="x")

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, padx=(6, 12), pady=(10, 0), sticky="nsew")
        ctk.CTkLabel(right, text="Папка для сохранения:", anchor="w").pack(fill="x")
        folder = ctk.CTkFrame(right, fg_color="transparent")
        folder.pack(fill="x", pady=(2, 12))
        self.output_path = tk.StringVar(value="Выберите папку...")
        self.output_path_edit = ctk.CTkEntry(folder, state="readonly", textvariable=self.output_path)
        self.output_path_edit.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(folder, text="Обзор...", width=74, command=self.select_output_folder).pack(side="right")

        ctk.CTkLabel(right, text="Выходной формат:", anchor="w").pack(fill="x")
        self.format_combo = ctk.CTkComboBox(
            right, values=list(AUDIO_CODECS), state="readonly", variable=tk.StringVar(master=self, value="mp3"),
        )
        self.format_combo.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(right, text="Битрейт (для сжатых форматов):", anchor="w").pack(fill="x")
        self.bitrate_slider = ctk.CTkSlider(
            right, from_=0, to=len(BITRATES) - 1, number_of_steps=len(BITRATES) - 1,
            command=self.update_bitrate_label,
        )
        self.bitrate_slider.set(3)
        self.bitrate_slider.pack(fill="x", pady=(4, 0))
        self.slider_label = ctk.CTkLabel(right, text=f"Текущий: {BITRATES[3]}", anchor="w")
        self.slider_label.pack(fill="x")

        controls = ctk.CTkFrame(right, fg_color="transparent")
        self.progress_bar = ctk.CTkProgressBar(controls)
        self.progress_bar.set(0)
        self.progress_bar.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.percent = ctk.CTkLabel(controls, text="0%", width=40)
        self.percent.pack(side="right")
        self.btn_convert = ctk.CTkButton(
            right, text="Начать обработку", height=36, fg_color="#007acc", hover_color="#005999",
            command=self.start_conversion,
        )
        self.btn_convert.pack(side="bottom", fill="x")
        controls.pack(side="bottom", fill="x", pady=(0, 6))
        self.status = ctk.CTkLabel(self, text="", anchor="w", width=1)
        self.status.grid(row=1, column=0, columnspan=2, padx=12, sticky="ew")

    def select_output_folder(self):
        folder = filedialog.askdirectory(parent=self, title="Выберите папку для сохранения результатов")
        if folder:
            self.output_dir = Path(folder)
            self.output_path.set(folder)

    def update_bitrate_label(self, value):
        self.slider_label.configure(text=f"Текущий: {BITRATES[round(value)]}")

    def start_conversion(self):
        files = list(self.file_list.files)
        if not files:
            messagebox.showwarning("Ошибка", "Очередь файлов пуста!", parent=self)
            return
        if self.output_dir is None or not self.output_dir.is_dir():
            messagebox.showwarning("Ошибка", "Укажите существующую папку для сохранения!", parent=self)
            return

        executable = Path(sys.executable if getattr(sys, "frozen", False) else __file__)
        local_ffmpeg = executable.resolve().with_name("ffmpeg.exe")
        ffmpeg = str(local_ffmpeg) if local_ffmpeg.is_file() else shutil.which("ffmpeg")
        if ffmpeg is None:
            messagebox.showwarning("Ошибка", "FFmpeg не найден. Добавьте его в PATH.", parent=self)
            return

        target_format = self.format_combo.get()
        bitrate = BITRATES[round(self.bitrate_slider.get())]
        self.progress_bar.set(0)
        self.percent.configure(text="0%")
        self.status.configure(text="")
        self.btn_convert.configure(state="disabled")
        self.worker = Thread(target=self.convert_queue, args=(ffmpeg, files, self.output_dir, target_format, bitrate))
        self.worker.start()
        self.after(75, self.poll_conversion, len(files), [])

    def convert_queue(self, ffmpeg, files, output_dir, target_format, bitrate):
        for index, source in enumerate(files, start=1):
            destination = output_dir / f"{source.stem}.{target_format}"
            error = None
            try:
                convert_file(ffmpeg, source, destination, target_format, bitrate)
            except (OSError, RuntimeError) as exc:
                error = str(exc)
            self.events.put((index, source.name, error))

    def poll_conversion(self, total, errors):
        while True:
            try:
                index, filename, error = self.events.get_nowait()
            except Empty:
                self.after(75, self.poll_conversion, total, errors)
                return

            self.progress_bar.set(index / total)
            self.percent.configure(text=f"{index / total:.0%}")
            if error is None:
                self.status.configure(text=f"Готово: {filename}")
            else:
                errors.append((filename, error))
                self.status.configure(text=f"Ошибка: {filename}")

            if index == total:
                self.worker = None
                if errors:
                    filename, error = errors[0]
                    messagebox.showwarning(
                        "Обработка завершена",
                        f"Готово: {total - len(errors)} из {total}.\n\n{filename}\n{error[:500]}",
                        parent=self,
                    )
                else:
                    messagebox.showinfo("Готово", "Обработка файлов успешно завершена!", parent=self)
                self.btn_convert.configure(state="normal")
                return

    def close(self):
        if self.worker is None:
            self.destroy()
        else:
            messagebox.showinfo("Обработка", "Дождитесь завершения обработки файлов.", parent=self)


if __name__ == "__main__":
    ConverterApp().mainloop()
