"""
PocketFM GenAI Tools adapter — based on LIVE API testing.

CONFIRMED API CONTRACT (tested 2026-04-08):

1. POST https://gen-axis.pocketfm.com/api/playground/generate/{model_path}/
   - Returns 202 (Accepted) — ASYNC, creates a task
   - Body: {"prompt", "aspect_ratio", "resolution", "model_name", "model_id", "num_images"}
   - Auth: HttpOnly cookies (must be extracted from browser session via Playwright)

2. GET https://gen-axis.pocketfm.com/api/playground/tasks/{task_id}/
   - Poll until status changes from "pending" to "completed" (or "failed")
   - Completed response has file_url → Google Cloud Storage PNG URL

3. GET https://gen-axis.pocketfm.com/api/playground/tasks/?page_no=1&email={email}
   - Lists all tasks (paginated)

Generation time: ~60-90 seconds per image at 2K resolution.
Concurrent requests: SUPPORTED (confirmed multiple tasks running simultaneously).
"""

import asyncio
import json
import time
from pathlib import Path
from typing import Optional

import httpx

from adapters.base_image_adapter import BaseImageAdapter, ImageResult
from utils.logger import setup_logger
from utils.retry import with_retry

log = setup_logger()

API_BASE = "https://gen-axis.pocketfm.com/api/playground"
CAPTURE_FILE = Path("data/api_capture.json")

# Known model configurations
MODELS = {
    "gemini-3-pro": {
        "path": "nano-banana",
        "model_id": "gemini-3-pro-image-preview",
        "model_name": "Nano Banana (Gemini 3 Pro)",
    },
    "gemini-2.5-flash": {
        "path": "nano-banana",
        "model_id": "gemini-2.5-flash-preview-image-generation",
        "model_name": "Nano Banana (Gemini 2.5 Flash)",
    },
    "gemini-3.1-flash": {
        "path": "nano-banana",
        "model_id": "gemini-3.1-flash-image-preview",
        "model_name": "Nano Banana (Gemini 3.1 Flash)",
    },
}

# Default polling config
POLL_INTERVAL_SECONDS = 5
POLL_MAX_ATTEMPTS = 60  # 5 minutes max wait


