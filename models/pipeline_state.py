from datetime import datetime
from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field
import uuid


class PipelineStage(str, Enum):
    INIT = "INIT"
    CONFIG = "CONFIG"
    EXTRACT_REFS = "EXTRACT_REFS"   # reads CC/LC/Canvas tabs, uploads refs to GCS
    READ = "READ"
    PROMPT_GEN = "PROMPT_GEN"
    STORE = "STORE"
    IMAGE_GEN = "IMAGE_GEN"
    WRITE_BACK = "WRITE_BACK"
    DONE = "DONE"
    FAILED = "FAILED"


STAGE_ORDER = [
    PipelineStage.INIT,
    PipelineStage.CONFIG,
    PipelineStage.EXTRACT_REFS,
    PipelineStage.READ,
    PipelineStage.PROMPT_GEN,
    PipelineStage.STORE,
    PipelineStage.IMAGE_GEN,
    PipelineStage.WRITE_BACK,
    PipelineStage.DONE,
]


class RowProgress(BaseModel):
    row_id: str
    row_index: int
    status: Literal[
        "pending",
        "prompts_generated",
        "prompts_stored",
        "images_generated",
        "written_back",
        "failed",
    ] = "pending"
    prompt_count: Optional[int] = None
    prompts_hash: Optional[str] = None
    image_paths: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    last_updated: datetime = Field(default_factory=datetime.now)


class PipelineState(BaseModel):
    pipeline_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    stage: PipelineStage = PipelineStage.INIT
    failed_at: Optional[PipelineStage] = None
    config_path: str = "data/config.json"
    rows: dict[str, RowProgress] = Field(default_factory=dict)
    started_at: datetime = Field(default_factory=datetime.now)
    last_checkpoint: datetime = Field(default_factory=datetime.now)
    total_rows: int = 0
    completed_rows: int = 0
    # Daily run override — set per-run, not saved in config
    run_start_row: Optional[int] = None
    run_end_row: Optional[int] = None
    version: str = "1.0"
