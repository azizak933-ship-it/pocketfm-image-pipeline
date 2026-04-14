"""
Prompt Store — Verification gate.

Re-reads all generated prompt files from disk, recomputes SHA-256 hashes,
and halts the pipeline if ANY hash mismatch is detected.

This ensures prompts are preserved EXACTLY as generated — not a single bit changed.
"""

import json
from pathlib import Path

from models.pipeline_state import PipelineState
from models.prompt_data import RowPrompts
from orchestrator.checkpoint import save_checkpoint
from utils.logger import setup_logger, audit

log = setup_logger()


async def run(state: PipelineState):
    """
    Verify ALL stored prompts have not been modified.

    For each row with status 'prompts_generated':
    1. Read the prompt JSON file from disk
    2. Recompute SHA-256 hash for every single prompt
    3. Compare against stored hashes
    4. If ANY mismatch → HALT the entire pipeline
    5. If all match → advance to 'prompts_stored'
    """
    prompts_dir = Path("data/prompts")
    verified = 0
    errors_found = []

    for row_id, progress in state.rows.items():
        if progress.status != "prompts_generated":
            continue

        prompt_file = prompts_dir / f"row_{row_id}.json"
        if not prompt_file.exists():
            errors_found.append(f"Row {row_id}: prompt file missing at {prompt_file}")
            continue

        # Read from disk (NOT from memory — disk is the source of truth)
        row_prompts = RowPrompts.model_validate(json.loads(prompt_file.read_text()))

        # Verify every hash
        ok, hash_errors = row_prompts.verify_all_integrity()

        if not ok:
            for err in hash_errors:
                errors_found.append(f"Row {row_id}: {err}")
                log.error(f"  INTEGRITY VIOLATION: Row {row_id}: {err}")
                audit("STORE", row_id, "integrity_violation", err, level="ERROR")
        else:
            progress.status = "prompts_stored"
            verified += 1
            audit(
                "STORE", row_id, "prompts_verified", f"count={len(row_prompts.prompts)}"
            )

    save_checkpoint(state)

    if errors_found:
        log.error(f"\n{'=' * 60}")
        log.error(f"PROMPT INTEGRITY CHECK FAILED — {len(errors_found)} errors:")
        log.error(f"{'=' * 60}")
        for err in errors_found:
            log.error(f"  {err}")
        log.error(f"\nPipeline HALTED. Prompts may have been corrupted.")
        log.error(f"Re-run PROMPT_GEN stage to regenerate affected rows.")
        raise RuntimeError(f"Prompt integrity check failed: {len(errors_found)} errors")

    # Build index file
    index = []
    for row_id, progress in state.rows.items():
        if progress.status == "prompts_stored":
            index.append(
                {
                    "row_id": row_id,
                    "prompt_count": progress.prompt_count,
                    "hash": progress.prompts_hash,
                }
            )

    index_path = prompts_dir / "_index.json"
    index_path.write_text(json.dumps(index, indent=2))

    log.info(f"Prompt verification complete: {verified} rows verified, 0 errors")
    audit("STORE", "-", "verification_complete", f"verified={verified}")
