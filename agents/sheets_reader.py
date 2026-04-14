import json
import re
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials

from models.config_model import PipelineConfig
from models.pipeline_state import PipelineState, RowProgress
from models.row_data import RowData
from orchestrator.checkpoint import save_checkpoint
from utils.character_bible import extract_from_gspread, save_bible
from utils.logger import setup_logger, audit
from utils.validation import validate_row_ids_unique

log = setup_logger()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _get_gspread_client() -> gspread.Client:
    """Authenticate with Google Sheets using service account or OAuth."""
    import os

    creds_path = os.environ.get("GOOGLE_CREDS_PATH", "credentials.json")
    if not Path(creds_path).exists():
        raise FileNotFoundError(
            f"Google credentials not found at {creds_path}. "
            f"Set GOOGLE_CREDS_PATH env var or place credentials.json in project root."
        )
    creds = Credentials.from_service_account_file(creds_path, scopes=SCOPES)
    return gspread.authorize(creds)


def _extract_sheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", url)
    if not match:
        raise ValueError(f"Cannot extract sheet ID from URL: {url}")
    return match.group(1)


def _col_letter_to_index(letter: str) -> int:
    """Convert column letter (A, B, ..., Z, AA, AB, ...) to 0-indexed number."""
    letter = letter.upper()
    result = 0
    for char in letter:
        result = result * 26 + (ord(char) - ord("A") + 1)
    return result - 1


async def run(state: PipelineState):
    """Read rows from Google Sheet and populate state."""
    config = PipelineConfig.model_validate(
        json.loads(Path(state.config_path).read_text())
    )

    log.info(f"Connecting to Google Sheet: {config.sheet_url}")
    client = _get_gspread_client()
    sheet_id = _extract_sheet_id(config.sheet_url)
    spreadsheet = client.open_by_key(sheet_id)
    worksheet = spreadsheet.worksheet(config.sheet_tab_name)

    all_values = worksheet.get_all_values()
    if not all_values:
        raise RuntimeError("Sheet is empty")

    header = all_values[0]
    log.info(f"Header row: {header}")

    # Determine column indices
    def resolve_col(col_ref: str) -> int:
        """Resolve a column reference — either a letter (A, B) or a header name."""
        if len(col_ref) <= 2 and col_ref.isalpha():
            return _col_letter_to_index(col_ref)
        # Try matching by header name
        for i, h in enumerate(header):
            if h.strip().lower() == col_ref.strip().lower():
                return i
        raise ValueError(f"Column '{col_ref}' not found in header: {header}")

    rid_idx = resolve_col(config.column_mapping.row_id)
    input_indices = [
        (col, resolve_col(col)) for col in config.column_mapping.input_columns
    ]
    output_idx = resolve_col(config.column_mapping.image_output)

    # CD comments column (optional)
    cd_comments_idx = None
    if config.column_mapping.cd_comments:
        try:
            cd_comments_idx = resolve_col(config.column_mapping.cd_comments)
            log.info(
                f"CD Comments column: {config.column_mapping.cd_comments} (index {cd_comments_idx})"
            )
        except ValueError:
            log.warning(
                f"CD Comments column '{config.column_mapping.cd_comments}' not found, skipping"
            )

    # Read data rows
    start = config.start_row - 1  # Convert to 0-indexed
    end = config.end_row if config.end_row else len(all_values)
    data_rows = all_values[start:end]

    rows: list[RowData] = []
    skipped = 0

    for i, row_values in enumerate(data_rows):
        actual_row_num = start + i + 1  # 1-indexed sheet row number
        if rid_idx >= len(row_values):
            continue

        row_id = str(row_values[rid_idx]).strip()
        if not row_id:
            continue

        # Skip rows that already have images (for resume)
        if output_idx < len(row_values) and row_values[output_idx].strip():
            skipped += 1
            continue

        # Check if this row was already processed in a previous run
        if row_id in state.rows and state.rows[row_id].status == "written_back":
            skipped += 1
            continue

        data = {}
        for col_ref, col_idx in input_indices:
            val = row_values[col_idx] if col_idx < len(row_values) else ""
            data[col_ref] = val

        # Read CD comments if column is configured
        cd_comments = ""
        if cd_comments_idx is not None and cd_comments_idx < len(row_values):
            cd_comments = str(row_values[cd_comments_idx]).strip()

        rows.append(
            RowData(
                row_id=row_id,
                row_index=actual_row_num,
                data=data,
                cd_comments=cd_comments,
            )
        )

    # Validate unique row IDs
    row_ids = [r.row_id for r in rows]
    unique_ok, duplicates = validate_row_ids_unique(row_ids)
    if not unique_ok:
        raise RuntimeError(f"Duplicate row IDs found: {duplicates}")

    # Populate state
    for row in rows:
        if row.row_id not in state.rows:
            state.rows[row.row_id] = RowProgress(
                row_id=row.row_id,
                row_index=row.row_index,
            )

    state.total_rows = len(rows)

    # Save row data for use by later stages
    rows_data_path = Path("data/rows.json")
    with open(rows_data_path, "w") as f:
        f.write(json.dumps([r.model_dump() for r in rows], indent=2))

    # --- Auto-extract character bible from CC tab ---
    if config.cc_tab_name:
        try:
            cc_worksheet = spreadsheet.worksheet(config.cc_tab_name)
            characters = extract_from_gspread(cc_worksheet)
            if characters:
                save_bible(characters, config.character_bible_path)
                log.info(
                    f"Character bible auto-extracted: {len(characters)} characters from '{config.cc_tab_name}' tab"
                )
                audit("READ", "-", "bible_extracted", f"characters={len(characters)}")
            else:
                log.info(
                    f"CC tab '{config.cc_tab_name}' found but no characters extracted"
                )
        except gspread.exceptions.WorksheetNotFound:
            log.info(
                f"No '{config.cc_tab_name}' tab found — skipping character bible extraction"
            )

    save_checkpoint(state)
    log.info(f"Read {len(rows)} rows to process ({skipped} skipped as already done)")
    audit("READ", "-", "rows_read", f"total={len(rows)}, skipped={skipped}")
