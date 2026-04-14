"""
Image Generator — Concurrent API calls to PocketFM.

Bypasses the web UI's 1-at-a-time limit by making direct API calls.
All prompts within a single row are generated in parallel.
Rows are processed sequentially (for checkpoint integrity).
"""

import asyncio
import json
from pathlib import Path

import httpx

from adapters.pocketfm_adapter import PocketFMAdapter
from models.config_model import PipelineConfig
from models.pipeline_state import PipelineState
from models.prompt_data import RowPrompts
from orchestrator.checkpoint import save_checkpoint
from utils.hasher import compute_sha256
from utils.logger import setup_logger, audit
from utils.rate_limiter import RateLimiter
from utils.validation import is_valid_image_file

log = setup_logger()


async def _download_image(client: httpx.AsyncClient, url: str, save_path: str) -> bool:
    """Download an image from URL to local path."""
    try:
        resp = await client.get(url, timeout=60.0, follow_redirects=True)
        resp.raise_for_status()
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(resp.content)
        return is_valid_image_file(save_path)
    except Exception as e:
        log.error(f"  Download failed for {url}: {e}")
        return False


async def run(state: PipelineState):
    """
    Generate images for all verified prompts using PocketFM API.

    For each row:
    1. Re-verify prompt hashes (final check)
    2. Fire ALL prompts concurrently via API
    3. Download images to data/images/row_{id}/
    4. Validate downloaded images
    5. Checkpoint after each row
    """
    config = PipelineConfig.model_validate(
        json.loads(Path(state.config_path).read_text())
    )

    adapter = PocketFMAdapter()
    semaphore = asyncio.Semaphore(config.max_concurrent_images)
    rate_limiter = RateLimiter(requests_per_minute=20)
    download_client = httpx.AsyncClient(timeout=120.0)

    # Load character + location bibles for reference images
    from utils.character_bible import (
        load_bible,
        load_location_bible,
        get_all_reference_images_for_prompt,
    )

    char_bible = (
        load_bible(config.character_bible_path)
        if config.character_bible_path
        else load_bible()
    )
    loc_bible = load_location_bible()
    if char_bible:
        log.info(f"Character bible loaded: {len(char_bible)} characters")
    if loc_bible:
        log.info(f"Location bible loaded: {len(loc_bible)} locations")
    if not char_bible and not loc_bible:
        log.info("No reference bibles found — generating without reference images")

    # Check API health
    log.info("Checking PocketFM API health...")
    if not await adapter.check_health():
        log.warning("PocketFM API health check failed — proceeding anyway")

    prompts_dir = Path("data/prompts")
    images_dir = Path("data/images")

    # Collect rows to process
    pending_rows = [
        (row_id, progress)
        for row_id, progress in state.rows.items()
        if progress.status == "prompts_stored"
    ]

    if not pending_rows:
        log.info("No rows pending image generation")
        return

    log.info(f"Generating images for {len(pending_rows)} rows")
    log.info(f"Model: {config.image_model} | Aspect: {config.aspect_ratio}")
    log.info(f"Max concurrent: {config.max_concurrent_images}")

    processed = 0
    for idx, (row_id, progress) in enumerate(pending_rows):
        log.info(
            f"\n[{idx + 1}/{len(pending_rows)}] Generating images for row {row_id}"
        )

        # Load and re-verify prompts
        prompt_file = prompts_dir / f"row_{row_id}.json"
        if not prompt_file.exists():
            log.error(f"  Prompt file missing: {prompt_file}")
            progress.status = "failed"
            progress.error = "Prompt file missing"
            save_checkpoint(state)
            continue

        row_prompts = RowPrompts.model_validate(json.loads(prompt_file.read_text()))

        # FINAL integrity check before sending to image API
        ok, errors = row_prompts.verify_all_integrity()
        if not ok:
            log.error(f"  INTEGRITY CHECK FAILED at IMAGE_GEN stage: {errors}")
            progress.status = "failed"
            progress.error = f"Pre-generation integrity check failed: {errors}"
            save_checkpoint(state)
            continue

        # Create output directory for this row
        row_images_dir = images_dir / f"row_{row_id}"
        row_images_dir.mkdir(parents=True, exist_ok=True)

        # Generate all prompts for this row concurrently
        async def generate_one(prompt_obj):
            async with semaphore:
                await rate_limiter.acquire()
                log.info(f"  Prompt {prompt_obj.index}: {prompt_obj.text[:60]}...")

                # Find reference images for characters AND locations in this specific prompt
                ref_urls = (
                    get_all_reference_images_for_prompt(
                        prompt_obj.text,
                        char_bible,
                        loc_bible,
                    )
                    if (char_bible or loc_bible)
                    else []
                )

                result = await adapter.generate_image(
                    prompt=prompt_obj.text,
                    aspect_ratio=config.aspect_ratio,
                    model=config.image_model,
                    reference_image_urls=ref_urls if ref_urls else None,
                )
                return prompt_obj.index, result

        tasks = [generate_one(p) for p in row_prompts.prompts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        image_paths = []
        failed_prompts = []

        for result in results:
            if isinstance(result, Exception):
                log.error(f"  Image generation error: {result}")
                failed_prompts.append(str(result))
                continue

            prompt_idx, image_result = result
            if image_result.image_url:
                save_path = str(row_images_dir / f"prompt_{prompt_idx}.png")
                success = await _download_image(
                    download_client, image_result.image_url, save_path
                )
                if success:
                    image_paths.append(save_path)
                    log.info(
                        f"  Prompt {prompt_idx}: saved to {save_path} ({image_result.generation_time_ms}ms)"
                    )
                else:
                    failed_prompts.append(
                        f"Prompt {prompt_idx}: download/validation failed"
                    )
            else:
                failed_prompts.append(f"Prompt {prompt_idx}: no image URL in response")

        # Update state
        if failed_prompts:
            log.warning(f"  {len(failed_prompts)} prompts failed for row {row_id}")
            for fp in failed_prompts:
                log.warning(f"    {fp}")

        if image_paths:
            progress.image_paths = image_paths
            progress.status = "images_generated"
            processed += 1
            audit(
                "IMAGE_GEN",
                row_id,
                "images_generated",
                f"success={len(image_paths)}, failed={len(failed_prompts)}",
            )
        else:
            progress.status = "failed"
            progress.error = f"All {len(failed_prompts)} prompts failed"

        save_checkpoint(state)

    await adapter.close()
    await download_client.aclose()

    log.info(
        f"\nImage generation complete: {processed}/{len(pending_rows)} rows succeeded"
    )
