from urllib.parse import urlsplit

def get_safe_url_history_content(url: str) -> str:
    """
    Store only the hostname in scan history.
    Never persist URL credentials, paths, query parameters or fragments.
    """
    if not isinstance(url, str) or not url.strip():
        return "URL scan"
    try:
        parsed = urlsplit(url.strip())
        hostname = parsed.hostname
        if not hostname:
            return "URL scan"

        return f"URL scan: {hostname.lower()}"

    except ValueError:
        return "URL scan"

def get_safe_combined_history_content(data: dict) -> str:
    """
    Store only the names of modules used in a combined assessment.
    Do not persist submitted messages, URLs, QR contents or payment data.
    """

    if not isinstance(data, dict):
        return "Combined risk assessment"

    module_names = [
        name
        for name in (
    "text_result",
    "url_result",
    "qr_result",
    "social_result",
    "transaction_result"
    )
        if data.get(name) is not None
    ]

    if not module_names:
        return "Combined risk assessment"

    readable_names = ", ".join(
        name.replace("_result", "").upper()
        for name in module_names
    )

    return f"Combined risk assessment: {readable_names}"