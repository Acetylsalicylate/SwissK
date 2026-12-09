from colorsys import hsv_to_rgb, rgb_to_hsv
import ctypes
from ctypes import wintypes
from math import atan2, cos, hypot, sin, tau
import sys
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image, ImageGrab, ImageTk


WHEEL_SIZE = 192
WHEEL_CENTER = WHEEL_SIZE // 2
WHEEL_RADIUS = WHEEL_CENTER - 5


def draw_palette():
    image = Image.new("RGBA", (WHEEL_SIZE, WHEEL_SIZE))
    pixels = image.load()
    for y in range(WHEEL_SIZE):
        for x in range(WHEEL_SIZE):
            dx, dy = x - WHEEL_CENTER, y - WHEEL_CENTER
            saturation = hypot(dx, dy) / WHEEL_RADIUS
            if saturation <= 1:
                hue = (atan2(dy, dx) / tau) % 1
                rgb = hsv_to_rgb(hue, saturation, 1)
                pixels[x, y] = (*(round(channel * 255) for channel in rgb), 255)
    return image


class PickleApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pickle")
        self.resizable(False, False)
        self.capture_window = None
        self.capture_image = None
        self.capture_photo = None

        background = self.cget("fg_color")[ctk.get_appearance_mode() == "Dark"]
        self.palette_image = draw_palette()
        self.palette_photo = ImageTk.PhotoImage(self.palette_image, master=self)
        self.palette = tk.Canvas(
            self, width=WHEEL_SIZE, height=WHEEL_SIZE, highlightthickness=0,
            background=background, cursor="crosshair",
        )
        self.palette.grid(row=0, column=0, padx=(10, 4), pady=12)
        self.palette.create_image(0, 0, image=self.palette_photo, anchor="nw")
        self.marker = self.palette.create_oval(0, 0, 0, 0, outline="#101010", width=2)
        self.marker_inner = self.palette.create_oval(0, 0, 0, 0, outline="#ffffff", width=1)
        self.palette.bind("<Button-1>", self.pick_palette)
        self.palette.bind("<B1-Motion>", self.pick_palette)

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=0, column=1, padx=(4, 14), pady=12)
        self.swatch = ctk.CTkFrame(controls, height=38, border_width=1, corner_radius=6)
        self.swatch.pack(fill="x", pady=(0, 4))
        self.hex_value = tk.StringVar(master=self)
        self.rgba_value = tk.StringVar(master=self)
        for label, value in (("HEX", self.hex_value), ("RGBA", self.rgba_value)):
            ctk.CTkLabel(controls, text=label, anchor="w", height=21).pack(fill="x")
            ctk.CTkEntry(controls, textvariable=value, width=170, state="readonly").pack(fill="x")
        ctk.CTkButton(controls, text="Pick", command=self.start_pick).pack(fill="x", pady=(10, 0))
        self.set_color(91, 108, 255)

    def set_color(self, red, green, blue):
        hex_color = f"#{red:02X}{green:02X}{blue:02X}"
        self.hex_value.set(hex_color)
        self.rgba_value.set(f"rgba({red}, {green}, {blue}, 1)")
        self.swatch.configure(fg_color=hex_color)
        hue, saturation, _ = rgb_to_hsv(red / 255, green / 255, blue / 255)
        angle = hue * tau
        x = WHEEL_CENTER + WHEEL_RADIUS * saturation * cos(angle)
        y = WHEEL_CENTER + WHEEL_RADIUS * saturation * sin(angle)
        self.palette.coords(self.marker, x - 5, y - 5, x + 5, y + 5)
        self.palette.coords(self.marker_inner, x - 4, y - 4, x + 4, y + 4)

    def pick_palette(self, event):
        if 0 <= event.x < WHEEL_SIZE and 0 <= event.y < WHEEL_SIZE:
            red, green, blue, alpha = self.palette_image.getpixel((event.x, event.y))
            if alpha:
                self.set_color(red, green, blue)

    def start_pick(self):
        if sys.platform != "win32":
            messagebox.showinfo("Pickle", "Экранная пипетка доступна в Windows.", parent=self)
            return
        self.withdraw()
        self.after(120, self.show_capture)

    def show_capture(self):
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            # Координаты начала виртуального экрана могут быть отрицательными.
            left = user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
            top = user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
            self.capture_image = ImageGrab.grab(include_layered_windows=True, all_screens=True)
            width, height = self.capture_image.size
            self.capture_window = overlay = tk.Toplevel(self)
            overlay.overrideredirect(True)
            overlay.attributes("-topmost", True)
            overlay.attributes("-alpha", 0)
            overlay.geometry(f"{width}x{height}+0+0")
            canvas = tk.Canvas(overlay, cursor="crosshair", highlightthickness=0)
            canvas.pack(fill="both", expand=True)
            self.capture_photo = ImageTk.PhotoImage(self.capture_image, master=overlay)
            canvas.create_image(0, 0, image=self.capture_photo, anchor="nw")
            canvas.bind("<Button-1>", self.pick_pixel)
            overlay.bind("<Button-3>", self.finish_pick)
            overlay.bind("<Escape>", self.finish_pick)
            overlay.protocol("WM_DELETE_WINDOW", self.finish_pick)
            overlay.update_idletasks()

            user32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
            user32.GetAncestor.restype = wintypes.HWND
            user32.SetWindowPos.argtypes = (
                wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                ctypes.c_int, ctypes.c_int, wintypes.UINT,
            )
            user32.SetWindowPos.restype = wintypes.BOOL
            hwnd = user32.GetAncestor(overlay.winfo_id(), 2)  # GA_ROOT
            if not user32.SetWindowPos(hwnd, None, left, top, width, height, 0x14):
                raise ctypes.WinError(ctypes.get_last_error())
            overlay.attributes("-alpha", 1)
            overlay.focus_force()
        except (OSError, tk.TclError) as exc:
            self.finish_pick()
            messagebox.showerror("Ошибка захвата экрана", str(exc), parent=self)

    def pick_pixel(self, event):
        if 0 <= event.x < self.capture_image.width and 0 <= event.y < self.capture_image.height:
            self.set_color(*self.capture_image.getpixel((event.x, event.y)))
        self.finish_pick()

    def finish_pick(self, _event=None):
        if self.capture_window is not None:
            self.capture_window.destroy()
            self.capture_window = None
        self.capture_photo = None
        self.capture_image = None
        self.deiconify()
        self.focus_set()


if __name__ == "__main__":
    if sys.platform == "win32":
        set_dpi_awareness = ctypes.windll.user32.SetProcessDpiAwarenessContext
        set_dpi_awareness.argtypes = (ctypes.c_void_p,)
        set_dpi_awareness(-4)  # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
    PickleApp().mainloop()
