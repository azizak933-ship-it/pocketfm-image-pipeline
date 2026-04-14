import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Page, BrowserContext

from models.config_model import PipelineConfig
from models.pipeline_state import PipelineState
from models.row_data import RowData
from models.prompt_data import RowPrompts, SinglePrompt
from orchestrator.checkpoint import save_checkpoint
from utils.logger import setup_logger, audit

log = setup_logger()

# Claude.ai selectors — update these if the UI changes
SELECTORS = {
    "chat_input": '[contenteditable="true"]',
    "send_button": 'button[aria-label="Send Message"]',
    "stop_button": 'button[aria-label="Stop Response"]',
    "last_response": '[data-testid="chat-message-content"]:last-child',
    "response_container": "div.font-claude-message",
    "rate_limit_banner": 'text="usage limit"',
}

# Fallback selectors (Claude UI may vary)
FALLBACK_SELECTORS = {
    "chat_input": [
        "div.ProseMirror",
        '[role="textbox"]',
        "fieldset div[contenteditable]",
    ],
    "send_button": [
        'button[type="submit"]',
        "button:has(svg[viewBox])",
    ],
    "last_response": [
        ".prose:last-child",
        "[data-is-streaming] .prose",
        ".font-claude-message:last-child",
    ],
}


async def _find_element(page: Page, primary: str, fallbacks: Optional[list] = None):
    """Try the primary selector, then fallbacks."""
    el = page.locator(primary)
    if await el.count() > 0:
        return el.last
    if fallbacks:
        for fb in fallbacks:
            el = page.locator(fb)
            if await el.count() > 0:
                return el.last
    return None


async def _paste_via_clipboard(page: Page, text: str):
    """
    Paste text using clipboard API — avoids newline-as-Enter problem.

    This is the critical fix: using page.keyboard.type() would interpret
    newlines as Enter keypresses, sending the message mid-paste.
    Clipboard paste inserts the entire text atomically.
    """
    # Set clipboard content via JavaScript
    await page.evaluate(
        """async (text) => {
            await navigator.clipboard.writeText(text);
        }""",
        text,
    )
    # Use Cmd+V (Mac) to paste — this inserts text as-is including newlines
    await page.keyboard.press("Meta+v")
    # Small delay to let the UI process the paste
    await asyncio.sleep(0.5)


async def _wait_for_response_complete(
    page: Page, stabilize_seconds: float = 3.0
) -> str:
    """
    4-layer wait to ensure Claude's response is fully complete before proceeding.

    Layer 1: Wait for the response container to appear (streaming started)
    Layer 2: Wait for the stop button to disappear (streaming ended)
    Layer 3: Wait for text to stabilize (no new characters for N seconds)
    Layer 4: Final extraction with one more stabilization check
    """
    # Layer 1: Wait for response to start appearing
    log.info("  Waiting for response to start...")
    for _ in range(60):  # Up to 60 seconds for response to begin
        response_el = await _find_element(
            page, SELECTORS["last_response"], FALLBACK_SELECTORS.get("last_response")
        )
        if response_el and await response_el.inner_text():
            break
        await asyncio.sleep(1)
    else:
        raise TimeoutError("Claude did not start responding within 60 seconds")

    # Layer 2: Wait for stop button to disappear (streaming complete)
    log.info("  Waiting for streaming to complete...")
    for _ in range(300):  # Up to 5 minutes for response to finish
        stop_btn = page.locator(SELECTORS["stop_button"])
        if await stop_btn.count() == 0:
            break
        await asyncio.sleep(1)
    else:
        log.warning("  Stop button still visible after 5 minutes — proceeding anyway")

    # Layer 3: Wait for text to stabilize
    log.info("  Waiting for text to stabilize...")
    prev_text = ""
    stable_count = 0
    required_stable = int(stabilize_seconds)

    while stable_count < required_stable:
        response_el = await _find_element(
            page, SELECTORS["last_response"], FALLBACK_SELECTORS.get("last_response")
        )
        if response_el:
            current_text = await response_el.inner_text()
        else:
            current_text = ""

        if current_text == prev_text and current_text:
            stable_count += 1
        else:
            stable_count = 0
        prev_text = current_text
        await asyncio.sleep(1)

    # Layer 4: Final extraction
    response_el = await _find_element(
        page, SELECTORS["last_response"], FALLBACK_SELECTORS.get("last_response")
    )
    final_text = await response_el.inner_text() if response_el else ""

    if not final_text:
        raise RuntimeError("Empty response from Claude")

    return final_text


