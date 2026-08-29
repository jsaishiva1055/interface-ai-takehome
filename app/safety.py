from urllib.parse import urlparse


ALLOWED_HOSTS = {
    "127.0.0.1:8000"
}

ALLOWED_ROUTES = {
    "/",
    "/search",
    "/approve",
}

ALLOWED_ACTIONS = {
    "fill",
    "click",
    "extract",
}

RISKY_ACTIONS = {
    "delete",
    "transfer_money",
    "submit_payment",
}


def check_url(url):
    parsed = urlparse(url)

    if parsed.netloc not in ALLOWED_HOSTS:
        return False, f"Blocked host: {parsed.netloc}"

    if parsed.path not in ALLOWED_ROUTES:
        return False, f"Blocked route: {parsed.path}"

    return True, "URL allowed"


def check_action(action):
    if action in RISKY_ACTIONS:
        return False, f"Risky action blocked: {action}"

    if action not in ALLOWED_ACTIONS:
        return False, f"Action not allowed: {action}"

    return True, "Action allowed"


def redact_value(name, value):
    sensitive_names = {
        "password",
        "ssn",
        "token",
        "secret",
        "api_key",
    }

    if name.lower() in sensitive_names:
        return "[REDACTED]"

    return value