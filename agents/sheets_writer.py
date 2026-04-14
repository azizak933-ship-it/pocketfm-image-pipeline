import json
import os
import re
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from models.config_model import PipelineConfig
from models.pipeline_state import PipelineState
from orchestrator.checkpoint import save_checkpoint
from utils.logger import setup_logger, audit

log = setup_logger()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _get_credentials():
    creds_path = os.environ.get("GOOGLE_CREDS_PATH", "credentials.json")
    return Credentials.from_service_account_file(creds_path, scopes=SCOPES)


def _upload_to_drive(file_path: str, folder_id: str, creds) -> str:
    """Upload an image to Google Drive and return the shareable URL."""
    service = build("drive", "v3", credentials=creds)
    file_name = Path(file_path).name
    file_metadata = {"name": file_name, "parents": [folder_id]}
    media = MediaFileUpload(file_path, resumable=True)
    uploaded = (
        service.files()
        .create(body=file_metadata, media_body=media, fields="id")
        .execute()
    )
    file_id = uploaded["id"]

    # Make publicly viewable
    service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()

    return f"https://drive.google.com/uc?id={file_id}"


def _extract_sheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", url)
    return match.group(1)


def _col_letter_to_index(letter: str) -> int:
    letter = letter.upper()
    result = 0
    for char in letter:
        result = result * 26 + (ord(char) - ord("A") + 1)
    return result - 1


def _index_to_col_letter(index: int) -> str:
    """Convert 0-indexed column number to letter (0=A, 1=B, ..., 25=Z, 26=AA)."""
    result = ""
    while index >= 0:
        result = chr(index % 26 + ord("A")) + result
        index = index // 26 - 1
    return result


async def run(state: PipelineState):
    """Upload images to Drive and write URLs back to respective sheet rows."""
    config = PipelineConfig.model_validate(
        json.loads(Path(state.config_path).read_text())
    )

    creds = _get_credentials()
    client = gspread.authorize(creds)
    sheet_id = _extract_sheet_id(config.sheet_url)
    spreadsheet = client.open_by_key(sheet_id)
    worksheet = spreadsheet.worksheet(config.sheet_tab_name)

    header = worksheet.row_values(1)

    # Resolve output column index
    col_ref = config.column_mapping.image_output
    if len(col_ref) <= 2 and col_ref.isalpha():
        output_col_idx = _col_letter_to_index(col_ref)
    else:
        output_col_idx = next(
            i
            for i, h in enumerate(header)
            if h.strip().lower() == col_ref.strip().lower()
        )

    # Resolve status column index
    status_ref = config.column_mapping.status
    if len(status_ref) <= 2 and status_ref.isalpha():
        status_col_idx = _col_letter_to_index(status_ref)
    else:
        status_col_idx = next(
            i
            for i, h in enumerate(header)
            if h.strip().lower() == status_ref.strip().lower()
        )

    output_col_letter = _index_to_col_letter(output_col_idx)
    status_col_letter = _index_to_col_letter(status_col_idx)

    processed = 0
    for row_id, progress in state.rows.items():
        if progress.status != "images_generated":
            continue

        row_num = progress.row_index
        image_paths = progress.image_paths
        image_urls = []

        # Upload images to Drive
        if config.google_drive_folder_id:
            for img_path in image_paths:
                if Path(img_path).exists():
                    url = _upload_to_drive(
                        img_path, config.google_drive_folder_id, creds
                    )
                    image_urls.append(url)
                    log.info(f"  Uploaded {Path(img_path).name} -> {url}")
                else:
                    log.warning(f"  Image not found: {img_path}")
        else:
            # Use local paths as placeholder — user can configure Drive later
            image_urls = image_paths

        # Write URLs to sheet (join multiple with newline)
        urls_text = "\n".join(image_urls)
        cell_ref = f"{output_col_letter}{row_num}"
        worksheet.update_acell(cell_ref, urls_text)

        # Write status
        status_ref = f"{status_col_letter}{row_num}"
        worksheet.update_acell(status_ref, "DONE")

        # Verify write
        written = worksheet.acell(cell_ref).value
        if not written:
            log.error(f"  Write verification failed for row {row_id} at {cell_ref}")
            progress.status = "failed"
            progress.error = "Write verification failed"
        else:
            progress.status = "written_back"
            progress.image_urls = image_urls
            processed += 1
            audit("WRITE_BACK", row_id, "images_written", f"urls={len(image_urls)}")

        save_checkpoint(state)
        log.info(f"[{processed}/{state.total_rows}] Row {row_id} written back")

    log.info(f"Write-back complete: {processed} rows updated")