def _parse_prompts(raw_response: str) -> list[str]:
    """
    Parse individual prompts from Claude's response.
    Tries multiple strategies to handle different response formats.
    Returns the exact text of each prompt — NO modification.
    """
    # Strategy 1: Numbered list (1. ... 2. ... 3. ...)
    # Match patterns like "1.", "1)", "1:", "Prompt 1:", etc.
    numbered_pattern = r"(?:^|\n)\s*(?:(?:Prompt\s*)?(\d+)[.):\-]\s*)"
    parts = re.split(numbered_pattern, raw_response)

    if len(parts) >= 5:  # At least 2 numbered items (number + text pairs)
        prompts = []
        i = 1
        while i < len(parts):
            if parts[i] and parts[i].isdigit():
                if i + 1 < len(parts):
                    text = parts[i + 1].strip()
                    if text:
                        prompts.append(text)
                i += 2
            else:
                i += 1
        if 3 <= len(prompts) <= 6:
            return prompts

    # Strategy 2: Double newline separated blocks
    blocks = [b.strip() for b in raw_response.split("\n\n") if b.strip()]
    # Filter out very short blocks (likely headers or labels)
    meaningful_blocks = [b for b in blocks if len(b) > 20]
    if 3 <= len(meaningful_blocks) <= 6:
        return meaningful_blocks

    # Strategy 3: Lines starting with quotes or specific markers
    lines = raw_response.strip().split("\n")
    quoted = [
        line.strip().strip('"').strip("'").strip('"').strip('"')
        for line in lines
        if line.strip()
        and (
            line.strip().startswith('"')
            or line.strip().startswith("'")
            or line.strip().startswith("\u201c")
        )
    ]
    if 3 <= len(quoted) <= 6:
        return quoted

    # Strategy 4: Markdown headers (### Prompt 1, etc.)
    sections = re.split(r"(?:^|\n)#{1,3}\s+", raw_response)
    sections = [s.strip() for s in sections if s.strip() and len(s.strip()) > 20]
    if 3 <= len(sections) <= 6:
        return sections

    # Fallback: Return the whole response as a single prompt and log a warning
    log.warning(
        f"  Could not parse individual prompts. "
        f"Response length={len(raw_response)}. Saving raw for manual review."
    )
    return [raw_response]


async def _check_rate_limit(page: Page) -> bool:
    """Check if Claude.ai is showing a rate limit message."""
    rate_el = page.locator(SELECTORS["rate_limit_banner"])
    return await rate_el.count() > 0


