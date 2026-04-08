from typing import Optional

from models.pipeline_state import PipelineStage, STAGE_ORDER


def next_stage(current: PipelineStage) -> Optional[PipelineStage]:
    """Return the next stage in the pipeline, or None if at DONE."""
    if current == PipelineStage.DONE or current == PipelineStage.FAILED:
        return None
    idx = STAGE_ORDER.index(current)
    if idx + 1 < len(STAGE_ORDER):
        return STAGE_ORDER[idx + 1]
    return None


def can_transition(current: PipelineStage, target: PipelineStage) -> bool:
    """Check if transition from current to target is valid."""
    if target == PipelineStage.FAILED:
        return True
    if current == PipelineStage.FAILED:
        return True  # resume from failure
    try:
        current_idx = STAGE_ORDER.index(current)
        target_idx = STAGE_ORDER.index(target)
        return target_idx == current_idx + 1
    except ValueError:
        return False


def stages_between(start: PipelineStage, end: PipelineStage) -> list[PipelineStage]:
    """Return all stages between start (exclusive) and end (inclusive)."""
    start_idx = STAGE_ORDER.index(start)
    end_idx = STAGE_ORDER.index(end)
    return STAGE_ORDER[start_idx + 1 : end_idx + 1]
