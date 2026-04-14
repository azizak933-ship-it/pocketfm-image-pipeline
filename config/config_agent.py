import json
from pathlib import Path

from models.config_model import PipelineConfig, ColumnMapping
from models.pipeline_state import PipelineState
from utils.logger import setup_logger, audit
from utils.validation import is_valid_google_sheet_url, is_valid_claude_project_url

log = setup_logger()
CONFIG_PATH = Path("data/config.json")


async def run(state: PipelineState):
    """Interactive config collection. Asks user for all project-specific settings."""
    # Check for existing config
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            existing = json.load(f)
        config = PipelineConfig.model_validate(existing)
        log.info(f"Existing config found: project='{config.project_name}'")
        print(f"\n  Sheet: {config.sheet_url}")
        print(f"  Tab: {config.sheet_tab_name}")
        print(f"  Claude: {config.claude_project_url}")
        print(f"  Model: {config.image_model}")
        print(f"  Aspect: {config.aspect_ratio}")
        choice = input("\nUse this config? [y/n/edit]: ").strip().lower()
        if choice == "y":
            state.config_path = str(CONFIG_PATH)
            return
        elif choice != "edit":
            pass  # Fall through to create new config

    print("\n--- Pipeline Configuration ---\n")

    # Project name
    project_name = input("Project name: ").strip()

    # Google Sheet
    sheet_url = ""
    while not is_valid_google_sheet_url(sheet_url):
        sheet_url = input("Google Sheet URL: ").strip()
        if not is_valid_google_sheet_url(sheet_url):
            print("  Invalid URL. Must be: https://docs.google.com/spreadsheets/d/...")

    sheet_tab = input("Sheet tab name [Sheet1]: ").strip() or "Sheet1"

    # Reference tabs
    print("\n--- Reference Tabs ---")
    print("These tabs contain character/location descriptions and image reference links.")
    print("Common names: CC (Character Compendium), LC (Location Compendium), Canvas")
    cc_tab = input("Character reference tab name [CC]: ").strip() or "CC"
    lc_tab = input("Location reference tab name [LC]: ").strip() or "LC"
    canvas_tab = input("Additional reference tab name (optional): ").strip() or ""

    # Column mapping
    print("\n--- Column Mapping ---")
    print("Enter column letters (e.g., A, B, C) or column header names.")
    row_id_col = input("Row ID column (unique identifier): ").strip()
    input_cols_raw = input("Input columns (comma-separated, sent to Claude): ").strip()
    input_cols = [c.strip() for c in input_cols_raw.split(",")]
    image_output_col = input("Image output column (where image URLs go): ").strip()
    status_col = input("Status column (pipeline tracking): ").strip()

    column_mapping = ColumnMapping(
        row_id=row_id_col,
        input_columns=input_cols,
        image_output=image_output_col,
        status=status_col,
    )

    # Default row range (used as fallback — overridden daily at run time)
    print("\n--- Default Row Range ---")
    print("This is the fallback. You'll be asked for today's rows at the start of each run.")
    start_row = int(input("Default start row [2]: ").strip() or "2")
    end_row_raw = input("Default end row [all]: ").strip()
    end_row = int(end_row_raw) if end_row_raw else None

    # Claude Project
    claude_url = ""
    while not is_valid_claude_project_url(claude_url):
        claude_url = input("Claude Project/Chat URL: ").strip()
        if not is_valid_claude_project_url(claude_url):
            print(
                "  Invalid URL. Must be: https://claude.ai/project/... or https://claude.ai/chat/..."
            )

    # Message template
    print(
        f"\nAvailable placeholders: {{row_data}} (all columns), or {{col_X}} for specific columns."
    )
    print(f"Your input columns: {input_cols}")
    template = input("Message template [{row_data}]: ").strip() or "{row_data}"

    # Image generation — model is ALWAYS Gemini 3 Pro
    print("\n--- Image Generation ---")
    print("Model: Gemini 3 Pro (always)")

    VALID_ASPECT_RATIOS = [
        "1:1",
        "16:9",
        "9:16",
        "4:3",
        "3:2",
        "2:3",
        "5:4",
        "4:5",
        "3:4",
        "21:9",
    ]
    print(f"\nAspect ratios: {', '.join(VALID_ASPECT_RATIOS)}")
    aspect_ratio = ""
    while aspect_ratio not in VALID_ASPECT_RATIOS:
        aspect_ratio = input("Aspect ratio: ").strip()
        if aspect_ratio not in VALID_ASPECT_RATIOS:
            print(f"  Invalid. Choose from: {', '.join(VALID_ASPECT_RATIOS)}")

    prompts_per_row = 0
    while prompts_per_row < 1 or prompts_per_row > 10:
        try:
            prompts_per_row = int(input("Number of prompts per row (1-10): ").strip())
        except ValueError:
            pass
        if prompts_per_row < 1 or prompts_per_row > 10:
            print("  Must be between 1 and 10")

    max_concurrent = int(input("Max concurrent image requests [3]: ").strip() or "3")

    # Check for API capture
    api_capture_path = Path("data/api_capture.json")
    if not api_capture_path.exists():
        log.warning(
            "No API capture file found. Run 'python main.py capture-api' first for image generation."
        )

    # Google Drive folder
    drive_folder = (
        input("Google Drive folder ID for image uploads (optional): ").strip() or None
    )

    # Claude timing
    claude_delay = float(
        input("Delay between Claude messages in seconds [5]: ").strip() or "5"
    )

    ref_tabs = [t for t in [cc_tab, lc_tab, canvas_tab] if t]

    config = PipelineConfig(
        project_name=project_name,
        sheet_url=sheet_url,
        sheet_tab_name=sheet_tab,
        cc_tab_name=cc_tab,
        lc_tab_name=lc_tab,
        canvas_tab_name=canvas_tab,
        ref_tabs=ref_tabs,
        column_mapping=column_mapping,
        start_row=start_row,
        end_row=end_row,
        claude_project_url=claude_url,
        message_template=template,
        image_model="gemini-3-pro",  # always
        aspect_ratio=aspect_ratio,
        prompts_per_row=prompts_per_row,
        max_concurrent_images=max_concurrent,
        claude_delay_seconds=claude_delay,
        google_drive_folder_id=drive_folder,
    )

    # Confirm
    print("\n--- Configuration Summary ---")
    print(json.dumps(config.model_dump(mode="json"), indent=2, default=str))
    confirm = input("\nType CONFIRM to proceed: ").strip()
    if confirm != "CONFIRM":
        raise RuntimeError("Configuration not confirmed. Aborting.")

    config.confirmed = True
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        f.write(config.model_dump_json(indent=2))

    state.config_path = str(CONFIG_PATH)
    audit("CONFIG", "-", "config_saved", f"project={project_name}")
    log.info(f"Config saved to {CONFIG_PATH}")
