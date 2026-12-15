from urllib.request import Request, urlopen
import json
import time
import os
import customtkinter as ctk

url = "https://api.freecurrencyapi.com/v1/latest"
api_key = "fca_live_o4UkVedLFSxiolYHQDDxQINHTRNkkj1x6WriI1jP"

CACHE_FILE = "rates_cache.json"
CACHE_TTL = 3 * 60 * 60  # 3 часа

rates = None

if os.path.exists(CACHE_FILE):
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache_data = json.load(f)
        if time.time() - cache_data["timestamp"] < CACHE_TTL:
            rates = cache_data["rates"]
            print("Курсы загружены из кэша")
    except (OSError, json.JSONDecodeError, KeyError):
        rates = None

if rates is None:
    req = Request(
        url=url,
        headers={
            "apikey": api_key,
            "User-Agent": "Mozilla/5.0",
        },
    )
    with urlopen(req) as response:
        response_text = response.read().decode("utf-8")
        parsed_data = json.loads(response_text)
        rates = parsed_data["data"]

    payload = {
        "timestamp": time.time(),
        "rates": rates,
    }
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print("Курсы загружены из API и сохранены в кэш")

currencies = list(rates.keys())
if "USD" not in currencies:
    currencies.insert(0, "USD")

root = ctk.CTk()
root.title("Мой конвертер")
root.geometry("420x440")
root.minsize(380, 400)

font_main = ctk.CTkFont(size=16)
font_result = ctk.CTkFont(size=20, weight="bold")
font_hint = ctk.CTkFont(size=14)


def get_rate(curr):
    if curr == "USD":
        return 1.0
    return rates[curr]


def calculate():
    try:
        from_curr = combo_from.get()
        to_curr = combo_to.get()
        vod = float(entry.get())

        rate_from = get_rate(from_curr)
        rate_to = get_rate(to_curr)

        if rate_from == 0:
            label.configure(text="Ошибка курса")
            return

        res = vod * (rate_to / rate_from)
        label.configure(text=round(res, 2))
    except ValueError:
        label.configure(text="Введите число")
    except KeyError:
        label.configure(text="Валюта не найдена")


label = ctk.CTkLabel(root, text="Введите сумму", font=font_result)
label.pack(pady=(18, 8))

entry = ctk.CTkEntry(root, width=260, height=40, font=font_main)
entry.pack(pady=(0, 8))

label_from = ctk.CTkLabel(root, text="Из какой валюты:", font=font_hint)
label_from.pack(pady=(6, 2))

combo_from = ctk.CTkComboBox(root, values=currencies, width=260, height=38, font=font_main)
combo_from.set("EUR")
combo_from.pack(pady=(0, 8))

label_to = ctk.CTkLabel(root, text="В какую валюту:", font=font_hint)
label_to.pack(pady=(6, 2))

combo_to = ctk.CTkComboBox(root, values=currencies, width=260, height=38, font=font_main)
combo_to.set("USD")
combo_to.pack(pady=(0, 12))

button = ctk.CTkButton(root, text="Посчитать", width=260, height=42, font=font_main, command=calculate)
button.pack(pady=(4, 18))

root.mainloop()