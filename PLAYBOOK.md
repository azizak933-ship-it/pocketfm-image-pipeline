# PocketFM Image Generation Pipeline — Playbook

> **Purpose**: Everything needed to understand, set up, and run this pipeline — including all technical findings from real production use. Read this before touching any code.

---

## WHAT THIS PIPELINE DOES

Automates a 6-stage production workflow:

```
Google Sheet (production data)
    ↓ READ rows
Prompt Generator (Ollama / Claude.ai)
    ↓ Generate 3-6 image prompts per row
Local Storage (JSON with SHA-256 integrity)
    ↓ Verify every hash
PocketFM GenAI Tools API (direct API calls)
    ↓ Generate images (concurrent, bypasses UI limit)
Google Sheet (write images back to respective rows)
```

---

## FILE STRUCTURE

```
pocketfm-image-pipeline/
├── main.py                    # CLI entry point
├── config/config_agent.py     # Stage: CONFIG — interactive setup
├── orchestrator/
│   ├── state_machine.py       # Stage transitions
│   ├── checkpoint.py          # Atomic state save/load
│   └── runner.py              # Main execution loop
├── agents/
│   ├── sheets_reader.py       # Stage: READ
│   ├── openclaw_promptgen.py  # Stage: PROMPT_GEN (Ollama/OpenClaw)
│   ├── claude_automator.py    # Stage: PROMPT_GEN (Claude.ai UI)
│   ├── prompt_store.py        # Stage: STORE (verification gate)
│   ├── image_generator.py     # Stage: IMAGE_GEN
│   ├── sheets_writer.py       # Stage: WRITE_BACK
│   └── api_capture.py         # One-time: capture PocketFM API spec
├── adapters/
│   ├── base_image_adapter.py
│   └── pocketfm_adapter.py
├── models/                    # Data models
├── utils/                     # Hasher, logger, retry, rate limiter
├── dashboard/                 # Real-time monitoring dashboard
└── data/                      # Runtime data (auto-created)
    ├── config.json            # Project config (gitignored)
    ├── config.example.json    # Template — copy to config.json
    ├── character_bible.json   # Character descriptions + ref image URLs
    ├── character_bible.example.json
    ├── location_bible.json    # Location descriptions + ref image URLs
    ├── location_bible.example.json
    ├── state.json             # Pipeline checkpoint (gitignored)
    ├── api_capture.json       # PocketFM API spec (gitignored — has auth tokens)
    ├── prompts/               # One JSON per row + SHA-256 hashes
    └── audit.log              # Full audit trail (gitignored)
```

---

## SETUP

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Google Sheets credentials

1. Go to https://console.cloud.google.com/
2. Enable **Google Sheets API** and **Google Drive API**
3. Create a Service Account → download JSON key
4. Place it at `credentials.json` (repo root) or set `GOOGLE_CREDS_PATH`
5. Share your Google Sheet with the service account email

### 3. Capture PocketFM API (one-time)

```bash
python main.py capture-api
```

Opens a browser, you log in to PocketFM, generate one test image, come back and press Enter. Saves auth tokens + API spec to `data/api_capture.json`.

**Auth tokens expire.** Re-run `capture-api` if you get 401/403 errors.

### 4. Configure your project

```bash
cp data/config.example.json data/config.json
# Edit data/config.json with your sheet URL, column mapping, etc.
```

Or run `python main.py run` and the CONFIG stage will prompt you interactively.

### 5. Set up character and location bibles

```bash
cp data/character_bible.example.json data/character_bible.json
cp data/location_bible.example.json data/location_bible.json
# Fill in your characters and locations
```

---

## RUNNING THE PIPELINE

```bash
python main.py run          # Start or resume
python main.py status       # Check progress
python main.py validate     # Verify all prompt hashes
python main.py reset STAGE  # Re-run from a specific stage
python main.py capture-api  # Re-capture PocketFM auth
```

### Pipeline stages

```
INIT → CONFIG → READ → PROMPT_GEN → STORE → IMAGE_GEN → WRITE_BACK → DONE
```

Checkpoints after every row. Crash at any point → `python main.py run` resumes exactly where it stopped.

---

## POCKETFM API — CONFIRMED WORKING (tested 2026-04-08)

### Submit a task

```
POST https://gen-axis.pocketfm.com/api/playground/generate/nano-banana/
```

