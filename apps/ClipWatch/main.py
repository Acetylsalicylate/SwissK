from datetime import datetime
from pathlib import Path
import tkinter as tk

import customtkinter as ctk

from core.storage import HistoryStorage
from core.vault import SecretVault, VaultAuthError
from core.watcher import handle_clipboard

BASE_DIR = Path(__file__).resolve().parent
HISTORY_DB = BASE_DIR / "data" / "history.sqlite3"
VAULT_DB = BASE_DIR / "data" / "vault.sqlite3"
POLL_INTERVAL_MS = 800


class ClipWatchApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ClipWatch")
        self.geometry("680x520")
        self.minsize(560, 420)

        self.storage = HistoryStorage(HISTORY_DB)
        self.vault = SecretVault(VAULT_DB)
        self._last_clipboard: str | None = None
        self._vault_master: str | None = None

        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=16)

        self.history_tab = self.tabs.add("История")
        self.vault_tab = self.tabs.add("Сейф")

        self._build_history_tab()
        self._build_vault_tab()
        self.refresh_history()
        self._poll_clipboard()

    def _build_history_tab(self) -> None:
        top_bar = ctk.CTkFrame(self.history_tab, fg_color="transparent")
        top_bar.pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkLabel(
            top_bar,
            text="Последние копирования",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            top_bar,
            text="Обновить",
            width=100,
            command=self.refresh_history,
        ).pack(side="right")

        ctk.CTkButton(
            top_bar,
            text="Очистить буфер",
            width=120,
            fg_color="#374151",
            hover_color="#4b5563",
            command=self._clear_clipboard,
        ).pack(side="right", padx=(0, 8))

        self.history_list = ctk.CTkScrollableFrame(self.history_tab)
        self.history_list.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_vault_tab(self) -> None:
        form = ctk.CTkFrame(self.vault_tab)
        form.pack(fill="x", padx=8, pady=8)

        self.vault_label_entry = ctk.CTkEntry(
            form, placeholder_text="Название (например, github_token)"
        )
        self.vault_label_entry.pack(fill="x", padx=12, pady=(12, 6))

        self.vault_secret_entry = ctk.CTkEntry(
            form, placeholder_text="Секрет (токен или пароль)", show="*"
        )
        self.vault_secret_entry.pack(fill="x", padx=12, pady=6)

        self.vault_master_entry = ctk.CTkEntry(
            form, placeholder_text="Мастер-пароль", show="*"
        )
        self.vault_master_entry.pack(fill="x", padx=12, pady=6)

        actions = ctk.CTkFrame(form, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(6, 12))

        ctk.CTkButton(
            actions, text="Сохранить", command=self._save_vault_secret
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions, text="Расшифровать", command=self._reveal_vault_secret
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="Удалить",
            fg_color="#991b1b",
            hover_color="#7f1d1d",
            command=self._delete_vault_secret,
        ).pack(side="left", padx=(8, 0))

        self.vault_status = ctk.CTkLabel(
            self.vault_tab, text="", text_color="#93c5fd", wraplength=540
        )
        self.vault_status.pack(fill="x", padx=12, pady=(4, 4))

        vault_bar = ctk.CTkFrame(self.vault_tab, fg_color="transparent")
        vault_bar.pack(fill="x", padx=8, pady=(4, 0))

        ctk.CTkLabel(
            vault_bar,
            text="Сохранённые ключи",
            font=("Segoe UI", 13, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            vault_bar,
            text="Заблокировать",
            width=110,
            fg_color="#374151",
            hover_color="#4b5563",
            command=self._lock_vault,
        ).pack(side="right")

        ctk.CTkButton(
            vault_bar,
            text="Открыть список",
            width=120,
            command=self._unlock_and_refresh_vault,
        ).pack(side="right", padx=(0, 8))

        self.vault_list = ctk.CTkScrollableFrame(self.vault_tab)
        self.vault_list.pack(fill="both", expand=True, padx=8, pady=8)

    def _save_vault_secret(self) -> None:
        label = self.vault_label_entry.get().strip()
        secret = self.vault_secret_entry.get()
        master = self.vault_master_entry.get() or self._vault_master
        if not label or not secret or not master:
            self.vault_status.configure(
                text="Заполни название, секрет и мастер-пароль", text_color="#fbbf24"
            )
            return

        self.vault.save_secret(label, secret, master)
        self._vault_master = master
        self.vault_secret_entry.delete(0, "end")
        self.vault_status.configure(
            text=f"Сохранено в сейф: {label}", text_color="#34d399"
        )
        try:
            self._render_vault_list(self._get_vault_labels(master))
        except Exception:
            pass

    def _reveal_vault_secret(self) -> None:
        label = self.vault_label_entry.get().strip()
        master = self.vault_master_entry.get() or self._vault_master
        if not label or not master:
            self.vault_status.configure(
                text="Укажи название и мастер-пароль", text_color="#fbbf24"
            )
            return

        try:
            value = self.vault.reveal_secret(label, master)
        except VaultAuthError as exc:
            self.vault_status.configure(text=str(exc), text_color="#f87171")
            return

        if value is None:
            self.vault_status.configure(
                text="Запись с таким названием не найдена", text_color="#fbbf24"
            )
            return

        self._vault_master = master
        self._copy_to_clipboard(value)
        self.vault_status.configure(
            text=f"Расшифровано и скопировано в буфер: {label}", text_color="#60a5fa"
        )

    def _lock_vault(self) -> None:
        self._vault_master = None
        self.vault_master_entry.delete(0, "end")
        for w in self.vault_list.winfo_children():
            w.destroy()
        self.vault_status.configure(text="Сейф заблокирован", text_color="#9ca3af")

    def _get_vault_labels(self, master: str) -> list[str]:
        for name in ("list_labels", "list_secrets", "get_labels", "keys"):
            fn = getattr(self.vault, name, None)
            if callable(fn):
                res = fn(master) if fn.__code__.co_argcount >= 2 else fn()
                return [
                    x[0] if isinstance(x, (tuple, list)) else str(x) for x in res
                ]
        raise AttributeError(
            "В SecretVault нет метода списка ключей (добавь list_labels)"
        )

    def _unlock_and_refresh_vault(self) -> None:
        master = self.vault_master_entry.get() or self._vault_master
        if not master:
            self.vault_status.configure(
                text="Введи мастер-пароль для открытия списка", text_color="#fbbf24"
            )
            return

        try:
            labels = self._get_vault_labels(master)
            if labels:
                self.vault.reveal_secret(labels[0], master)
        except VaultAuthError as exc:
            self.vault_status.configure(text=str(exc), text_color="#f87171")
            return
        except Exception as exc:
            self.vault_status.configure(
                text=f"Ошибка списка: {exc}", text_color="#f87171"
            )
            return

        self._vault_master = master
        self._render_vault_list(labels)
        self.vault_status.configure(
            text=f"Сейф открыт ({len(labels)})", text_color="#34d399"
        )

    def _render_vault_list(self, labels: list[str]) -> None:
        for w in self.vault_list.winfo_children():
            w.destroy()
        if not labels:
            ctk.CTkLabel(
                self.vault_list, text="Сейф пуст", text_color="gray"
            ).pack(pady=20)
            return

        for label in labels:
            card = ctk.CTkFrame(self.vault_list)
            card.pack(fill="x", padx=4, pady=4)

            ctk.CTkButton(
                card,
                text="Уд.",
                width=42,
                fg_color="#991b1b",
                hover_color="#7f1d1d",
                command=lambda lbl=label: self._delete_vault_label(lbl),
            ).pack(side="right", padx=(0, 8), pady=8)

            ctk.CTkButton(
                card,
                text="Коп.",
                width=55,
                command=lambda lbl=label: self._copy_vault_label(lbl),
            ).pack(side="right", padx=(0, 4), pady=8)

            ctk.CTkLabel(
                card, text=label, anchor="w", font=("Consolas", 12, "bold")
            ).pack(side="left", fill="x", expand=True, padx=10, pady=8)

    def _copy_vault_label(self, label: str) -> None:
        master = self._vault_master or self.vault_master_entry.get()
        if not master:
            self.vault_status.configure(
                text="Сначала открой сейф паролем", text_color="#fbbf24"
            )
            return
        try:
            value = self.vault.reveal_secret(label, master)
        except VaultAuthError as exc:
            self.vault_status.configure(text=str(exc), text_color="#f87171")
            return
        if value is None:
            self.vault_status.configure(
                text="Запись не найдена", text_color="#fbbf24"
            )
            return
        self._vault_master = master
        self._copy_to_clipboard(value)
        self.vault_status.configure(
            text=f"Скопировано: {label}", text_color="#60a5fa"
        )

    def _delete_vault_label(self, label: str) -> None:
        delete_fn = (
            getattr(self.vault, "delete_secret", None)
            or getattr(self.vault, "delete", None)
            or getattr(self.vault, "remove_secret", None)
        )
        if not callable(delete_fn):
            self.vault_status.configure(
                text="В SecretVault нет метода удаления (нужен delete_secret)",
                text_color="#f87171",
            )
            return
        delete_fn(label)
        self.vault_status.configure(
            text=f"Удалено: {label}", text_color="#f87171"
        )
        if self._vault_master:
            try:
                self._render_vault_list(self._get_vault_labels(self._vault_master))
            except Exception:
                pass

    def _delete_vault_secret(self) -> None:
        label = self.vault_label_entry.get().strip()
        if not label:
            self.vault_status.configure(
                text="Укажи название записи", text_color="#fbbf24"
            )
            return
        self._delete_vault_label(label)

    def _copy_to_clipboard(self, text: str) -> None:
        self._last_clipboard = text
        self.clipboard_clear()
        self.clipboard_append(text)

    def _clear_clipboard(self) -> None:
        self._last_clipboard = ""
        self.clipboard_clear()

    def _delete_history_item(self, content: str) -> None:
        delete_fn = (
            getattr(self.storage, "delete_by_content", None)
            or getattr(self.storage, "delete", None)
            or getattr(self.storage, "remove", None)
        )
        if not callable(delete_fn):
            self.vault_status.configure(
                text="В HistoryStorage нет метода удаления", text_color="#f87171"
            )
            return
        delete_fn(content)
        self.refresh_history()

    def _open_full_text(
        self, kind: str, content: str, updated_at: str | None
    ) -> None:
        win = ctk.CTkToplevel(self)
        win.title(f"{kind} — {self._format_timestamp(updated_at)}")
        win.geometry("560x380")
        win.attributes("-topmost", True)

        box = ctk.CTkTextbox(win, wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=(12, 8))
        box.insert("1.0", content)
        box.configure(state="disabled")

        ctk.CTkButton(
            win,
            text="Копировать всё",
            command=lambda: self._copy_to_clipboard(content),
        ).pack(pady=(0, 12))

    def _poll_clipboard(self) -> None:
        try:
            current = self.clipboard_get()
        except tk.TclError:
            current = ""

        if isinstance(current, str):
            normalized = current.strip()
            if normalized and current != self._last_clipboard:
                self._last_clipboard = current
                kind = handle_clipboard(normalized)
                if kind != "secret":
                    self.storage.save(normalized, kind)
                    self.refresh_history()

        self.after(POLL_INTERVAL_MS, self._poll_clipboard)

    def refresh_history(self) -> None:
        for widget in self.history_list.winfo_children():
            widget.destroy()

        rows = self.storage.list_recent(limit=50)
        if not rows:
            ctk.CTkLabel(
                self.history_list,
                text="История пока пуста",
                text_color="gray",
            ).pack(pady=24)
            return

        for kind, content, updated_at in rows:
            card = ctk.CTkFrame(self.history_list)
            card.pack(fill="x", padx=4, pady=4)

            ctk.CTkButton(
                card,
                text="Уд.",
                width=42,
                fg_color="#991b1b",
                hover_color="#7f1d1d",
                command=lambda c=content: self._delete_history_item(c),
            ).pack(side="right", padx=(0, 8), pady=8)

            ctk.CTkButton(
                card,
                text="Коп.",
                width=50,
                command=lambda c=content: self._copy_to_clipboard(c),
            ).pack(side="right", padx=(0, 4), pady=8)

            ctk.CTkButton(
                card,
                text="Открыть",
                width=70,
                command=lambda k=kind, c=content, u=updated_at: self._open_full_text(
                    k, c, u
                ),
            ).pack(side="right", padx=(0, 4), pady=8)

            ctk.CTkLabel(
                card,
                text=self._format_timestamp(updated_at),
                text_color="#9ca3af",
                font=("Consolas", 11),
                width=65,
            ).pack(side="right", padx=(0, 6), pady=8)

            ctk.CTkLabel(
                card,
                text=f"[{kind}]",
                width=90,
                anchor="w",
                text_color="#60a5fa",
                font=("Consolas", 12, "bold"),
            ).pack(side="left", padx=(10, 6), pady=8)

            preview = " ".join(content.split())
            if len(preview) > 45:
                preview = preview[:42] + "..."

            ctk.CTkLabel(
                card,
                text=preview,
                anchor="w",
                justify="left",
            ).pack(side="left", fill="x", expand=True, padx=(0, 8), pady=8)

    @staticmethod
    def _format_timestamp(raw: str | None) -> str:
        if not raw:
            return ""
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            local_dt = dt.astimezone()
            return local_dt.strftime("%H:%M:%S")
        except ValueError:
            return raw[:19]


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = ClipWatchApp()
    app.mainloop()
