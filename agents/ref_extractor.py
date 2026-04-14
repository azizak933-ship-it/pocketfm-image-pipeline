"""
EXTRACT_REFS Stage
==================
Reads reference tabs (CC, LC, Canvas, etc.) from the Google Sheet.
For each entry found:
  - Extracts name, description, and IMAGE LINK column values
  - Uploads any new source image URLs to PocketFM GCS (via sign endpoint)
  - Caches the returned GCS public_url in character_bible.json / location_bible.json
  - Skips URLs already uploaded (already GCS uploads/ URLs)

Runs once per project setup, then only re-runs if new refs are added to the sheet.
"""

import json
import httpx
from pathlib import Path

from models.config_model import PipelineConfig
from models.pipeline_state import PipelineState
from utils.logger import setup_logger, audit

log = setup_logger()

POCKETFM_SIGN_URL = "https://gen-axis.pocketfm.com/api/playground/upload/sign/"
GCS_PREFIX = "https://storage.googleapis.com/prod-pocketfm-generative-ai/playground/uploads/"


def _is_gcs_uploaded(url: str) -> bool:
    """Already a PocketFM GCS uploads/ URL — no need to re-upload."""
    return url.startswith(GCS_PREFIX)


def _load_cookies(api_capture_path: str) -> dict:
    """Load auth cookies from captured API spec."""
    p = Path(api_capture_path)
    if not p.exists():
        raise RuntimeError(
            f"No API capture file at {api_capture_path}. Run 'python main.py capture-api' first."
        )
    data = json.loads(p.read_text())
    cookies = data.get("cookies", {})
    if not cookies:
        raise RuntimeError("No cookies found in api_capture.json. Re-run capture-api.")
    return cookies


def _parse_ref_tab(ws, tab_type: str) -> list[dict]:
    """
    Parse a reference tab (CC or LC style).
    Structure: Col A = name, Col B = description, remaining cols alternate
               PROMPT | IMAGE LINK | IMAGE (formula, skip) | PROMPT | IMAGE LINK | ...
    Returns list of {name, description, reference_images: [source_urls]}
    """
    entries = []
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return entries

    header = rows[0]
    # Find all IMAGE LINK column indices
    image_link_cols = [
        i for i, h in enumerate(header)
        if h and "IMAGE LINK" in str(h).upper()
    ]
    log.info(f"  Tab columns: {list(header)}")
    log.info(f"  IMAGE LINK columns at indices: {image_link_cols}")

    for row in rows[1:]:
        name = row[0] if row[0] else None
        if not name:
            continue
        name = str(name).strip()
        description = str(row[1]).strip() if len(row) > 1 and row[1] else ""

        # Collect all non-empty image links from IMAGE LINK columns
        image_urls = []
        for col_idx in image_link_cols:
            if col_idx < len(row) and row[col_idx]:
                url = str(row[col_idx]).strip()
                if url.startswith("http"):
                    image_urls.append(url)

        entries.append({
            "name": name,
            "description": description,
            "reference_images": image_urls,
            "_tab_type": tab_type,
        })

    return entries


async def _upload_to_gcs(source_url: str, cookies: dict, client: httpx.AsyncClient) -> str:
    """Upload a source image URL to PocketFM GCS. Returns the permanent public_url."""
    if _is_gcs_uploaded(source_url):
        log.info(f"    Already GCS: {source_url[-40:]}")
        return source_url

    log.info(f"    Uploading: {source_url[-60:]}")

    # Step 1: get signed upload URL
    sign_resp = await client.post(
        POCKETFM_SIGN_URL,
        json={"file_type": "image/png", "extension": "png"},
        cookies=cookies,
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    sign_resp.raise_for_status()
    sign_data = sign_resp.json()
    upload_url = sign_data["upload_url"]
    public_url = sign_data["public_url"]

    # Step 2: fetch source image
    img_resp = await client.get(source_url, timeout=60, follow_redirects=True)
    img_resp.raise_for_status()
    blob = img_resp.content

    # Step 3: PUT to signed URL
    put_resp = await client.put(
        upload_url,
        content=blob,
        headers={"Content-Type": "image/png"},
        timeout=60,
    )
    put_resp.raise_for_status()

    log.info(f"    → GCS: {public_url[-40:]}")
    return public_url


def _load_bible(path: str) -> list[dict]:
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text())
    return []


def _save_bible(path: str, entries: list[dict]):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    # Strip internal _tab_type field before saving
    clean = [{k: v for k, v in e.items() if k != "_tab_type"} for e in entries]
    Path(path).write_text(json.dumps(clean, indent=2, ensure_ascii=False))


