import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from models.pipeline_state import PipelineState, PipelineStage
from utils.logger import setup_logger, audit

log = setup_logger()

STATE_FILE = Path("data/state.json")


def save_checkpoint(state: PipelineState):
    """Atomically save pipeline state to disk."""
    state.last_checkpoint = datetime.now()
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".json.tmp")
    with open(tmp, "w") as f:
        f.write(state.model_dump_json(indent=2))
    os.replace(tmp, STATE_FILE)
    try:
        from dashboard.event_bus import bus

        bus.emit(
            {
                "type": "state_update",
                "ts": state.last_checkpoint.isoformat(),
                "data": json.loads(state.model_dump_json()),
            }
        )
    except ImportError:
        pass
    audit(
        state.stage.value,
        "-",
        "checkpoint_saved",
        f"rows={state.completed_rows}/{state.total_rows}",
    )


def load_checkpoint() -> Optional[PipelineState]:
    """Load pipeline state from disk. Returns None if no state file exists."""
    if not STATE_FILE.exists():
        return None
    try:
        with open(STATE_FILE) as f:
            data = json.load(f)
        state = PipelineState.model_validate(data)
        log.info(
            f"Loaded checkpoint: stage={state.stage.value}, rows={state.completed_rows}/{state.total_rows}"
        )
        return state
    except Exception as e:
        log.error(f"Failed to load checkpoint: {e}")
        return None


def reset_to_stage(state: PipelineState, target: PipelineStage) -> PipelineState:
    """Reset pipeline state to a target stage for re-processing."""
    log.warning(f"Resetting pipeline from {state.stage.value} to {target.value}")
    state.stage = target
    state.failed_at = None

    # Reset row statuses based on what the target stage expects
    status_for_stage = {
        PipelineStage.PROMPT_GEN: "pending",
        PipelineStage.STORE: "prompts_generated",
        PipelineStage.IMAGE_GEN: "prompts_stored",
        PipelineStage.WRITE_BACK: "images_generated",
    }

    if target in status_for_stage:
        required_status = status_for_stage[target]
        for row in state.rows.values():
            if row.status == "failed":
                row.status = required_status
                row.error = None

    save_checkpoint(state)
    audit(target.value, "-", "state_reset", f"Reset to {target.value}")
    return state
