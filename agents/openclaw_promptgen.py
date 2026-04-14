"""
OpenClaw API adapter for prompt generation.

OpenClaw exposes an OpenAI-compatible API at localhost:18789.
This is the PREFERRED method for prompt generation — it's free (local model),
supports direct API calls (no browser automation), and is much more reliable.

Supports any model available in the OpenClaw instance (e.g., Llama 3.3 70B).
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx

from models.config_model import PipelineConfig
from models.pipeline_state import PipelineState
from models.row_data import RowData
from models.prompt_data import RowPrompts, SinglePrompt
from orchestrator.checkpoint import save_checkpoint
from utils.logger import setup_logger, audit
from utils.rate_limiter import RateLimiter
from utils.retry import with_retry

log = setup_logger()

# Default OpenClaw API settings
OPENCLAW_BASE_URL = "http://127.0.0.1:18789"
OPENCLAW_API_BASE = f"{OPENCLAW_BASE_URL}/api"

# OpenAI-compatible chat completions endpoint (most local UIs support this)
CHAT_ENDPOINT = "/v1/chat/completions"
# Alternative: OpenClaw-specific endpoint
OPENCLAW_CHAT_ENDPOINT = "/api/chat/completions"


SYSTEM_PROMPT_TEMPLATE = """You are an expert image prompt generator for production content.

Given production data for a row, generate exactly {prompt_count} detailed image generation prompts.

CRITICAL RULES:
1. Generate EXACTLY {prompt_count} prompts (no more, no less)
2. Number each prompt clearly (1., 2., 3., etc.)
3. Each prompt must be self-contained and detailed enough for an AI image generator
4. Include visual style, composition, lighting, and mood details
5. Do NOT add any commentary, explanations, or metadata — ONLY the numbered prompts

