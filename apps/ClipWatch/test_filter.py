from apps.ClipWatch.core.watcher import handle_clipboard

samples = [
    "   ",
    "https://example.com",
    "https://site.ru?token=ghp_1234567890",
    "ghp_1234567890",
    "Password=123",
    "просто заметка",
]

for item in samples:
    print(f"{item!r} -> {handle_clipboard(item)}")