```json
{
  "prompt": "Your image prompt here...",
  "image_urls": ["https://storage.googleapis.com/.../uploads/UUID.png"],
  "model_id": "gemini-3-pro-image-preview",
  "aspect_ratio": "16:9",
  "resolution": "2K",
  "num_images": 1
}
```

**Response:** `{"task_id": 12345678}` — HTTP 202

### ⚠️ Critical API gotchas (learned from production)

| Issue | Wrong | Correct |
|-------|-------|---------|
| Reference image field | `reference_images` | **`image_urls`** — PocketFM silently ignores `reference_images` |
| Reference image URLs | External CDN URLs (Midjourney, etc.) | **PocketFM GCS `uploads/` URLs only** — external URLs silently ignored |
| Resolution casing | `"2k"` | **`"2K"`** — lowercase returns 400 error |
| Poll response field | `output_url` | **`file_url`** — `output_url` doesn't exist |

### Poll for completion

```
GET https://gen-axis.pocketfm.com/api/playground/tasks/{task_id}/
```

```json
{ "status": "completed", "file_url": "https://storage.googleapis.com/...png" }
```

- Status values: `pending` | `in-progress` | `completed` | `failed`
- Poll every 5 seconds
- Typical generation time: 60–90 seconds at 2K

### Available models

| model_id | Notes |
|----------|-------|
| `gemini-3-pro-image-preview` | Best quality |
| `gemini-2.5-flash-preview-image-generation` | Faster |
| `gemini-3.1-flash-image-preview` | Fast |

**Aspect ratios:** 1:1, 16:9, 9:16, 4:3, 3:2, 2:3, 5:4, 4:5, 3:4, 21:9
**Resolutions:** 1K, 2K, 4K

---

## REFERENCE IMAGES — GCS UPLOAD FLOW

PocketFM only accepts images hosted in its own GCS bucket. You cannot pass Midjourney CDN URLs or any other external URL — they are silently ignored.

### Step 1: Get a signed upload URL

```javascript
// Run from the genai-tools.pocketfm.ai browser tab (cookies auto-attached)
const signResp = await fetch('https://gen-axis.pocketfm.com/api/playground/upload/sign/', {
  method: 'POST',
  credentials: 'include',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({file_type: 'image/png', extension: 'png'})
});
const signData = await signResp.json();
// signData.upload_url  — signed GCS PUT URL (expires in minutes)
// signData.public_url  — permanent GCS URL to use in image_urls
```

### Step 2: Upload the image

```javascript
const blob = await fetch(sourceImageUrl).then(r => r.blob());
await fetch(signData.upload_url, {
  method: 'PUT',
  headers: {'Content-Type': 'image/png'},
  body: blob
});
// Now use signData.public_url in your image_urls array
```

### Full helper function

```javascript
async function uploadRefToGCS(imageUrl) {
  const sign = await fetch('https://gen-axis.pocketfm.com/api/playground/upload/sign/', {
    method: 'POST', credentials: 'include',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({file_type: 'image/png', extension: 'png'})
  }).then(r => r.json());

  const blob = await fetch(imageUrl).then(r => r.blob());
  await fetch(sign.upload_url, {method: 'PUT', headers: {'Content-Type': 'image/png'}, body: blob});

  return sign.public_url;  // ← use this in image_urls
}
```

**Note:** The sign endpoint is a direct `fetch()` call from the page — NOT a Next.js Server Action. It can be called directly from the browser console.

### Per-prompt reference assignment

Only include reference images for characters that APPEAR in that specific prompt:

1. Parse the Character Anchor Declaration: `"In this scene: the ... is [NAME]."`
2. Include only GCS URLs for matched characters
3. Environment/insert shots (no anchor declaration) → `"image_urls": []`
4. Max 10 reference images per generation (PocketFM hard limit)

---

## BROWSER-BASED API ACCESS

The PocketFM tab at `https://genai-tools.pocketfm.ai/playground` keeps active auth cookies. You can call the API directly from the browser console — no cookie extraction needed.

```javascript
// Submit a task directly from the browser console
const resp = await fetch('https://gen-axis.pocketfm.com/api/playground/generate/nano-banana/', {
  method: 'POST',
  credentials: 'include',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    prompt: "...",
    image_urls: ["https://storage.googleapis.com/.../uploads/UUID.png"],
    model_id: "gemini-3-pro-image-preview",
    aspect_ratio: "16:9",
    resolution: "2K",
    num_images: 1
  })
});
const data = await resp.json();
// data.task_id → poll with GET /api/playground/tasks/{task_id}/
```

