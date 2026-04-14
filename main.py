#!/usr/bin/env python3
"""
Production Pipeline Automation
===============================

End-to-end automation:
  Google Sheet → Prompt Generation (Ollama/OpenClaw/Claude.ai) → PocketFM Image Gen → Google Sheet

Commands:
  python main.py run            Start or resume the full pipeline
  python main.py capture-api    Capture the PocketFM image generation API
  python main.py status         Show current pipeline state
  python main.py reset STAGE    Reset pipeline to a specific stage
  python main.py validate       Re-verify all stored prompt hashes
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from models.config_model import PipelineConfig, PromptGenMethod
from models.pipeline_state import PipelineStage, PipelineState
from orchestrator.runner import PipelineRunner
from orchestrator.checkpoint import load_checkpoint, save_checkpoint, reset_to_stage
from utils.logger import setup_logger

log = setup_logger()


def _get_prompt_gen_handler(config: PipelineConfig):
    """Return the correct prompt generation handler based on config."""
    method = config.prompt_gen_method

    if method == PromptGenMethod.OLLAMA or method == PromptGenMethod.OPENCLAW:
        from agents.openclaw_promptgen import run

        return run
    elif method == PromptGenMethod.CLAUDE_UI:
        from agents.claude_automator import run

        return run
    else:
        raise ValueError(f"Unknown prompt generation method: {method}")


async def cmd_run(start_row: int = None, end_row: int = None):
    """Start or resume the full pipeline."""
    runner = PipelineRunner()

    # Register stage handlers
    from config.config_agent import run as config_run
    from agents.ref_extractor import run as extract_refs_run
    from agents.sheets_reader import run as read_run
    from agents.prompt_store import run as store_run
    from agents.image_generator import run as image_run
    from agents.sheets_writer import run as write_run

    runner.register(PipelineStage.CONFIG, config_run)
    runner.register(PipelineStage.EXTRACT_REFS, extract_refs_run)
    runner.register(PipelineStage.READ, read_run)
    runner.register(PipelineStage.STORE, store_run)
    runner.register(PipelineStage.IMAGE_GEN, image_run)
    runner.register(PipelineStage.WRITE_BACK, write_run)

    async def prompt_gen_handler(state: PipelineState):
        config_path = Path(state.config_path)
        if config_path.exists():
            config = PipelineConfig.model_validate(json.loads(config_path.read_text()))
            handler = _get_prompt_gen_handler(config)
            await handler(state)
        else:
            raise RuntimeError(
                "Config not found. Cannot determine prompt generation method."
            )

    runner.register(PipelineStage.PROMPT_GEN, prompt_gen_handler)

    await runner.run(start_row=start_row, end_row=end_row)


async def cmd_capture_api():
    """Run the PocketFM API capture tool."""
    from agents.api_capture import run_capture

    await run_capture()


def cmd_status():
    """Show current pipeline state."""
    state = load_checkpoint()
    if state is None:
        log.info("No pipeline state found. Run 'python main.py run' to start.")
        return

    log.info(f"Pipeline ID:  {state.pipeline_id}")
    log.info(f"Stage:        {state.stage.value}")
    if state.failed_at:
        log.info(f"Failed at:    {state.failed_at.value}")
    log.info(f"Total rows:   {state.total_rows}")
    log.info(f"Completed:    {state.completed_rows}")
    log.info(f"Started:      {state.started_at}")
    log.info(f"Last save:    {state.last_checkpoint}")

    # Row breakdown
    statuses = {}
    for row in state.rows.values():
        statuses[row.status] = statuses.get(row.status, 0) + 1
    if statuses:
        log.info(f"\nRow statuses:")
        for status, count in sorted(statuses.items()):
            log.info(f"  {status}: {count}")

    # Show failed rows
    failed = [r for r in state.rows.values() if r.status == "failed"]
    if failed:
        log.info(f"\nFailed rows:")
        for r in failed:
            log.info(f"  {r.row_id}: {r.error}")


def cmd_reset(stage_name: str):
    """Reset pipeline to a specific stage."""
    state = load_checkpoint()
    if state is None:
        log.error("No pipeline state found.")
        return

    try:
        target = PipelineStage(stage_name.upper())
    except ValueError:
        log.error(f"Invalid stage: {stage_name}")
        log.info(f"Valid stages: {[s.value for s in PipelineStage]}")
        return

    log.info(f"Current stage: {state.stage.value}")
    log.info(f"Reset to:      {target.value}")
    confirm = input("Type CONFIRM to proceed: ").strip()
    if confirm != "CONFIRM":
        log.info("Cancelled.")
        return

    reset_to_stage(state, target)
    log.info(f"Pipeline reset to {target.value}")


async def cmd_validate():
    """Re-verify all stored prompt hashes."""
    from models.prompt_data import RowPrompts

    prompts_dir = Path("data/prompts")
    if not prompts_dir.exists():
        log.info("No prompts directory found.")
        return

    files = list(prompts_dir.glob("row_*.json"))
    files = [f for f in files if not f.name.startswith("_")]
    log.info(f"Validating {len(files)} prompt files...")

    errors = 0
    for f in sorted(files):
        try:
            rp = RowPrompts.model_validate(json.loads(f.read_text()))
            ok, errs = rp.verify_all_integrity()
            if ok:
                log.info(f"  {f.name}: OK ({len(rp.prompts)} prompts)")
            else:
                log.error(f"  {f.name}: FAILED")
                for e in errs:
                    log.error(f"    {e}")
                errors += 1
        except Exception as e:
            log.error(f"  {f.name}: ERROR - {e}")
            errors += 1

    if errors:
        log.error(f"\n{errors} files failed validation!")
    else:
        log.info(f"\nAll {len(files)} files passed validation.")


def main():
    parser = argparse.ArgumentParser(description="Production Pipeline Automation")
    sub = parser.add_subparsers(dest="command", help="Command to run")

    run_parser = sub.add_parser("run", help="Start or resume the full pipeline")
    run_parser.add_argument("--rows", nargs=2, metavar=("START", "END"), type=int,
                            help="Row range to process today (e.g. --rows 31 40)")
    sub.add_parser("capture-api", help="Capture the PocketFM image generation API")
    sub.add_parser("status", help="Show current pipeline state")

    reset_parser = sub.add_parser("reset", help="Reset pipeline to a specific stage")
    reset_parser.add_argument("stage", help="Stage name (e.g., PROMPT_GEN, IMAGE_GEN)")

    sub.add_parser("validate", help="Re-verify all stored prompt hashes")

    dash_parser = sub.add_parser("dashboard", help="Launch monitoring dashboard")
    dash_parser.add_argument(
        "--port", type=int, default=8420, help="Server port (default: 8420)"
    )
    dash_parser.add_argument(
        "--with-pipeline", action="store_true", help="Also run the pipeline"
    )
    dash_parser.add_argument(
        "--demo", action="store_true", help="Run with simulated pipeline data"
    )
    dash_parser.add_argument("--open", action="store_true", help="Auto-open browser")

    args = parser.parse_args()

    if args.command == "run":
        start_row = args.rows[0] if args.rows else None
        end_row = args.rows[1] if args.rows else None
        asyncio.run(cmd_run(start_row=start_row, end_row=end_row))
    elif args.command == "capture-api":
        asyncio.run(cmd_capture_api())
    elif args.command == "status":
        cmd_status()
    elif args.command == "reset":
        cmd_reset(args.stage)
    elif args.command == "validate":
        asyncio.run(cmd_validate())
    elif args.command == "dashboard":
        from dashboard.server import start_server

        asyncio.run(
            start_server(
                port=args.port,
                with_pipeline=args.with_pipeline,
                open_browser=args.open,
                demo=args.demo,
            )
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
