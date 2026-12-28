import hashlib


def count_lines_bytes(data: bytes):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    return lines, len(data)


def user_tag(user_id, username=None, first_name=None):
    if username:
        return f"@{username} ({user_id})"
    if first_name:
        return f"{first_name} ({user_id})"
    return str(user_id)


def short_uid(user_id):
    return hashlib.sha256(str(user_id).encode()).hexdigest()[:8]