{custom_instructions}
"""


def _load_cd_system_prompt(config: "PipelineConfig") -> str:
    """Load the Continuity Director V3 system prompt and inject character bible."""
    cd_path = Path(config.cd_system_prompt_path)
    if not cd_path.exists():
        log.warning(f"CD system prompt not found at {cd_path}, using default template")
        return ""

    cd_prompt = cd_path.read_text().strip()

    # Inject character bible if available
    character_bible = ""
    if config.character_bible_path:
        bible_path = Path(config.character_bible_path)
        if bible_path.exists():
            character_bible = bible_path.read_text().strip()
            cd_prompt += f"\n\n--- CHARACTER BIBLE ---\n{character_bible}"
        else:
            log.warning(f"Character bible not found at {bible_path}")

    # Add generation count instruction
    cd_prompt += f"\n\nGenerate exactly {config.prompts_per_row} variants per row."
    cd_prompt += "\nNumber each variant clearly (1., 2., 3., etc.)"
    cd_prompt += "\nDeliver each prompt in a code block."
    cd_prompt += "\nDo NOT reference any existing prompts from the spreadsheet."

    return cd_prompt


class OpenClawPromptGenerator:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.base_url = config.openclaw_base_url or OPENCLAW_BASE_URL
        self.model = config.openclaw_model or "meta/llama-3.3-70b-ins"
        self.api_key = config.openclaw_api_key or "not-needed"

        # Priority: CD system prompt > custom openclaw prompt > default template
        cd_prompt = _load_cd_system_prompt(config)
        if cd_prompt:
            self.system_prompt = cd_prompt
            self.use_cd_format = True
            log.info("Using Continuity Director V3 system prompt")
        elif config.openclaw_system_prompt:
            self.system_prompt = config.openclaw_system_prompt
            self.use_cd_format = False
        else:
            self.system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
                prompt_count=config.prompts_per_row,
                custom_instructions=config.openclaw_custom_instructions or "",
            )
            self.use_cd_format = False

        # Load character bible for CD mode
        self.character_bible = ""
        if config.character_bible_path:
            bible_path = Path(config.character_bible_path)
            if bible_path.exists():
                self.character_bible = bible_path.read_text().strip()

        self.rate_limiter = RateLimiter(requests_per_minute=10)
        self.client = httpx.AsyncClient(timeout=120.0)

    async def _try_endpoint(self, endpoint: str, payload: dict) -> Optional[dict]:
        """Try a specific API endpoint and return the response if successful."""
        url = f"{self.base_url}{endpoint}"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        try:
            resp = await self.client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                return resp.json()
            log.debug(f"  Endpoint {endpoint} returned {resp.status_code}")
        except httpx.ConnectError:
            log.debug(f"  Cannot connect to {url}")
        except Exception as e:
            log.debug(f"  Endpoint {endpoint} error: {e}")
        return None

    @with_retry(max_attempts=3, base_delay=2.0)
    async def generate_prompts(self, row_data: str) -> str:
        """Send row data to OpenClaw and get raw response text."""
        await self.rate_limiter.acquire()

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": row_data},
            ],
            "temperature": 0.7,
            "max_tokens": 4096,
        }

        # Try OpenAI-compatible endpoint first, then OpenClaw-specific
        for endpoint in [CHAT_ENDPOINT, OPENCLAW_CHAT_ENDPOINT, "/api/chat"]:
            result = await self._try_endpoint(endpoint, payload)
            if result:
                # Extract text from OpenAI-compatible response format
                if "choices" in result:
                    return result["choices"][0]["message"]["content"]
                # OpenClaw may use a different response format
                if "message" in result:
                    content = result["message"].get("content", "")
                    if content:
                        return content
                if "response" in result:
                    return result["response"]

        raise RuntimeError(
            f"All OpenClaw API endpoints failed. Is OpenClaw running at {self.base_url}?"
        )

    async def close(self):
        await self.client.aclose()


async def run(state: PipelineState):
    """
    Generate prompts using OpenClaw's local API.

    This is the FREE alternative to Claude.ai browser automation.
    Makes direct HTTP calls to the local OpenClaw instance.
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

    log.info(f"Processing {len(pending_rows)} rows through OpenClaw API")
    log.info(f"OpenClaw URL: {config.openclaw_base_url or OPENCLAW_BASE_URL}")
    log.info(f"Model: {config.openclaw_model or 'meta/llama-3.3-70b-ins'}")

    generator = OpenClawPromptGenerator(config)

    try:
        # Test connectivity first
        log.info("Testing OpenClaw API connection...")
        test_result = await generator.generate_prompts(
            "Test connection. Reply with 'OK'."
        )
        if test_result:
            log.info("OpenClaw API connection successful")
        else:
            raise RuntimeError("OpenClaw API returned empty response")
    except Exception as e:
        log.error(f"OpenClaw API test failed: {e}")
        log.info("Make sure OpenClaw is running at the configured URL")
        raise

    # Process each row
    for idx, row in enumerate(pending_rows):
        row_num = idx + 1
        log.info(f"\n[{row_num}/{len(pending_rows)}] Processing row {row.row_id}")

        # Compose the message: use CD format if CD prompt is active
        if generator.use_cd_format:
            message = row.format_for_cd(generator.character_bible)
            log.info(f"  Using CD format (subtitle + director notes)")
        else:
            message = row.format_for_claude(config.message_template)
        log.info(f"  Message length: {len(message)} chars")

        try:
            raw_response = await generator.generate_prompts(message)
        except Exception as e:
            log.error(f"  Prompt generation failed for row {row.row_id}: {e}")
            state.rows[row.row_id].status = "failed"
            state.rows[row.row_id].error = str(e)
            save_checkpoint(state)
            continue

        log.info(f"  Response received: {len(raw_response)} chars")

        # Import the parser from claude_automator (same parsing logic)
        from agents.claude_automator import _parse_prompts

        prompt_texts = _parse_prompts(raw_response)
        log.info(f"  Parsed {len(prompt_texts)} prompts")

        # Validate prompts against CD V3 rules if CD mode is active
        if generator.use_cd_format:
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

        # Save raw response separately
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
            f"count={len(prompts)}, hash={row_prompts.aggregate_hash[:16]}..., source=openclaw",
        )

        # Small delay between requests
        if idx < len(pending_rows) - 1:
            await asyncio.sleep(1)

    await generator.close()

    done = sum(1 for r in state.rows.values() if r.status == "prompts_generated")
    failed = sum(1 for r in state.rows.values() if r.status == "failed")
    log.info(f"Prompt generation complete: {done} succeeded, {failed} failed")
