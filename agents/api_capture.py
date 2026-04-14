"""
PocketFM API Cookie Capture Tool.

Opens the PocketFM playground in Playwright, lets the user log in,
then extracts the HttpOnly session cookies needed for direct API calls.

CONFIRMED API: gen-axis.pocketfm.com (auth via HttpOnly cookies, async task-based)

Usage: python main.py capture-api
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright

from utils.logger import setup_logger

log = setup_logger()

POCKETFM_URL = "https://genai-tools.pocketfm.ai/playground"
API_DOMAIN = "gen-axis.pocketfm.com"
CAPTURE_FILE = Path("data/api_capture.json")


async def run_capture():
    """Capture auth cookies from the PocketFM browser session."""
    log.info("=" * 60)
    log.info("PocketFM Cookie Capture Tool")
    log.info("=" * 60)
    log.info(f"\nThis will open {POCKETFM_URL} in a browser.")
    log.info("Steps:")
    log.info("  1. Log in if needed")
    log.info("  2. Generate ONE test image (any prompt) to confirm it works")
    log.info("  3. Come back here and press Enter")
    log.info("\nI will extract the session cookies for direct API access.\n")

    input("Press Enter to start...")

    async with async_playwright() as pw:
        # Use persistent context to reuse login session
        user_data_dir = Path.home() / ".cache" / "pipeline-browser-profile"
        user_data_dir.mkdir(parents=True, exist_ok=True)

        context = await pw.chromium.launch_persistent_context(
            str(user_data_dir),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )

        page = context.pages[0] if context.pages else await context.new_page()

        log.info(f"Navigating to {POCKETFM_URL}...")
        await page.goto(POCKETFM_URL, wait_until="networkidle")

        log.info("\n--- Browser is open ---")
        log.info("Please log in (if needed) and generate one test image.")
        log.info("This confirms the session is active.\n")

        input("Press Enter AFTER you see a generated image...")

        # Extract ALL cookies from the browser context
        # This includes HttpOnly cookies that JavaScript can't access
        all_cookies = await context.cookies()

        # Filter for cookies relevant to the API domain
        api_cookies = {}
        frontend_cookies = {}

        for cookie in all_cookies:
            domain = cookie.get("domain", "")
            name = cookie["name"]
            value = cookie["value"]

            if API_DOMAIN in domain or "pocketfm" in domain:
                api_cookies[name] = value
            if "genai-tools" in domain or "pocketfm" in domain:
                frontend_cookies[name] = value

        log.info(
            f"\nCaptured {len(api_cookies)} API cookies, {len(frontend_cookies)} frontend cookies"
        )
        log.info(f"Cookie names: {list(api_cookies.keys())}")

        # Also capture by intercepting a live API request
        captured_request_cookies = {}

        async def capture_request_cookies(request):
            if API_DOMAIN in request.url and request.method == "GET":
                headers = request.all_headers()
                cookie_header = headers.get("cookie", "")
                for part in cookie_header.split(";"):
                    part = part.strip()
                    if "=" in part:
                        k, v = part.split("=", 1)
                        captured_request_cookies[k.strip()] = v.strip()

        page.on("request", capture_request_cookies)

        # Trigger a task list fetch to capture cookies in flight
        await page.reload(wait_until="networkidle")
        await asyncio.sleep(3)

        page.remove_listener("request", capture_request_cookies)

        # Merge all cookie sources (request cookies are most reliable)
        final_cookies = {**api_cookies, **frontend_cookies, **captured_request_cookies}

        if not final_cookies:
            log.error("No cookies captured! Make sure you are logged in.")
            log.error("Try logging out and back in, then run capture-api again.")
            await context.close()
            return

        log.info(f"\nFinal cookie count: {len(final_cookies)}")
        log.info(f"Final cookie names: {list(final_cookies.keys())}")

        # Test the cookies by making an API call
        log.info("\nTesting cookies against the API...")
        test_resp = await page.evaluate(
            """async () => {
                const resp = await fetch('https://gen-axis.pocketfm.com/api/playground/tasks/?page_no=1', {
                    credentials: 'include'
                });
                return { status: resp.status, ok: resp.ok };
            }"""
        )
        log.info(f"API test: status={test_resp['status']}, ok={test_resp['ok']}")

        await context.close()

    # Save the capture file
    spec = {
        "api_base": f"https://{API_DOMAIN}/api/playground",
        "generate_endpoint": f"https://{API_DOMAIN}/api/playground/generate/nano-banana/",
        "tasks_endpoint": f"https://{API_DOMAIN}/api/playground/tasks/",
        "cookies": final_cookies,
        "auth_method": "httponly_cookies",
        "api_type": "async_task_based",
        "request_body_format": {
            "prompt": "<prompt text>",
            "aspect_ratio": "<e.g. 1:1, 16:9, 9:16>",
            "resolution": "<1K, 2K, or 4K>",
            "model_name": "Nano Banana (Gemini 3 Pro)",
            "model_id": "gemini-3-pro-image-preview",
            "num_images": 1,
        },
        "response_flow": {
            "step_1": "POST /generate/{model}/ → 202 {task_id, status: pending}",
            "step_2": "GET /tasks/{task_id}/ → poll until status: completed",
            "step_3": "completed response has file_url → GCS PNG URL",
        },
        "known_models": {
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
        },
        "available_aspect_ratios": [
            "Default",
            "1:1",
            "16:9",
            "9:16",
            "4:3",
            "3:2",
            "2:3",
            "5:4",
            "4:5",
            "3:4",
            "21:9",
        ],
        "available_resolutions": ["1K", "2K", "4K"],
        "available_image_counts": [1, 2],
        "generation_time_estimate_seconds": 60,
        "concurrent_requests_supported": True,
        "captured_at": datetime.now().isoformat(),
        "notes": (
            "Auth cookies expire periodically. Re-run capture-api if you get 401/403 errors. "
            "The Playwright persistent browser profile at ~/.cache/pipeline-browser-profile/ "
            "preserves the login session between captures."
        ),
    }

    CAPTURE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CAPTURE_FILE, "w") as f:
        json.dump(spec, f, indent=2)

    log.info(f"\nAPI spec + cookies saved to {CAPTURE_FILE}")
    log.info("You can now run the pipeline: python main.py run")