def _merge_entries(existing: list[dict], new_entries: list[dict]) -> list[dict]:
    """Merge new entries into existing bible. Updates refs for existing names, adds new ones."""
    existing_map = {e["name"].upper(): e for e in existing}
    for entry in new_entries:
        key = entry["name"].upper()
        if key in existing_map:
            # Merge reference_images — keep existing GCS URLs, add new source URLs
            existing_refs = existing_map[key].get("reference_images", [])
            new_refs = entry.get("reference_images", [])
            merged = list(existing_refs)
            for url in new_refs:
                if url not in merged:
                    merged.append(url)
            existing_map[key]["reference_images"] = merged
            # Update description if new one is richer
            if entry.get("description") and len(entry["description"]) > len(existing_map[key].get("description", "")):
                existing_map[key]["description"] = entry["description"]
        else:
            existing_map[key] = entry
    return list(existing_map.values())


async def run(state: PipelineState):
    """Extract character and location references from sheet tabs and upload to PocketFM GCS."""
    config = PipelineConfig.model_validate(
        json.loads(Path(state.config_path).read_text())
    )

    # Determine which tabs to read
    tabs_to_read = []
    if config.cc_tab_name:
        tabs_to_read.append((config.cc_tab_name, "character"))
    if config.lc_tab_name:
        tabs_to_read.append((config.lc_tab_name, "location"))
    if config.canvas_tab_name:
        tabs_to_read.append((config.canvas_tab_name, "character"))  # treat Canvas as character refs

    if not tabs_to_read:
        log.info("No reference tabs configured. Skipping EXTRACT_REFS.")
        return

    # Check if Google Sheets credentials exist
    creds_path = Path("credentials.json")
    if not creds_path.exists():
        log.warning(
            "No credentials.json found. Cannot read reference tabs from sheet.\n"
            "  → Populate data/character_bible.json and data/location_bible.json manually.\n"
            "  → Or add credentials.json and re-run this stage."
        )
        return

    # Load auth cookies for PocketFM GCS upload
    api_capture_path = "data/api_capture.json"
    try:
        cookies = _load_cookies(api_capture_path)
    except RuntimeError as e:
        log.warning(f"Cannot upload to GCS: {e}")
        log.warning("Reference images will use source URLs. Run capture-api first for GCS upload.")
        cookies = {}

    # Read reference tabs from Google Sheet
    import gspread
    from google.oauth2.service_account import Credentials

    scopes = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_file(str(creds_path), scopes=scopes)
    gc = gspread.authorize(creds)

    sheet_id = config.sheet_url.split("/d/")[1].split("/")[0]
    spreadsheet = gc.open_by_key(sheet_id)

    all_characters = _load_bible(config.character_bible_path)
    all_locations = _load_bible(config.location_bible_path)

    async with httpx.AsyncClient() as client:
        for tab_name, tab_type in tabs_to_read:
            try:
                worksheet = spreadsheet.worksheet(tab_name)
            except Exception:
                log.warning(f"Tab '{tab_name}' not found in spreadsheet — skipping.")
                continue

            log.info(f"\nReading tab '{tab_name}' ({tab_type} references)...")

            # Get raw data using openpyxl-style parsing via gspread
            raw_rows = worksheet.get_all_values()
            if not raw_rows:
                log.warning(f"  Tab '{tab_name}' is empty.")
                continue

            header = raw_rows[0]
            image_link_cols = [
                i for i, h in enumerate(header)
                if "IMAGE LINK" in str(h).upper()
            ]
            log.info(f"  Columns: {header}")
            log.info(f"  IMAGE LINK columns at indices: {image_link_cols}")

            new_entries = []
            for row in raw_rows[1:]:
                name = row[0].strip() if row and row[0] else None
                if not name:
                    continue
                description = row[1].strip() if len(row) > 1 else ""
                image_urls = []
                for col_idx in image_link_cols:
                    if col_idx < len(row) and row[col_idx]:
                        url = row[col_idx].strip()
                        if url.startswith("http"):
                            image_urls.append(url)

                new_entries.append({
                    "name": name,
                    "description": description,
                    "reference_images": image_urls,
                })

            log.info(f"  Found {len(new_entries)} entries in '{tab_name}'")

            # Upload source URLs to GCS if cookies available
            if cookies:
                for entry in new_entries:
                    uploaded = []
                    for url in entry["reference_images"]:
                        try:
                            gcs_url = await _upload_to_gcs(url, cookies, client)
                            uploaded.append(gcs_url)
                        except Exception as e:
                            log.warning(f"    Upload failed for {url}: {e} — keeping source URL")
                            uploaded.append(url)
                    entry["reference_images"] = uploaded
                    audit("EXTRACT_REFS", entry["name"], "refs_uploaded",
                          f"{len(uploaded)} images")

            # Merge into the appropriate bible
            if tab_type == "character":
                all_characters = _merge_entries(all_characters, new_entries)
            else:
                all_locations = _merge_entries(all_locations, new_entries)

    # Save updated bibles
    _save_bible(config.character_bible_path, all_characters)
    _save_bible(config.location_bible_path, all_locations)

    log.info(f"\nCharacter bible: {len(all_characters)} entries → {config.character_bible_path}")
    log.info(f"Location bible:  {len(all_locations)} entries → {config.location_bible_path}")
    audit("EXTRACT_REFS", "-", "bibles_saved",
          f"characters={len(all_characters)} locations={len(all_locations)}")
