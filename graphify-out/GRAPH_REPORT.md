# Graph Report - .  (2026-04-10)

## Corpus Check
- 65 files · ~31,901 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 400 nodes · 632 edges · 47 communities detected
- Extraction: 72% EXTRACTED · 28% INFERRED · 0% AMBIGUOUS · INFERRED: 175 edges (avg confidence: 0.5)
- Token cost: 0 input · 0 output

## God Nodes (most connected - your core abstractions)
1. `PipelineState` - 38 edges
2. `PipelineConfig` - 30 edges
3. `RowPrompts` - 28 edges
4. `RowData` - 19 edges
5. `PipelineStage` - 18 edges
6. `SinglePrompt` - 16 edges
7. `RateLimiter` - 13 edges
8. `VizAgent` - 13 edges
9. `PocketFMAdapter` - 13 edges
10. `PipelineRunner` - 13 edges

## Surprising Connections (you probably didn't know these)
- `Return the correct prompt generation handler based on config.` --uses--> `PipelineConfig`  [INFERRED]
  main.py → models/config_model.py
- `Return the correct prompt generation handler based on config.` --uses--> `RowPrompts`  [INFERRED]
  main.py → models/prompt_data.py
- `Start or resume the full pipeline.` --uses--> `PipelineConfig`  [INFERRED]
  main.py → models/config_model.py
- `Start or resume the full pipeline.` --uses--> `RowPrompts`  [INFERRED]
  main.py → models/prompt_data.py
- `Run the PocketFM API capture tool.` --uses--> `PipelineConfig`  [INFERRED]
  main.py → models/config_model.py

## Communities

### Community 0 - "Community 0"
Cohesion: 0.08
Nodes (39): load_checkpoint(), Atomically save pipeline state to disk., Load pipeline state from disk. Returns None if no state file exists., Reset pipeline state to a target stage for re-processing., reset_to_stage(), save_checkpoint(), Interactive config collection. Asks user for all project-specific settings., run() (+31 more)

### Community 1 - "Community 1"
Cohesion: 0.1
Nodes (32): BaseModel, _check_rate_limit(), _find_element(), _parse_prompts(), _paste_via_clipboard(), Parse individual prompts from Claude's response.     Tries multiple strategies t, Check if Claude.ai is showing a rate limit message., Automate Claude.ai to generate prompts for each row.      Key behaviors:     - U (+24 more)

### Community 2 - "Community 2"
Cohesion: 0.11
Nodes (18): ABC, BaseImageAdapter, ImageResult, BaseImageAdapter, _download_image(), Image Generator — Concurrent API calls to PocketFM.  Bypasses the web UI's 1-at-, Download an image from URL to local path., Generate images for all verified prompts using PocketFM API.      For each row: (+10 more)

### Community 3 - "Community 3"
Cohesion: 0.09
Nodes (27): add_location(), _build_aliases(), extract_from_excel(), extract_from_gspread(), extract_from_sheet(), find_characters_in_prompt(), find_locations_in_prompt(), get_all_reference_images_for_prompt() (+19 more)

### Community 4 - "Community 4"
Cohesion: 0.11
Nodes (6): FastAPI dashboard server — serves static files and WebSocket event stream., Start the dashboard server programmatically., start_server(), File-based state watcher — polls state.json and tails audit.log.  Used when the, Read the last N audit entries from the log file., StateWatcher

### Community 5 - "Community 5"
Cohesion: 0.17
Nodes (1): VizAgent

### Community 6 - "Community 6"
Cohesion: 0.21
Nodes (1): Agent

### Community 7 - "Community 7"
Cohesion: 0.31
Nodes (1): VizEventMapper

### Community 8 - "Community 8"
Cohesion: 0.31
Nodes (9): _col_letter_to_index(), _extract_sheet_id(), _get_credentials(), _index_to_col_letter(), Upload an image to Google Drive and return the shareable URL., Convert 0-indexed column number to letter (0=A, 1=B, ..., 25=Z, 26=AA)., Upload images to Drive and write URLs back to respective sheet rows., run() (+1 more)

