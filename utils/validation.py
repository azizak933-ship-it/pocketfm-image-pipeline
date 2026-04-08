import re
from pathlib import Path


def is_valid_google_sheet_url(url: str) -> bool:
    return bool(re.match(r"https://docs\.google\.com/spreadsheets/d/[a-zA-Z0-9_-]+", url))


def is_valid_claude_project_url(url: str) -> bool:
    return bool(re.match(r"https://claude\.ai/(project|chat)/[a-zA-Z0-9_-]+", url))


def is_valid_image_file(path: str) -> bool:
    """Check if a file exists and has valid image header bytes."""
    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        return False
    with open(p, "rb") as f:
        header = f.read(8)
    png_magic = b"\x89PNG\r\n\x1a\n"
    jpeg_magic = b"\xff\xd8\xff"
    webp_magic = b"RIFF"
    return (
        header[:8] == png_magic
        or header[:3] == jpeg_magic
        or header[:4] == webp_magic
    )


def validate_row_ids_unique(row_ids: list[str]) -> tuple[bool, list[str]]:
    """Check that all row IDs are unique. Returns (ok, list_of_duplicates)."""
    seen = {}
    duplicates = []
    for rid in row_ids:
        if rid in seen:
            duplicates.append(rid)
        seen[rid] = True
    return len(duplicates) == 0, duplicates