async def run(state: PipelineState):
    """
    Automate Claude.ai to generate prompts for each row.

    Key behaviors:
    - Uses clipboard paste (NOT keyboard typing) to avoid newline-as-Enter bug
    - Waits for response with 4-layer verification before proceeding
    - Checkpoints after every single row
    - Handles rate limits with exponential backoff
    """
    config = PipelineConfig.model_validate(
        json.loads(Path(state.config_path).read_text())
    )

    # Load row data
    rows_path = Path("data/rows.json")
    if not rows_path.exists():
        raise RuntimeError("Row data not found. Run READ stage first.")
    rows = [RowData.model_validate(r) for r in json.loads(rows_path.read_text())]

    # Filter to only unprocessed rows
    pending_rows = [
        r
        for r in rows
        if r.row_id in state.rows and state.rows[r.row_id].status == "pending"
    ]

    if not pending_rows:
        log.info("No pending rows to process")
        return

    log.info(f"Processing {len(pending_rows)} rows through Claude.ai")
    log.info(f"Claude Project: {config.claude_project_url}")

    async with async_playwright() as pw:
        # Launch with persistent context to reuse existing login session
        user_data_dir = Path.home() / ".cache" / "pipeline-browser-profile"
        user_data_dir.mkdir(parents=True, exist_ok=True)

        context: BrowserContext = await pw.chromium.launch_persistent_context(
            str(user_data_dir),
            headless=False,  # Must be visible for user to log in if needed
            args=["--disable-blink-features=AutomationControlled"],
        )

        page = context.pages[0] if context.pages else await context.new_page()

        # Navigate to Claude Project
        await page.goto(config.claude_project_url, wait_until="networkidle")
        await asyncio.sleep(3)

        # Check if login is needed
        if "login" in page.url.lower() or "sign" in page.url.lower():
            log.warning(
                "Claude.ai login required. Please log in manually in the browser."
            )
            input("Press Enter after you've logged in...")
            await page.goto(config.claude_project_url, wait_until="networkidle")
            await asyncio.sleep(3)

        # Verify we can find the chat input
        chat_input = await _find_element(
            page, SELECTORS["chat_input"], FALLBACK_SELECTORS.get("chat_input")
        )
        if not chat_input:
            raise RuntimeError(
                "Cannot find chat input element. Claude.ai UI may have changed. "
                f"Tried selectors: {SELECTORS['chat_input']}, {FALLBACK_SELECTORS.get('chat_input')}"
            )

        # Process each row sequentially
        for idx, row in enumerate(pending_rows):
            row_num = idx + 1
            log.info(f"\n[{row_num}/{len(pending_rows)}] Processing row {row.row_id}")

            # Check for rate limiting
            if await _check_rate_limit(page):
                log.warning("Rate limit detected. Waiting 60 seconds...")
                await asyncio.sleep(60)
                if await _check_rate_limit(page):
                    log.warning("Still rate limited. Waiting 120 seconds...")
                    await asyncio.sleep(120)
                if await _check_rate_limit(page):
                    raise RuntimeError(
                        "Claude.ai rate limit persists after 3 minutes. Try again later."
                    )

            # Compose the message: use CD format if CD system prompt is available
            cd_path = Path(config.cd_system_prompt_path)
            if cd_path.exists():
                # Load character bible for CD-formatted message
                character_bible = ""
                if config.character_bible_path:
                    bible_path = Path(config.character_bible_path)
                    if bible_path.exists():
                        character_bible = bible_path.read_text().strip()
                message = row.format_for_cd(character_bible)
                use_cd_format = True
                log.info(f"  Using CD format (subtitle + director notes)")
            else:
                message = row.format_for_claude(config.message_template)
                use_cd_format = False
            log.info(f"  Message length: {len(message)} chars")

            # Find and focus the chat input
            chat_input = await _find_element(
                page, SELECTORS["chat_input"], FALLBACK_SELECTORS.get("chat_input")
            )
            if not chat_input:
                raise RuntimeError(f"Chat input not found for row {row.row_id}")

            await chat_input.click()
            await asyncio.sleep(0.3)

            # CRITICAL: Use clipboard paste, NOT keyboard typing
            # This prevents newlines from being interpreted as Enter (send)
            await _paste_via_clipboard(page, message)
            await asyncio.sleep(0.5)

            # Verify the message was pasted correctly before sending
            pasted_text = await chat_input.inner_text()
            if not pasted_text.strip():
                log.warning("  Paste may have failed. Retrying with fallback method...")
                # Fallback: use evaluate to set content directly
                await page.evaluate(
                    """(el, text) => {
                        el.innerText = text;
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                    }""",
                    [await chat_input.element_handle(), message],
                )
                await asyncio.sleep(0.5)

            # Send the message
            send_btn = await _find_element(
                page, SELECTORS["send_button"], FALLBACK_SELECTORS.get("send_button")
            )
            if send_btn:
                await send_btn.click()
            else:
                # Fallback: press Enter (only if we're sure the full message is pasted)
                await page.keyboard.press("Enter")

            # CRITICAL: Wait for complete response with 4-layer verification
            try:
                raw_response = await _wait_for_response_complete(
                    page, config.response_stabilize_seconds
                )
            except (TimeoutError, RuntimeError) as e:
                log.error(f"  Response extraction failed for row {row.row_id}: {e}")
                state.rows[row.row_id].status = "failed"
                state.rows[row.row_id].error = str(e)
                # Save raw page content for debugging
                debug_path = Path(f"data/prompts/row_{row.row_id}_debug.html")
                debug_path.parent.mkdir(parents=True, exist_ok=True)
                debug_path.write_text(await page.content())
                save_checkpoint(state)
                continue

            log.info(f"  Response received: {len(raw_response)} chars")

            # Parse individual prompts
            prompt_texts = _parse_prompts(raw_response)
            log.info(f"  Parsed {len(prompt_texts)} prompts")

            # Validate prompts against CD V3 rules if CD mode is active
            if use_cd_format:
                from utils.prompt_validator import (
                    validate_prompt_set,
                    log_validation_result,
                )

                validation = validate_prompt_set(
                    prompt_texts,
                    enforce_anchor=config.cd_enforce_anchor,
                    enforce_suffix=config.cd_enforce_suffix,
                )
                log_validation_result(row.row_id, validation)
                if not validation.is_valid:
                    log.warning(
                        f"  Row {row.row_id}: CD validation failed but continuing (prompts saved for review)"
                    )

            # Create prompt objects with SHA-256 hashes
            prompts = [
                SinglePrompt(index=i, text=text) for i, text in enumerate(prompt_texts)
            ]

            row_prompts = RowPrompts(
                row_id=row.row_id,
                row_index=row.row_index,
                input_data=row.data,
                raw_response=raw_response,
                prompts=prompts,
            )

            # Save prompts to disk
            prompts_dir = Path("data/prompts")
            prompts_dir.mkdir(parents=True, exist_ok=True)
            prompt_file = prompts_dir / f"row_{row.row_id}.json"
            prompt_file.write_text(row_prompts.model_dump_json(indent=2))

            # Also save raw response separately for audit
            raw_file = prompts_dir / f"row_{row.row_id}_raw.txt"
            raw_file.write_text(raw_response)

            # Update state
            state.rows[row.row_id].status = "prompts_generated"
            state.rows[row.row_id].prompt_count = len(prompts)
            state.rows[row.row_id].prompts_hash = row_prompts.aggregate_hash
            save_checkpoint(state)

            audit(
                "PROMPT_GEN",
                row.row_id,
                "prompts_generated",
                f"count={len(prompts)}, hash={row_prompts.aggregate_hash[:16]}...",
            )

            # Delay before next message to avoid rate limits
            if idx < len(pending_rows) - 1:
                log.info(f"  Waiting {config.claude_delay_seconds}s before next row...")
                await asyncio.sleep(config.claude_delay_seconds)

        await context.close()

    done = sum(1 for r in state.rows.values() if r.status == "prompts_generated")
    failed = sum(1 for r in state.rows.values() if r.status == "failed")
    log.info(f"Prompt generation complete: {done} succeeded, {failed} failed")
