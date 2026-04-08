import hashlib


def compute_sha256(text: str) -> str:
    """Compute SHA-256 hash of the exact UTF-8 bytes of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
