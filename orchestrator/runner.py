import asyncio
import json
import sys
from pathlib import Path
from typing import Optional

from models.config_model import PipelineConfig
from models.pipeline_state import PipelineStage, PipelineState
from orchestrator.state_machine import next_stage
from orchestrator.checkpoint import save_checkpoint, load_checkpoint
from utils.logger import setup_logger, audit

log = setup_logger()


def _ask_daily_rows(config: PipelineConfig) -> tuple[int, Optional[int]]:
    """Ask the user which rows to process today. Returns (start_row, end_row)."""
    print("\n--- Today's Batch ---")
    print(f"Project default: rows {config.start_row} → {config.end_row or 'end'}")
    start_raw = input(f"Process from row [{config.start_row}]: ").strip()
    end_raw = input(f"Process to row [{config.end_row or 'end'}]: ").strip()
    start = int(start_raw) if start_raw else config.start_row
    end = int(end_raw) if end_raw else config.end_row
    print(f"→ Processing rows {start} to {end or 'end'}\n")
    return start, end


class PipelineRunner:
    def __init__(self):
        self.handlers = {}  # PipelineStage -> callable
        self.state: Optional[PipelineState] = None

    def register(self, stage: PipelineStage, handler: callable):
        """Register an async handler for a pipeline stage."""
        self.handlers[stage] = handler

    async def run(self, resume: bool = True, start_row: int = None, end_row: int = None):
        """Execute the pipeline from current state to DONE."""
        # Load or create state
        if resume:
            self.state = load_checkpoint()
        if self.state is None:
            self.state = PipelineState()
            save_checkpoint(self.state)
            log.info(f"New pipeline started: {self.state.pipeline_id}")

        # If failed, offer to resume from the failed stage
        if self.state.stage == PipelineStage.FAILED and self.state.failed_at:
            log.info(f"Pipeline previously failed at {self.state.failed_at.value}")
            choice = input("Resume from failed stage? [y/n]: ").strip().lower()
            if choice == "y":
                self.state.stage = self.state.failed_at
                self.state.failed_at = None
            else:
                log.info("Exiting. Use 'reset' command to choose a different stage.")
                return

        # Main loop: advance through stages
        while self.state.stage != PipelineStage.DONE:
            current = self.state.stage
            target = next_stage(current)
            if target is None:
                break

            # Skip INIT -> CONFIG transition automatically
            if current == PipelineStage.INIT:
                self.state.stage = PipelineStage.CONFIG
                save_checkpoint(self.state)
                current = PipelineStage.CONFIG
                target = next_stage(current)

            handler = self.handlers.get(current)
            if handler is None:
                log.error(f"No handler registered for stage {current.value}")
                self._fail(current, f"No handler for {current.value}")
                return

            log.info(f"{'=' * 60}")
            log.info(f"STAGE: {current.value}")
            log.info(f"{'=' * 60}")
            audit(current.value, "-", "stage_started")

            try:
                await handler(self.state)
                audit(current.value, "-", "stage_completed")

                # After CONFIG: inject daily row range into state
                if current == PipelineStage.CONFIG:
                    config_path = Path(self.state.config_path)
                    if config_path.exists():
                        config = PipelineConfig.model_validate(
                            json.loads(config_path.read_text())
                        )
                        if start_row is not None:
                            # Passed via --rows flag
                            self.state.run_start_row = start_row
                            self.state.run_end_row = end_row
                            log.info(f"Row range (from --rows flag): {start_row} → {end_row or 'end'}")
                        else:
                            # Ask interactively
                            s, e = _ask_daily_rows(config)
                            self.state.run_start_row = s
                            self.state.run_end_row = e

            except KeyboardInterrupt:
                log.warning("Pipeline interrupted by user. State saved.")
                save_checkpoint(self.state)
                sys.exit(0)
            except Exception as e:
                log.error(f"Stage {current.value} failed: {e}")
                self._fail(current, str(e))
                return

            # Advance to next stage
            self.state.stage = target
            self.state.completed_rows = sum(
                1 for r in self.state.rows.values() if r.status == "written_back"
            )
            save_checkpoint(self.state)
            log.info(f"Advanced to stage: {target.value}")

        log.info("Pipeline completed successfully!")
        audit("DONE", "-", "pipeline_completed", f"total_rows={self.state.total_rows}")

    def _fail(self, stage: PipelineStage, error: str):
        self.state.stage = PipelineStage.FAILED
        self.state.failed_at = stage
        save_checkpoint(self.state)
        audit(stage.value, "-", "stage_failed", error, level="ERROR")
        log.error(f"Pipeline failed at {stage.value}. Run again to resume.")
