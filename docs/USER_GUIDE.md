# Production Pipeline — User Guide

A step-by-step guide for running the automation pipeline from start to finish.

---

## What This Does

This pipeline automates the process of:
1. Reading production data from a Google Sheet
2. Generating image prompts using AI (Ollama locally, or Claude.ai)
3. Generating images using PocketFM GenAI Tools (Gemini 3 Pro)
4. Writing the generated image URLs back to the Google Sheet

Everything runs locally on your machine. No cloud deployment needed.

---

## Prerequisites

Before starting, make sure you have:

- **Python 3.11 or newer** — check with `python --version`
- **A Google Cloud service account** — with access to Google Sheets API and Google Drive API
  - Download the `credentials.json` file and place it in the project root
- **A PocketFM account** — logged into https://genai-tools.pocketfm.ai/playground
- **Ollama installed** (optional, for free local prompt generation) — https://ollama.ai
- **A Google Sheet** with your production data ready

---

## First-Time Setup

### 1. Install Dependencies

Open a terminal in the project folder and run:

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Set Up Google Credentials

Place your Google Cloud service account `credentials.json` file in the project root. This file allows the pipeline to read from and write to your Google Sheet.

### 3. Capture the PocketFM API

This step captures the authentication cookies needed to call PocketFM's image generation API directly (bypassing the web UI's 1-at-a-time limit).

```bash
python main.py capture-api
```

**What happens:**
- A browser window opens to the PocketFM playground
- Log in if prompted
- Generate one test image manually (any prompt, any settings)
- The tool captures the API endpoint, authentication cookies, and request format
- Saved to `data/api_capture.json`

**Note:** You'll need to re-run this whenever your PocketFM session expires (usually every few days).

---

## Running the Pipeline

### Step 1: Start a Run

```bash
python main.py run
```

### Step 2: Configure Your Project (first run only)

On the first run, you'll be asked to configure:

1. **Project name** — any name for this batch
2. **Google Sheet URL** — the full URL of your sheet
3. **Sheet tab name** — which tab to read from (default: Sheet1)
4. **Column mapping:**
   - Row ID column — which column has unique identifiers
   - Input columns — which columns to send to the AI for prompt generation
   - Image output column — where to write the generated image URLs
   - Status column — where the pipeline tracks progress
5. **Row range** — start row (default: 2, skips header) and end row
6. **Claude Project URL** — if using Claude.ai for prompt generation
7. **Message template** — how to format the data sent to the AI
8. **Aspect ratio** — for image generation (e.g., 1:1, 16:9, 9:16)
9. **Number of prompts per row** — how many image prompts to generate (1-10)
10. **Max concurrent image requests** — how many images to generate in parallel (default: 3)

Type `CONFIRM` when everything looks correct. This saves to `data/config.json` and won't be asked again for this project.

### Step 3: Watch It Run

The pipeline progresses through these stages automatically:

| Stage | What Happens |
|-------|-------------|
| CONFIG | Loads your saved configuration |
| READ | Reads rows from the Google Sheet |
| PROMPT_GEN | Generates image prompts for each row |
| STORE | Verifies prompt integrity (SHA-256 hashes) |
| IMAGE_GEN | Generates images via PocketFM API |
| WRITE_BACK | Writes image URLs back to the sheet |
| DONE | All complete! |

**Progress is saved after every single row.** If anything goes wrong, just run `python main.py run` again — it picks up exactly where it left off.

---

## Monitoring with the Dashboard

For a visual real-time view of the pipeline:

```bash
python main.py dashboard
```

Then open http://localhost:8420 in your browser.

**What you'll see:**
- **Left panel** — stage progress bar, row-by-row status table, live audit feed, error details
- **Right panel** — an isometric room with agent characters who walk to their workstations and show speech bubbles as they process each row

**Run dashboard alongside the pipeline:**
```bash
# Terminal 1: start the pipeline
python main.py run

# Terminal 2: start the dashboard
python main.py dashboard
```

**Or run both together:**
```bash
python main.py dashboard --with-pipeline
```

---

## Checking Status

To see the current pipeline state without starting a run:

```bash
python main.py status
```

This shows: current stage, total/completed rows, and any failed rows with error messages.

---

## Troubleshooting

### "No API capture file found"

Run `python main.py capture-api` first. You need to capture PocketFM's authentication cookies before image generation can work.

### "PocketFM API returned 401"

Your session cookies have expired. Re-run `python main.py capture-api` and generate a test image to refresh them.

### "Claude.ai login required"

If using Claude.ai for prompt generation, the browser will open and ask you to log in. Log in manually, then press Enter in the terminal.

### "Integrity check failed"

The pipeline detected that a prompt was modified between generation and image creation. This is a safety feature. Check `data/prompts/` for the affected row file and re-run from the PROMPT_GEN stage:

```bash
python main.py reset PROMPT_GEN
python main.py run
```

### Pipeline failed mid-run

Just run `python main.py run` again. It will ask if you want to resume from the failed stage. Type `y`.

### Need to start over from a specific stage

```bash
python main.py reset STAGE_NAME
```

Valid stages: `CONFIG`, `READ`, `PROMPT_GEN`, `STORE`, `IMAGE_GEN`, `WRITE_BACK`

### Verify prompt integrity manually

```bash
python main.py validate
```

This re-checks all SHA-256 hashes for every stored prompt file.

---

## How Long Does It Take?

Rough estimates per row:
- **Prompt generation** (Ollama): 5-15 seconds
- **Prompt generation** (Claude.ai): 10-30 seconds (includes browser delays)
- **Image generation**: 60-90 seconds per image at 2K resolution
- **Sheet writeback**: 2-3 seconds per row

For a batch of 50 rows with 3 prompts each:
- Prompt gen: ~10-25 minutes
- Image gen: ~50-75 minutes (with 3 concurrent)
- Total: ~1-2 hours

The pipeline handles everything automatically — just start it and let it run.

---

## File Locations

| File/Folder | Purpose |
|------------|---------|
| `data/config.json` | Your project configuration |
| `data/state.json` | Pipeline progress (auto-managed) |
| `data/api_capture.json` | PocketFM API authentication |
| `data/prompts/` | Generated prompts per row (JSON) |
| `data/images/` | Downloaded images per row |
| `data/audit.log` | Complete activity log |
| `credentials.json` | Google Cloud service account (you provide this) |

---

## Commands Reference

| Command | What It Does |
|---------|-------------|
| `python main.py run` | Start or resume the pipeline |
| `python main.py dashboard` | Launch the monitoring dashboard |
| `python main.py dashboard --with-pipeline` | Dashboard + pipeline together |
| `python main.py capture-api` | Capture PocketFM API authentication |
| `python main.py status` | Show current pipeline state |
| `python main.py reset STAGE` | Reset to a specific stage |
| `python main.py validate` | Re-verify all prompt hashes |

---

## Glossary

| Term | Meaning |
|------|---------|
| **Row** | One line of production data from the Google Sheet |
| **Prompt** | A text description sent to the image generation AI |
| **Prompt integrity** | SHA-256 hash verification ensuring prompts aren't altered |
| **Checkpoint** | Automatic save point after each row completes |
| **Aspect ratio** | Image dimensions (e.g., 1:1 = square, 16:9 = widescreen) |
| **Ollama** | Free, local AI model runner (no API costs) |
| **OpenClaw** | Web UI for Ollama with API access |
| **PocketFM GenAI** | Image generation service using Gemini 3 Pro |
| **Nano Banana** | PocketFM's internal name for the Gemini 3 Pro model path |