---

## BROWSER ↔ PYTHON DATA TRANSFER

### ⚠️ HTTP POST to localhost is blocked

Chrome's Private Network Access policy blocks HTTP POST requests from HTTPS pages (like `genai-tools.pocketfm.ai`) to `localhost`. **WebSocket is not blocked.**

### Pattern: Send data from browser to Python

```python
# Python: start WebSocket server
import asyncio, websockets, json

async def handler(ws):
    data = await ws.recv()
    with open('output.json', 'w') as f: f.write(data)
    await ws.send('{"ok":true}')

asyncio.run(websockets.serve(handler, '127.0.0.1', 18892).__aenter__().__await__())
```

```javascript
// Browser: send data
const ws = new WebSocket('ws://127.0.0.1:18892');
ws.onopen = () => ws.send(JSON.stringify(myData));
```

### Pattern: Inject large scripts (50KB+) from Python into browser

```python
# Python: serve the script
async def handler(ws):
    script = open('/tmp/script.js').read()
    await ws.send(script)
    reply = await ws.recv()  # wait for confirmation
```

```javascript
// Browser: receive and eval
const ws = new WebSocket('ws://127.0.0.1:18893');
ws.onmessage = (e) => { eval(e.data); ws.send('done'); };
```

### ⚠️ window.fetch override doesn't intercept Server Actions

Next.js Server Actions capture the `fetch` reference at module load time. Overriding `window.fetch` after page load does NOT intercept Server Action calls. It only intercepts direct `fetch()` calls in page components (like the generate and sign endpoints). Save the original before overriding:

```javascript
const savedFetch = window.fetch;  // save original FIRST
window.fetch = async function(...args) { /* your override */ return savedFetch.apply(this, args); };
// Use savedFetch for calls you want to bypass the override
```

---

## PROMPT INTEGRITY SYSTEM

Prompts are hashed at three checkpoints to guarantee zero silent corruption:

```
[PROMPT_GEN]  Generate text → SHA-256 hash immediately
[STORE]       Read from disk → recompute hash → compare → HALT if mismatch
[IMAGE_GEN]   Read from disk → recompute hash → compare → HALT if mismatch
              → send EXACT bytes to image API
```

Storage format (`data/prompts/row_N.json`):

```json
{
  "row_id": "20",
  "prompts": [
    {"index": 0, "text": "In this scene...", "sha256": "a1b2c3..."}
  ],
  "aggregate_hash": "f6e5d4..."
}
```

**Never manually edit files in `data/prompts/`** — this breaks integrity hashes.

---

## CONTINUITY DIRECTOR V3 — PROMPT FORMULA

For drama/narrative image generation, the CD V3 formula produces consistent cinematic results. Every prompt must follow this exact 7-element structure:

```
1. CHARACTER ANCHOR DECLARATION
   "In this scene: the [full physical description + costume] is [CHARACTER NAME]."
   - Use "the" (definite article), never "a"
   - One declaration per character, stacked if multiple

2. SHOT TYPE + CAMERA ANGLE of [subject + action + full location name]
   e.g. "Low-angle medium shot of...", "Extreme close-up of..."

3. COSTUME DETAIL
   Fabric, colour, key accessories — specific physical facts only

4. CHARACTER POSITIONS AND EYELINES
   Where each character is. NEVER looking into the lens.

5. DEPTH NOTE
   Foreground / midground / background — all three required

6. MOOD STATEMENT
   One emotionally specific sentence — translate emotion into physical detail
   (jaw, eyes, hands, posture, breath)

7. FIXED SUFFIX (never change)
   "Photorealistic, ARRI Alexa, anamorphic lens, film grain, shallow DOF, cinematic grading"
```

### CD V3 Rules

**Always:**
- Natural flowing descriptive language (not bullet points)
- 3–6 variants per row — each a genuinely different angle/composition/subject
- Every shot needs depth: foreground / midground / background
- Location always called by its full established name
- All prompts in individual code blocks

**Never:**
- No Midjourney flags (`--ar`, `--v`, `--style`)
- No technical lighting language or colour temperature
- No flat frontal symmetrical compositions
- No warm tone descriptions — neutral tones only
- Never invent character details not in the Character Bible
- Characters never look into the lens

