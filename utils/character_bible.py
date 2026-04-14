"""
Character & Location Bible — manages reference data for image generation.

Characters: extracted from CC sheet (names, descriptions, aliases, reference image URLs).
Locations: manually curated (name, aliases, reference image URLs).

Both are used to match against prompts and attach the right reference images
to each generation call, so characters/locations stay visually consistent.
"""

import json
import re
from pathlib import Path
from typing import Optional

from utils.logger import setup_logger

log = setup_logger()

BIBLE_PATH = Path("data/character_bible.json")
LOCATION_BIBLE_PATH = Path("data/location_bible.json")


def extract_from_gspread(worksheet) -> list[dict]:
    """Extract character bible from an already-opened gspread Worksheet.

    Used by sheets_reader.py during the READ stage — avoids re-authenticating.
    Same extraction logic as extract_from_sheet(), just takes the worksheet directly.
    """
    all_values = worksheet.get_all_values()

    characters = []
    for row in all_values[1:]:  # Skip header
        name = (row[0] if len(row) > 0 else "").strip()
        if not name:
            continue

        desc = row[1] if len(row) > 1 else ""
        ref1 = (row[3] if len(row) > 3 else "").strip()  # Column D
        ref2 = (row[6] if len(row) > 6 else "").strip()  # Column G

        ref_images = [url for url in [ref1, ref2] if url and url.startswith("http")]
        aliases = _build_aliases(name)

        characters.append(
            {
                "name": name.upper(),
                "aliases": aliases,
                "description": desc,
                "reference_images": ref_images,
            }
        )

    return characters


def extract_from_sheet(sheet_url: str, tab_name: str = "CC") -> list[dict]:
    """Extract character bible from the CC sheet of the Excel/Google Sheet.

    Returns list of character entries with:
    - name: canonical name (e.g., "NOAH SMITH")
    - aliases: list of name variations to match in prompts
    - description: physical/costume description
    - reference_images: list of image URLs
    """
    import gspread
    from google.oauth2.service_account import Credentials
    import os

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
    ]

    creds_path = os.environ.get("GOOGLE_CREDS_PATH", "credentials.json")
    creds = Credentials.from_service_account_file(creds_path, scopes=SCOPES)
    client = gspread.authorize(creds)

    sheet_id_match = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", sheet_url)
    if not sheet_id_match:
        raise ValueError(f"Cannot extract sheet ID from URL: {sheet_url}")

    spreadsheet = client.open_by_key(sheet_id_match.group(1))
    worksheet = spreadsheet.worksheet(tab_name)
    all_values = worksheet.get_all_values()

    characters = []
    for row in all_values[1:]:  # Skip header
        name = (row[0] if len(row) > 0 else "").strip()
        if not name:
            continue

        desc = row[1] if len(row) > 1 else ""
        ref1 = (row[3] if len(row) > 3 else "").strip()  # Column D
        ref2 = (row[6] if len(row) > 6 else "").strip()  # Column G

        ref_images = [url for url in [ref1, ref2] if url and url.startswith("http")]

        # Build aliases for matching
        aliases = _build_aliases(name)

        characters.append(
            {
                "name": name.upper(),
                "aliases": aliases,
                "description": desc,
                "reference_images": ref_images,
            }
        )

    return characters


def extract_from_excel(excel_path: str, tab_name: str = "CC") -> list[dict]:
    """Extract character bible from a local Excel file's CC sheet."""
    import openpyxl

    wb = openpyxl.load_workbook(excel_path, data_only=True)
    if tab_name not in wb.sheetnames:
        raise ValueError(f"Tab '{tab_name}' not found. Available: {wb.sheetnames}")

    ws = wb[tab_name]
    characters = []

    for row in ws.iter_rows(min_row=2, values_only=False):
        name = str(row[0].value or "").strip()
        if not name:
            continue

        desc = str(row[1].value or "")
        ref1 = str(row[3].value or "").strip() if len(row) > 3 else ""  # Column D
        ref2 = str(row[6].value or "").strip() if len(row) > 6 else ""  # Column G

        ref_images = [url for url in [ref1, ref2] if url and url.startswith("http")]

        aliases = _build_aliases(name)

        characters.append(
            {
                "name": name.upper(),
                "aliases": aliases,
                "description": desc,
                "reference_images": ref_images,
            }
        )

    return characters


def _build_aliases(name: str) -> list[str]:
    """Build a list of name variations for matching in prompts.

    E.g., "HUGO [Tom]" → ["HUGO", "TOM", "HUGO TOM"]
         "SALLY/ EMMA" → ["SALLY", "EMMA", "SALLY EMMA"]
         "LIAM CARSON (HOSPITAL)" → ["LIAM CARSON", "LIAM CARSON HOSPITAL", "LIAM"]
    """
    aliases = set()

    # Clean up brackets, slashes, parens
    clean = name.upper()
    clean = re.sub(r"[/\\]", " ", clean)

    # Extract bracketed/parenthesized parts as separate aliases
    brackets = re.findall(r"[\[\(](.*?)[\]\)]", clean)
    for b in brackets:
        b = b.strip()
        if b:
            aliases.add(b)

    # Remove brackets/parens for the base name
    base = re.sub(r"[\[\(].*?[\]\)]", "", clean).strip()
    base = re.sub(r"\s+", " ", base)

    aliases.add(base)

    # First name only (if multi-word)
    parts = base.split()
    if len(parts) > 1:
        aliases.add(parts[0])

    return list(aliases)