### Community 9 - "Community 9"
Cohesion: 0.36
Nodes (9): _audit(), _make_rows(), Demo mode — simulates pipeline events so you can see the dashboard in action., Write a demo config so the dashboard has something to show., Simulate a full pipeline run with realistic timing., run_demo(), _state_update(), _ts() (+1 more)

### Community 10 - "Community 10"
Cohesion: 0.31
Nodes (1): EventMapper

### Community 11 - "Community 11"
Cohesion: 0.38
Nodes (9): buildRoom(), diamond(), drawClock(), drawFloor(), drawPlant(), drawPoster(), drawWalls(), drawWindow() (+1 more)

### Community 12 - "Community 12"
Cohesion: 0.33
Nodes (8): RowProgress, _col_letter_to_index(), _extract_sheet_id(), _get_gspread_client(), Authenticate with Google Sheets using service account or OAuth., Convert column letter (A, B, ..., Z, AA, AB, ...) to 0-indexed number., Read rows from Google Sheet and populate state., run()

### Community 13 - "Community 13"
Cohesion: 0.31
Nodes (8): log_validation_result(), Prompt Validator — ensures generated prompts follow the Continuity Director V3 f, Validate a set of prompts (all variants for a row)., Log validation results with appropriate severity., Validate a single prompt against CD V3 rules., validate_prompt(), validate_prompt_set(), ValidationResult

