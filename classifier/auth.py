import secrets


def load_service_token(environ):
    token = environ.get("AI_CATEGORY_SERVICE_TOKEN", "").strip()
    if not token:
        raise RuntimeError("缺少 AI_CATEGORY_SERVICE_TOKEN")
    return token


def is_authorized(header_value, expected_token):
    scheme, _, token = (header_value or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        return False
    return secrets.compare_digest(token.encode(), expected_token.encode())