### Shot variety — required mix per batch

- Single character isolation shots
- Insert shots (hands, objects, props)
- Environment shots (location only, no characters)
- Reaction shots (one character responding to off-screen action)
- Detail shots (fabric, skin, eyes, footwear, props)

---

## CHARACTER BIBLE FORMAT

File: `data/character_bible.json`

```json
[
  {
    "name": "CHARACTER NAME",
    "aliases": ["CHARACTER NAME", "SHORT ALIAS"],
    "description": "Who: ...\nAge: ...\nTraits: ...\nCostumes: ...",
    "reference_images": [
      "https://cdn.midjourney.com/..."
    ]
  }
]
```

**Important:** Before submitting to PocketFM, convert all reference image URLs to PocketFM GCS URLs via the upload flow above. Store the GCS URLs in `character_bible.json` so they only need to be uploaded once.

**Character name matching:** Use exact alias matching, not substring matching. E.g. "YOUNG NOAH" and "NOAH" are different characters — never mix their reference images.

---

## LOCATION BIBLE FORMAT

File: `data/location_bible.json`

```json
[
  {
    "name": "LOCATION NAME",
    "aliases": ["LOCATION NAME", "ALTERNATE NAME"],
    "description": "Visual description for prompt generation",
    "reference_images": []
  }
]
```

Location reference images go in `image_urls` alongside character refs (up to the 10-image limit total).

---

## KNOWN ISSUES & GOTCHAS

### PocketFM API

| Issue | Symptom | Fix |
|-------|---------|-----|
| Wrong field name | Images generate without references | `image_urls` not `reference_images` |
| External CDN URLs | Silently ignored, no error | Upload via sign endpoint, use `public_url` |
| Lowercase resolution | 400 error | Must be `"2K"` not `"2k"` |
| Wrong poll field | undefined image URL | `file_url` not `output_url` |
| Child characters together | Task `status: "failed"` | Gemini content safety — some character combinations (young children together) consistently fail. No workaround found. |

### Browser Automation

| Issue | Symptom | Fix |
|-------|---------|-----|
| `window.fetch` override misses calls | Server Action calls go through unintercepted | Next.js Server Actions capture fetch at bundle load. Save original first (`savedFetch`), call sign/generate endpoints directly. |
| React file input `onChange` accumulates | Files pile up in UI ("10/10") | Each `onChange` trigger ADDS files, doesn't replace. Don't use UI — call sign endpoint and generate endpoint directly via `savedFetch`. |
| `navigator.clipboard.writeText()` blocked | DOMException | Document must be focused. Use OS-level `pbcopy` (macOS) instead. |
| HTTP POST to localhost blocked | CORS / Private Network Access error | Chrome blocks HTTP POST from HTTPS pages. Use WebSocket (`ws://`) instead. |

---

## TROUBLESHOOTING

| Problem | Fix |
|---------|-----|
| Auth failed (401/403) | Run `python main.py capture-api` |
| Prompt integrity check failed | Run `python main.py reset PROMPT_GEN` |
| Rate limited | Reduce `max_concurrent_images` in config |
| Task status `failed` | Check content safety — try rephrasing prompt |
| Google credentials not found | Check `credentials.json` path |

---

## FOR AI MODELS READING THIS

1. Before first run: ensure `credentials.json` exists, Ollama is running, `capture-api` has been run
2. To start: `python main.py run`
3. If it fails: `python main.py status` → read the error → fix → `python main.py run` (auto-resumes)
4. **Never manually edit `data/prompts/`** — breaks SHA-256 integrity
5. **For PocketFM API:** Call directly from browser console on `genai-tools.pocketfm.ai` tab — cookies always live there
6. **Reference images field:** `image_urls` (NOT `reference_images`)
7. **Reference image URLs:** Must be PocketFM GCS `uploads/` URLs — upload via sign endpoint first
8. **Polling field:** `file_url` (NOT `output_url`)
9. **Resolution:** `"2K"` uppercase only
10. **Data transfer browser→Python:** Use WebSocket — HTTP POST to localhost is blocked from HTTPS pages
11. **Large script injection:** Python serves via WebSocket, browser evals — no size limit on input
12. **Per-prompt refs:** Only include refs for characters in THAT specific prompt's anchor declaration