def save_bible(characters: list[dict], path: str = str(BIBLE_PATH)):
    """Save character bible to JSON file."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(characters, f, indent=2)
    log.info(f"Character bible saved: {len(characters)} characters → {path}")


def load_bible(path: str = str(BIBLE_PATH)) -> list[dict]:
    """Load character bible from JSON file."""
    p = Path(path)
    if not p.exists():
        log.warning(f"Character bible not found at {path}")
        return []
    with open(p) as f:
        return json.load(f)


def find_characters_in_prompt(prompt: str, bible: list[dict]) -> list[dict]:
    """Find which characters from the bible are mentioned in a prompt.

    Returns matching character entries (with reference images).
    """
    matches = []
    prompt_upper = prompt.upper()

    for char in bible:
        for alias in char["aliases"]:
            # Use word boundary matching to avoid false positives
            pattern = r"\b" + re.escape(alias) + r"\b"
            if re.search(pattern, prompt_upper):
                matches.append(char)
                break  # Don't match same character twice

    return matches


def get_reference_images_for_prompt(
    prompt: str, bible: list[dict], max_images: int = 10
) -> list[str]:
    """Get all reference image URLs for characters mentioned in a prompt.

    Returns up to max_images URLs (PocketFM playground limit is 10).
    """
    characters = find_characters_in_prompt(prompt, bible)
    urls = []
    for char in characters:
        for url in char["reference_images"]:
            if url not in urls:
                urls.append(url)
            if len(urls) >= max_images:
                return urls

    if characters:
        names = [c["name"] for c in characters]
        log.info(
            f"  Reference images: {len(urls)} images for characters: {', '.join(names)}"
        )

    return urls


# ─── Location Bible ───────────────────────────────────────────────────────────


def save_location_bible(locations: list[dict], path: str = str(LOCATION_BIBLE_PATH)):
    """Save location bible to JSON file."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(locations, f, indent=2)
    log.info(f"Location bible saved: {len(locations)} locations → {path}")


def load_location_bible(path: str = str(LOCATION_BIBLE_PATH)) -> list[dict]:
    """Load location bible from JSON file."""
    p = Path(path)
    if not p.exists():
        return []
    with open(p) as f:
        return json.load(f)


def add_location(
    name: str,
    aliases: list[str] = None,
    description: str = "",
    reference_images: list[str] = None,
    path: str = str(LOCATION_BIBLE_PATH),
):
    """Add or update a location in the location bible.

    Usage:
        add_location("Fast Food Kitchen", aliases=["kitchen", "fast food counter"],
                     reference_images=["https://..."])
    """
    locations = load_location_bible(path)

    # Check if location already exists (update it)
    for loc in locations:
        if loc["name"].upper() == name.upper():
            if aliases:
                loc["aliases"] = list(
                    set(loc["aliases"] + [a.upper() for a in aliases])
                )
            if description:
                loc["description"] = description
            if reference_images:
                loc["reference_images"] = list(
                    set(loc.get("reference_images", []) + reference_images)
                )
            save_location_bible(locations, path)
            log.info(f"Updated location: {name}")
            return

    # Add new location
    all_aliases = [name.upper()]
    if aliases:
        all_aliases += [a.upper() for a in aliases]

    locations.append(
        {
            "name": name.upper(),
            "aliases": list(set(all_aliases)),
            "description": description,
            "reference_images": reference_images or [],
        }
    )
    save_location_bible(locations, path)
    log.info(f"Added location: {name}")


def find_locations_in_prompt(prompt: str, locations: list[dict]) -> list[dict]:
    """Find which locations from the bible are mentioned in a prompt."""
    matches = []
    prompt_upper = prompt.upper()

    for loc in locations:
        for alias in loc["aliases"]:
            pattern = r"\b" + re.escape(alias) + r"\b"
            if re.search(pattern, prompt_upper):
                matches.append(loc)
                break

    return matches


def get_all_reference_images_for_prompt(
    prompt: str,
    character_bible: list[dict],
    location_bible: list[dict],
    max_images: int = 10,
) -> list[str]:
    """Get reference image URLs for BOTH characters AND locations in a prompt.

    Characters get priority — their references are added first.
    Location references fill the remaining slots up to max_images.
    """
    urls = []

    # Characters first (higher priority for visual consistency)
    characters = find_characters_in_prompt(prompt, character_bible)
    for char in characters:
        for url in char["reference_images"]:
            if url not in urls:
                urls.append(url)
            if len(urls) >= max_images:
                break

    # Then locations
    if len(urls) < max_images:
        locations = find_locations_in_prompt(prompt, location_bible)
        for loc in locations:
            for url in loc.get("reference_images", []):
                if url not in urls:
                    urls.append(url)
                if len(urls) >= max_images:
                    break

    matched_chars = [c["name"] for c in characters] if characters else []
    matched_locs = (
        [l["name"] for l in find_locations_in_prompt(prompt, location_bible)]
        if location_bible
        else []
    )
    if matched_chars or matched_locs:
        log.info(
            f"  References: {len(urls)} images (chars: {matched_chars}, locs: {matched_locs})"
        )

    return urls
