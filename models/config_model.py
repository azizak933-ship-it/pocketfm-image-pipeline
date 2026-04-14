from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PromptGenMethod(str, Enum):
    OLLAMA = "ollama"  # Direct Ollama API (localhost:11434) — FREE
    OPENCLAW = "openclaw"  # OpenClaw UI API (localhost:18789) — FREE
    CLAUDE_UI = "claude_ui"  # Claude.ai browser automation — uses subscription


class ColumnMapping(BaseModel):
    row_id: str = Field(description="Column letter/name for unique row identifier")
    input_columns: list[str] = Field(
        description="Column letters/names to feed to prompt generator"
    )
    image_output: str = Field(description="Column letter/name where image URLs go")
    status: str = Field(description="Column letter/name for pipeline status tracking")
    cd_comments: str = Field(
        default="",
        description="Column letter/name for Continuity Director comments (optional)",
    )
    prompt_output: str = Field(
        default="",
        description="Column letter/name where generated prompts are written (optional)",
    )


class PipelineConfig(BaseModel):
    project_name: str
    sheet_url: str
    sheet_tab_name: str = "Sheet1"
    column_mapping: ColumnMapping
    start_row: int = Field(
        default=2, description="First data row (1-indexed, skip header)"
    )
    end_row: Optional[int] = Field(
        default=None, description="Last data row, None = all rows"
    )

    # --- Prompt Generation (choose one method) ---
    prompt_gen_method: PromptGenMethod = Field(
        default=PromptGenMethod.OLLAMA,
        description="Which backend to use for prompt generation",
    )
    message_template: str = Field(
        default="{row_data}",
        description="Template for composing the message. Use {col_X} for column values, {row_data} for all.",
    )

    # Ollama settings (FREE — direct local API)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_model: str = Field(default="llama3.3:70b")

    # OpenClaw settings (FREE — local UI API)
    openclaw_base_url: str = Field(default="http://127.0.0.1:18789")
    openclaw_model: str = Field(default="meta/llama-3.3-70b-ins")
    openclaw_api_key: str = Field(default="not-needed")
    openclaw_system_prompt: str = Field(default="")
    openclaw_custom_instructions: str = Field(default="")

    # Claude.ai UI settings (uses existing subscription)
    claude_project_url: str = Field(
        default="", description="URL of the Claude Project chat"
    )
    claude_delay_seconds: float = Field(default=5.0)
    response_stabilize_seconds: float = Field(default=3.0)

    # --- Continuity Director ---
    cd_system_prompt_path: str = Field(
        default="data/cd_system_prompt.txt",
        description="Path to the Continuity Director V3 system prompt file",
    )
    character_bible_path: str = Field(
        default="data/character_bible.json",
        description="Path to character bible file (auto-extracted from CC tab during READ stage)",
    )
    cc_tab_name: str = Field(
        default="CC",
        description="Name of the Character Compendium tab (auto-extracts character bible)",
    )
    lc_tab_name: str = Field(
        default="LC",
        description="Name of the Location Compendium tab (auto-extracts location bible)",
    )
    canvas_tab_name: str = Field(
        default="",
        description="Name of any additional reference tab (Canvas, etc.) — optional",
    )
    location_bible_path: str = Field(
        default="data/location_bible.json",
        description="Path to location bible file (auto-extracted from LC tab)",
    )
    ref_tabs: list[str] = Field(
        default_factory=list,
        description="All reference tab names to extract from (auto-populated from cc/lc/canvas_tab_name)",
    )
    cd_enforce_anchor: bool = Field(
        default=True,
        description="Validate that every character prompt starts with 'In this scene:' anchor declaration",
    )
    cd_enforce_suffix: bool = Field(
        default=True,
        description="Validate that every prompt ends with the locked suffix",
    )

    # --- Image Generation (PocketFM GenAI Tools) ---
    # Model is ALWAYS Gemini 3 Pro — hardcoded, never changes
    image_model: str = Field(default="gemini-3-pro", description="Always gemini-3-pro")
    # These two are asked EVERY run (not saved across runs)
    aspect_ratio: str = Field(
        default="1:1", description="Image aspect ratio for this project"
    )
    prompts_per_row: int = Field(
        default=3,
        description="Prompts to generate per row — same count for prompt gen AND image gen",
    )
    max_concurrent_images: int = Field(default=3)

    # --- Google Drive (for image upload) ---
    google_drive_folder_id: Optional[str] = Field(default=None)

    # --- Metadata ---
    created_at: datetime = Field(default_factory=datetime.now)
    confirmed: bool = False