class PocketFMAdapter(BaseImageAdapter):
    def __init__(
        self, cookies: dict[str, str] = None, capture_path: str = str(CAPTURE_FILE)
    ):
        """
        Initialize with auth cookies extracted from browser session.

        Args:
            cookies: Dict of cookie name→value pairs from browser session.
                     If None, loads from api_capture.json.
        """
        self.cookies = cookies or {}

        if not self.cookies and Path(capture_path).exists():
            with open(capture_path) as f:
                spec = json.load(f)
            self.cookies = spec.get("cookies", {})

        if not self.cookies:
            log.warning(
                "No auth cookies provided. API calls will likely fail with 401. "
                "Run 'python main.py capture-api' to capture cookies from browser."
            )

        self.client = httpx.AsyncClient(
            timeout=30.0,
            cookies=self.cookies,
            headers={"Content-Type": "application/json"},
        )
        log.info(f"PocketFM adapter initialized (cookies: {len(self.cookies)} entries)")

    def _resolve_model(self, model: str) -> dict:
        """Resolve a model name to its API parameters."""
        if model in MODELS:
            return MODELS[model]
        # Try matching by model_id
        for cfg in MODELS.values():
            if cfg["model_id"] == model:
                return cfg
        # Default to Gemini 3 Pro
        log.warning(f"Unknown model '{model}', defaulting to gemini-3-pro")
        return MODELS["gemini-3-pro"]

    @with_retry(
        max_attempts=3,
        base_delay=5.0,
        retryable_exceptions=(httpx.TransportError, httpx.TimeoutException),
    )
    async def _submit_task(
        self,
        prompt: str,
        aspect_ratio: str,
        model: str,
        resolution: str = "2K",
        num_images: int = 1,
        reference_image_urls: list[str] = None,
    ) -> int:
        """Submit an image generation task. Returns the task_id.

        Args:
            reference_image_urls: Optional list of character/location reference image URLs.
                                  These are sent as reference_images in the API payload.
        """
        model_cfg = self._resolve_model(model)
        endpoint = f"{API_BASE}/generate/{model_cfg['path']}/"

        body = {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
            "model_name": model_cfg["model_name"],
            "model_id": model_cfg["model_id"],
            "num_images": num_images,
        }

        # Attach reference images if provided
        if reference_image_urls:
            body["reference_images"] = reference_image_urls
            log.info(f"  Attaching {len(reference_image_urls)} reference image(s)")

        resp = await self.client.post(endpoint, json=body)

        if resp.status_code in (401, 403):
            raise RuntimeError(
                f"Auth failed ({resp.status_code}). Cookies may have expired. "
                f"Run 'python main.py capture-api' to re-capture."
            )
        if resp.status_code == 429:
            raise httpx.TransportError("Rate limited (429)")

        if resp.status_code not in (200, 201, 202):
            raise RuntimeError(
                f"Unexpected status {resp.status_code}: {resp.text[:200]}"
            )

        data = resp.json()
        task_id = data.get("task_id") or data.get("id")
        if not task_id:
            # Try to extract from response
            log.warning(f"No task_id in response. Keys: {list(data.keys())}")
            raise RuntimeError(
                f"Cannot extract task_id from response: {list(data.keys())}"
            )

        log.info(f"  Task submitted: {task_id}")
        return task_id

    async def _poll_task(self, task_id: int) -> dict:
        """Poll a task until it completes or fails. Returns the task data."""
        endpoint = f"{API_BASE}/tasks/{task_id}/"

        for attempt in range(POLL_MAX_ATTEMPTS):
            resp = await self.client.get(endpoint)

            if resp.status_code in (401, 403):
                raise RuntimeError("Auth expired during polling. Re-run capture-api.")

            if resp.status_code != 200:
                log.warning(f"  Poll returned {resp.status_code}, retrying...")
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
                continue

            data = resp.json()
            status = data.get("status", "unknown")

            if status == "completed":
                return data
            elif status == "failed":
                raise RuntimeError(f"Task {task_id} failed: {data}")
            elif status == "pending":
                if attempt % 6 == 0:  # Log every 30 seconds
                    log.info(
                        f"  Task {task_id}: still pending ({attempt * POLL_INTERVAL_SECONDS}s)"
                    )
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
            else:
                log.warning(f"  Task {task_id}: unknown status '{status}'")
                await asyncio.sleep(POLL_INTERVAL_SECONDS)

        raise TimeoutError(
            f"Task {task_id} did not complete within {POLL_MAX_ATTEMPTS * POLL_INTERVAL_SECONDS}s"
        )

    async def generate_image(
        self,
        prompt: str,
        aspect_ratio: str,
        model: str,
        reference_image_urls: list[str] = None,
    ) -> ImageResult:
        """
        Generate an image via PocketFM's async task API.

        1. Submit task (POST /generate/{model}/) → get task_id
        2. Poll task (GET /tasks/{id}/) until completed
        3. Return the file_url (Google Cloud Storage PNG)
        """
        start_time = time.monotonic()

        # Step 1: Submit
        task_id = await self._submit_task(
            prompt, aspect_ratio, model, reference_image_urls=reference_image_urls
        )

        # Step 2: Poll until complete
        task_data = await self._poll_task(task_id)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Step 3: Extract image URL
        file_url = task_data.get("file_url")
        if not file_url:
            log.warning(f"  Task {task_id} completed but no file_url found")

        return ImageResult(
            image_url=file_url,
            metadata={
                "task_id": task_id,
                "status": task_data.get("status"),
                "create_time": task_data.get("create_time"),
                "update_time": task_data.get("update_time"),
            },
            generation_time_ms=elapsed_ms,
        )

    async def check_health(self) -> bool:
        """Check if the PocketFM API is reachable and auth is valid."""
        try:
            resp = await self.client.get(
                f"{API_BASE}/tasks/?page_no=1",
                timeout=10.0,
            )
            return resp.status_code == 200
        except Exception:
            return False

    async def close(self):
        await self.client.aclose()
