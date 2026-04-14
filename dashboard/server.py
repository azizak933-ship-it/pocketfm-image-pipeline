"""
FastAPI dashboard server — serves static files and WebSocket event stream.
"""

import asyncio
import json
import webbrowser
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from dashboard.event_bus import bus
from dashboard.state_watcher import StateWatcher

STATIC_DIR = Path(__file__).parent / "static"
DATA_DIR = Path("data")

app = FastAPI(title="Pipeline Dashboard")
watcher = StateWatcher()

# Serve static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/viz")
async def viz_page():
    return FileResponse(str(STATIC_DIR / "viz.html"))


@app.get("/api/state")
async def get_state():
    state_file = DATA_DIR / "state.json"
    if state_file.exists():
        return JSONResponse(json.loads(state_file.read_text()))
    return JSONResponse({"stage": "INIT", "rows": {}})


@app.get("/api/config")
async def get_config():
    config_file = DATA_DIR / "config.json"
    if config_file.exists():
        return JSONResponse(json.loads(config_file.read_text()))
    return JSONResponse({})


@app.get("/api/audit")
async def get_audit(last: int = 50):
    return JSONResponse(watcher.get_recent_audit(last))


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    queue = bus.subscribe()

    # Send initial snapshot
    state_file = DATA_DIR / "state.json"
    state = (
        json.loads(state_file.read_text())
        if state_file.exists()
        else {"stage": "INIT", "rows": {}}
    )
    config_file = DATA_DIR / "config.json"
    config = json.loads(config_file.read_text()) if config_file.exists() else {}
    audit_entries = watcher.get_recent_audit(50)

    await ws.send_json(
        {
            "type": "snapshot",
            "data": {
                "state": state,
                "config": config,
                "audit": audit_entries,
            },
        }
    )

    try:
        # Stream events from the bus
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15.0)
                await ws.send_json(event)
            except asyncio.TimeoutError:
                # Heartbeat
                await ws.send_json({"type": "ping"})
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        bus.unsubscribe(queue)


async def start_server(
    port: int = 8420,
    with_pipeline: bool = False,
    open_browser: bool = False,
    demo: bool = False,
):
    """Start the dashboard server programmatically."""
    import os
    import uvicorn

    # Respect PORT env var (for launch.json / preview tools)
    port = int(os.environ.get("PORT", port))

    # Start the file watcher as a background task
    watcher_task = asyncio.create_task(watcher.start())

    # Demo mode — simulate pipeline events
    pipeline_task = None
    if demo:
        from dashboard.demo import run_demo

        pipeline_task = asyncio.create_task(run_demo())
    elif with_pipeline:

        async def run_pipeline():
            await asyncio.sleep(1)
            from main import cmd_run

            try:
                await cmd_run()
            except Exception as e:
                print(f"Pipeline error: {e}")

        pipeline_task = asyncio.create_task(run_pipeline())

    if open_browser:
        asyncio.get_event_loop().call_later(
            1.5, lambda: webbrowser.open(f"http://localhost:{port}")
        )

    print(f"Dashboard running at http://localhost:{port}")
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning")
    server = uvicorn.Server(config)

    try:
        await server.serve()
    finally:
        await watcher.stop()
        if pipeline_task:
            pipeline_task.cancel()
        watcher_task.cancel()
