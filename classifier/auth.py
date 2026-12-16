import secrets


def load_service_token(environ):
    token = environ.get("AI_CATEGORY_SERVICE_TOKEN", "").strip()
    if not token:
        raise RuntimeError("缺少 AI_CATEGORY_SERVICE_TOKEN")
    return token


def token_matches(provided_token, expected_token):
    return secrets.compare_digest(provided_token.encode(), expected_token.encode())
