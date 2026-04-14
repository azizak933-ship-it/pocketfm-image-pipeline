"""
Demo mode — simulates pipeline events so you can see the dashboard in action.
"""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from dashboard.event_bus import bus


DEMO_ROWS = ["ROW_001", "ROW_002", "ROW_003", "ROW_004", "ROW_005"]


def _ts():
    return datetime.now(timezone.utc).isoformat()


def _audit(stage, row_id, action, detail=""):
    event = {
        "type": "audit_event",
        "ts": _ts(),
        "data": {
            "ts": _ts(),
            "stage": stage,
            "row_id": row_id,
            "action": action,
            "detail": detail,
            "level": "INFO",
        },
    }
    bus.emit(event)


def _state_update(stage, rows):
    event = {
        "type": "state_update",
        "ts": _ts(),
        "data": {
            "pipeline_id": "demo1234",
            "stage": stage,
            "failed_at": None,
            "config_path": "data/config.json",
            "rows": rows,
            "started_at": _ts(),
            "last_checkpoint": _ts(),
            "total_rows": len(DEMO_ROWS),
            "completed_rows": sum(
                1 for r in rows.values() if r["status"] == "written_back"
            ),
            "version": "1.0",
        },
    }
    bus.emit(event)


def _make_rows(statuses):
    rows = {}
    for i, row_id in enumerate(DEMO_ROWS):
        status = statuses.get(row_id, "pending")
        rows[row_id] = {
            "row_id": row_id,
            "row_index": i + 2,
            "status": status,
            "prompt_count": 3 if status not in ("pending",) else None,
            "prompts_hash": "abc123" if status not in ("pending",) else None,
            "image_paths": [f"data/images/row_{row_id}/p{j}.png" for j in range(3)]
            if status in ("images_generated", "written_back")
            else [],
            "image_urls": []
            if status != "written_back"
            else [f"https://drive.google.com/file/{row_id}_{j}" for j in range(3)],
            "error": None,
            "last_updated": _ts(),
        }
    return rows


async def _write_demo_config():
    """Write a demo config so the dashboard has something to show."""
    config = {
        "project_name": "Demo Project",
        "sheet_url": "https://docs.google.com/spreadsheets/d/demo123/edit",
        "sheet_tab_name": "Sheet1",
        "prompt_gen_method": "ollama",
        "image_model": "gemini-3-pro",
        "aspect_ratio": "16:9",
        "prompts_per_row": 3,
        "max_concurrent_images": 3,
    }
    Path("data").mkdir(exist_ok=True)
    Path("data/config.json").write_text(json.dumps(config, indent=2))


async def run_demo():
    """Simulate a full pipeline run with realistic timing."""
    await _write_demo_config()
    statuses = {r: "pending" for r in DEMO_ROWS}

    print("Demo: starting simulated pipeline run...")
    await asyncio.sleep(2)

    # --- READ stage ---
    _audit("READ", "-", "stage_started")
    _state_update("READ", _make_rows(statuses))
    await asyncio.sleep(2)
    _audit("READ", "-", "rows_read", f"total={len(DEMO_ROWS)}, skipped=0")
    _audit("READ", "-", "stage_completed")
    await asyncio.sleep(1)

    # --- PROMPT_GEN stage ---
    _audit("PROMPT_GEN", "-", "stage_started")
    _state_update("PROMPT_GEN", _make_rows(statuses))
    await asyncio.sleep(1.5)

    for row_id in DEMO_ROWS:
        statuses[row_id] = "prompts_generated"
        _audit(
            "PROMPT_GEN", row_id, "prompts_generated", "count=3, hash=a1b2c3d4e5f6..."
        )
        _state_update("PROMPT_GEN", _make_rows(statuses))
        await asyncio.sleep(2)

    _audit("PROMPT_GEN", "-", "stage_completed")
    await asyncio.sleep(1)

    # --- STORE stage ---
    _audit("STORE", "-", "stage_started")
    _state_update("STORE", _make_rows(statuses))
    await asyncio.sleep(1.5)

    for row_id in DEMO_ROWS:
        statuses[row_id] = "prompts_stored"
        _audit("STORE", row_id, "prompts_verified", "count=3")
        _state_update("STORE", _make_rows(statuses))
        await asyncio.sleep(1)

    _audit("STORE", "-", "stage_completed")
    await asyncio.sleep(1)

    # --- IMAGE_GEN stage ---
    _audit("IMAGE_GEN", "-", "stage_started")
    _state_update("IMAGE_GEN", _make_rows(statuses))
    await asyncio.sleep(1.5)

    for row_id in DEMO_ROWS:
        statuses[row_id] = "images_generated"
        _audit("IMAGE_GEN", row_id, "images_generated", "success=3, failed=0")
        _state_update("IMAGE_GEN", _make_rows(statuses))
        await asyncio.sleep(3)

    _audit("IMAGE_GEN", "-", "stage_completed")
    await asyncio.sleep(1)

    # --- WRITE_BACK stage ---
    _audit("WRITE_BACK", "-", "stage_started")
    _state_update("WRITE_BACK", _make_rows(statuses))
    await asyncio.sleep(1.5)

    for row_id in DEMO_ROWS:
        statuses[row_id] = "written_back"
        _audit("WRITE_BACK", row_id, "images_written", "urls=3")
        _state_update("WRITE_BACK", _make_rows(statuses))
        await asyncio.sleep(1.5)

    _audit("WRITE_BACK", "-", "stage_completed")
    await asyncio.sleep(1)

    # --- DONE ---
    _audit("DONE", "-", "pipeline_completed", f"total_rows={len(DEMO_ROWS)}")
    _state_update("DONE", _make_rows(statuses))

    print("Demo: pipeline simulation complete!")
    # Keep running so dashboard stays connected
    while True:
        await asyncio.sleep(10)
