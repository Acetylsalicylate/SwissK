SECRET_PREFIXES = ("ghp_", "github_pat_", "sk-", "xoxb-", "xoxp-", "AIza")
SECRET_MARKERS = ("password=", "passwd=", "api_key=", "apikey=", "token=", "secret=")


def handle_clipboard(text: str) -> str:
    clean = text.strip()
    if not clean:
        return "ignore"

    lowered = clean.casefold()
    if clean.startswith(SECRET_PREFIXES) or any(marker in lowered for marker in SECRET_MARKERS):
        return "ask_vault"

    if clean.startswith(("http://", "https://")) and " " not in clean:
        return "save_link"

    return "save_text"

