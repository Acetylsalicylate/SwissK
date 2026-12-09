from pathlib import Path
from random import randint
import re
from tkinter import messagebox

import customtkinter as ctk


TEXT_PATH = Path(__file__).resolve().with_name("text.txt")
SENTENCE = re.compile(r"[^.\s][^.]*\.*")
WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")


def answer_at(text, position):
    while True:
        # Точка (включая многоточие) завершает предыдущее предложение.
        while position > 0 and text[position] == text[position - 1] == ".":
            position -= 1
        start = text.rfind(".", 0, position) + 1
        sentence = SENTENCE.search(text, start)
        if sentence is not None:
            break
        if start == 0:
            raise ValueError("В text.txt нет предложений.")
        # Если позиция попала в пробелы в конце файла, берём последнее предложение.
        position = start - 1

    end = sentence.end()
    if len(WORD.findall(sentence.group())) == 1:
        following = SENTENCE.search(text, end)
        if following is not None:
            end = following.end()
    return " ".join(text[sentence.start():end].split())


def random_answer(text):
    if not text:
        raise ValueError("Файл text.txt пуст.")
    return answer_at(text, randint(0, len(text) - 1))


class AskGodApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AskGod")
        self.geometry("420x248")
        self.minsize(310, 200)
        self.corpus = None

        ctk.CTkLabel(self, text="Спросить Бога", anchor="w").pack(fill="x", padx=12, pady=(8, 0))
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 6))
        self.question = ctk.CTkEntry(controls, height=36, placeholder_text="Введите вопрос")
        self.question.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(controls, text="Спросить", width=80, height=36, command=self.ask).pack(side="right")
        self.question.bind("<Return>", self.ask)

        ctk.CTkLabel(self, text="Ответ", anchor="w").pack(fill="x", padx=12)
        self.response = ctk.CTkTextbox(self, wrap="word", state="disabled")
        self.response.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.bind("<Escape>", self.clear)
        self.after_idle(self.question.focus_set)

    def ask(self, _event=None):
        if not self.question.get().strip():
            self.question.focus_set()
            return

        try:
            if self.corpus is None:
                self.corpus = TEXT_PATH.read_text(encoding="utf-8-sig")
            answer = random_answer(self.corpus)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Не удалось получить ответ", str(exc), parent=self)
            return

        self.show_answer(answer)

    def clear(self, _event=None):
        self.question.delete(0, "end")
        self.show_answer("")
        self.question.focus_set()

    def show_answer(self, answer):
        self.response.configure(state="normal")
        self.response.delete("1.0", "end")
        self.response.insert("1.0", answer)
        self.response.configure(state="disabled")


if __name__ == "__main__":
    AskGodApp().mainloop()