### Community 14 - "Community 14"
Cohesion: 0.25
Nodes (3): EventBus, EventBus — asyncio-based fan-out event system.  Any producer calls bus.emit(even, Push an event to all subscriber queues. Safe to call from sync code.

### Community 15 - "Community 15"
Cohesion: 0.29
Nodes (4): is_valid_image_file(), Check if a file exists and has valid image header bytes., Check that all row IDs are unique. Returns (ok, list_of_duplicates)., validate_row_ids_unique()

### Community 16 - "Community 16"
Cohesion: 0.38
Nodes (4): connect(), handleSnapshot(), handleStateUpdate(), init()

### Community 17 - "Community 17"
Cohesion: 0.67
Nodes (6): drawAccessory(), drawCharFrame(), drawHair(), generateSpriteTextures(), oR(), sR()

### Community 18 - "Community 18"
Cohesion: 0.53
Nodes (4): createWorkstations(), darken(), drawChair(), drawDesk()

### Community 19 - "Community 19"
Cohesion: 0.4
Nodes (0): 

### Community 20 - "Community 20"
Cohesion: 0.4
Nodes (0): 

### Community 21 - "Community 21"
Cohesion: 0.6
Nodes (3): boot(), connectWS(), updateHUD()

### Community 22 - "Community 22"
Cohesion: 0.4
Nodes (0): 

### Community 23 - "Community 23"
Cohesion: 0.6
Nodes (3): deskTile(), findCorridor(), getPath()

### Community 24 - "Community 24"
Cohesion: 0.4
Nodes (1): Camera

### Community 25 - "Community 25"
Cohesion: 0.5
Nodes (3): PocketFM API Cookie Capture Tool.  Opens the PocketFM playground in Playwright,, Capture auth cookies from the PocketFM browser session., run_capture()

### Community 26 - "Community 26"
Cohesion: 0.5
Nodes (2): audit(), Append a JSON-lines entry to the audit log.

### Community 27 - "Community 27"
Cohesion: 0.83
Nodes (3): initStatusPanel(), render(), updateStatusPanel()

### Community 28 - "Community 28"
Cohesion: 0.67
Nodes (2): addAuditEntry(), formatTime()

### Community 29 - "Community 29"
Cohesion: 0.83
Nodes (3): initRowsTable(), render(), updateRowsTable()

### Community 30 - "Community 30"
Cohesion: 0.83
Nodes (3): buildDesk(), createVizWorkstations(), darken()

### Community 31 - "Community 31"
Cohesion: 0.5
Nodes (0): 

### Community 32 - "Community 32"
Cohesion: 0.83
Nodes (3): blend(), buildRoomBase(), diamond()

### Community 33 - "Community 33"
Cohesion: 0.67
Nodes (2): Decorator for async functions: exponential backoff with jitter., with_retry()

### Community 34 - "Community 34"
Cohesion: 0.67
Nodes (2): compute_sha256(), Compute SHA-256 hash of the exact UTF-8 bytes of a string.

### Community 35 - "Community 35"
Cohesion: 1.0
Nodes (2): initErrorsPanel(), updateErrorsPanel()

### Community 36 - "Community 36"
Cohesion: 1.0
Nodes (2): buildCorridor(), diamond()

### Community 37 - "Community 37"
Cohesion: 1.0
Nodes (0): 

### Community 38 - "Community 38"
Cohesion: 1.0
Nodes (0): 

### Community 39 - "Community 39"
Cohesion: 1.0
Nodes (0): 

### Community 40 - "Community 40"
Cohesion: 1.0
Nodes (0): 

### Community 41 - "Community 41"
Cohesion: 1.0
Nodes (0): 

### Community 42 - "Community 42"
Cohesion: 1.0
Nodes (0): 

### Community 43 - "Community 43"
Cohesion: 1.0
Nodes (0): 

### Community 44 - "Community 44"
Cohesion: 1.0
Nodes (0): 

### Community 45 - "Community 45"
Cohesion: 1.0
Nodes (1): Generate an image from a prompt. Returns the result with URL or local path.

### Community 46 - "Community 46"
Cohesion: 1.0
Nodes (1): Check if the image generation service is available.

## Knowledge Gaps
- **39 isolated node(s):** `PocketFM API Cookie Capture Tool.  Opens the PocketFM playground in Playwright,`, `Capture auth cookies from the PocketFM browser session.`, `Token bucket rate limiter for async operations.`, `Block until a request slot is available.`, `Append a JSON-lines entry to the audit log.` (+34 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Community 37`** (2 nodes): `config-panel.js`, `initConfigPanel()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 38`** (2 nodes): `room-vault.js`, `decorateVault()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 39`** (2 nodes): `room-prompt-lab.js`, `decoratePromptLab()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 40`** (2 nodes): `room-sheets-dispatch.js`, `decorateSheetsDispatch()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 41`** (2 nodes): `room-sheets-archive.js`, `decorateSheetsArchive()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 42`** (2 nodes): `room-image-studio.js`, `decorateImageStudio()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 43`** (1 nodes): `serve_dashboard.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 44`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 45`** (1 nodes): `Generate an image from a prompt. Returns the result with URL or local path.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 46`** (1 nodes): `Check if the image generation service is available.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PipelineState` connect `Community 0` to `Community 8`, `Community 1`, `Community 2`, `Community 12`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Why does `PipelineConfig` connect `Community 1` to `Community 0`, `Community 8`, `Community 2`, `Community 12`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Why does `RowPrompts` connect `Community 1` to `Community 0`, `Community 2`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `PipelineState` (e.g. with `Return the correct prompt generation handler based on config.` and `Start or resume the full pipeline.`) actually correct?**
  _`PipelineState` has 36 INFERRED edges - model-reasoned connections that need verification._
- **Are the 28 inferred relationships involving `PipelineConfig` (e.g. with `Return the correct prompt generation handler based on config.` and `Start or resume the full pipeline.`) actually correct?**
  _`PipelineConfig` has 28 INFERRED edges - model-reasoned connections that need verification._
- **Are the 23 inferred relationships involving `RowPrompts` (e.g. with `Return the correct prompt generation handler based on config.` and `Start or resume the full pipeline.`) actually correct?**
  _`RowPrompts` has 23 INFERRED edges - model-reasoned connections that need verification._
- **Are the 15 inferred relationships involving `RowData` (e.g. with `Try the primary selector, then fallbacks.` and `Paste text using clipboard API — avoids newline-as-Enter problem.      This is t`) actually correct?**
  _`RowData` has 15 INFERRED edges - model-reasoned connections that need verification._