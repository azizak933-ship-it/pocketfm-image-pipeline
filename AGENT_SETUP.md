# Agent Setup Guide — PocketFM Image Pipeline

> **For AI agents:** Read this file first. Follow every step in order. Do not skip ahead.

---

## Step 0 — Read the full PLAYBOOK

Before anything else, read `PLAYBOOK.md` in this repo. It contains all confirmed API behaviour, critical gotchas, and patterns discovered through real production testing. Many things about the PocketFM API are not obvious — the PLAYBOOK will prevent you from making silent mistakes that produce wrong results with no error messages.

---

## Step 1 — Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

---

## Step 2 — Get Google credentials from the user

Ask the user:

> "Please place your Google Cloud service account JSON key file at `credentials.json` in the project root. If you don't have one yet, here's how to create it:
> 1. Go to https://console.cloud.google.com/
> 2. Enable **Google Sheets API** and **Google Drive API**
> 3. IAM & Admin → Service Accounts → Create Service Account → download JSON key
> 4. Share your Google Sheet with the service account email shown in the JSON file"

Wait until `credentials.json` exists before continuing.

---

## Step 3 — Configure the project

```bash
cp data/config.example.json data/config.json
```

Ask the user for:
- Google Sheet URL
- Which tab name (e.g. "Sheet1")
- Which column has the subtitle/input text
- Which column to write image URLs to
- Aspect ratio (1:1, 16:9, 9:16, etc.)
- How many prompts per row (3–6)

Fill in `data/config.json` with these values.

---

## Step 4 — Set up character bible

```bash
cp data/character_bible.example.json data/character_bible.json
```

Ask the user for each character:
- Name and aliases (what names appear in the script/sheet)
- Physical description (age, build, hair, skin, distinctive features, costume)
- Reference image URLs (Midjourney, or any other source)

Fill in `data/character_bible.json`.

**Important:** The reference image URLs you collect here are source URLs — you will convert them to PocketFM GCS URLs in Step 6. Store the source URLs now; you will replace them with GCS URLs after upload.

---

## Step 5 — Set up location bible

```bash
cp data/location_bible.example.json data/location_bible.json
```

Ask the user for each location that appears in the project:
- Location name and all aliases used in the sheet
- Visual description (lighting, surfaces, atmosphere, colour tone)
- Reference image URLs (optional but recommended for consistency)

Fill in `data/location_bible.json`.

---

## Step 6 — Capture PocketFM API auth

```bash
python main.py capture-api
```

Tell the user:

> "This will open a Chrome browser. Please:
> 1. Log in to PocketFM if prompted
> 2. Navigate to the Playground tab
> 3. Select your model (e.g. Gemini 3 Pro) and aspect ratio
> 4. Type any test prompt and click Generate
> 5. Come back here and press Enter once the image starts generating"

This saves auth tokens to `data/api_capture.json`. **These tokens expire — re-run this step if you get 401/403 errors later.**

---

## Step 7 — Upload reference images to PocketFM GCS

PocketFM only accepts images hosted in its own GCS bucket. You must upload all reference images (characters + locations) before they can be used.

Run this from the browser console while on the `https://genai-tools.pocketfm.ai/playground` tab:

```javascript
async function uploadRefToGCS(imageUrl) {
  const sign = await fetch('https://gen-axis.pocketfm.com/api/playground/upload/sign/', {
    method: 'POST', credentials: 'include',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({file_type: 'image/png', extension: 'png'})
  }).then(r => r.json());

  const blob = await fetch(imageUrl).then(r => r.blob());
  await fetch(sign.upload_url, {method: 'PUT', headers: {'Content-Type': 'image/png'}, body: blob});

  return sign.public_url;
}

// Example — upload one image and get back the GCS URL
const gcsUrl = await uploadRefToGCS('https://cdn.midjourney.com/YOUR_IMAGE_URL');
console.log(gcsUrl);
// → "https://storage.googleapis.com/prod-pocketfm-generative-ai/playground/uploads/UUID.png"
```

For each character and location, upload all reference images and collect the returned `public_url` values. Then update `data/character_bible.json` and `data/location_bible.json` — replace the source URLs with the GCS `uploads/` URLs.

**These GCS URLs are permanent — only upload once.**

---

## Step 8 — Generate prompts

Use the Continuity Director V3 (CD V3) formula for drama/narrative projects. See `PLAYBOOK.md` → CD V3 section for the full 7-element structure.

**Recommended:** Use a Claude.ai Project with the CD V3 system prompt loaded. Send it batches of 8–10 rows at a time in this format:

```
Generate exactly 3 prompts per row. Reply ONLY with code blocks. Label each section ROW 20, ROW 21, etc.

CHARACTER REFERENCES:
- CHARACTER NAME: [physical description]
...

LOCATION REFERENCES:
- LOCATION NAME: [visual description]
...

ROW 20 — "subtitle text" — CHARACTER — LOCATION
ROW 21 — "subtitle text" — CHARACTER — LOCATION
...
```

Save the extracted prompts to `data/prompts/row_N.json` using the pipeline's format, or use the pipeline's PROMPT_GEN stage directly.

---

## Step 9 — Run the pipeline

```bash
python main.py run
```

This runs all stages in order: READ → PROMPT_GEN → STORE → IMAGE_GEN → WRITE_BACK.

The pipeline checkpoints after every row. If it crashes at any point, just run `python main.py run` again — it resumes exactly where it stopped.

**Monitor progress:**
```bash
python main.py status
```

**If image generation fails with 401/403:**
```bash
python main.py capture-api   # re-capture auth tokens
python main.py run           # resume
```

---

## Step 10 — Verify results

After the pipeline completes, check the Google Sheet — image URLs should be written to the configured output column.

If some rows failed:
```bash
python main.py status        # see which rows failed
python main.py reset IMAGE_GEN   # retry image generation for failed rows
python main.py run
```

---

## Monitoring dashboard (optional)

```bash
python main.py dashboard
```

Opens a real-time monitoring dashboard at `http://localhost:8420` showing pipeline stage, per-row status, and a live event feed.

---

## Key rules to never forget

1. **`image_urls`** — not `reference_images`. PocketFM silently ignores `reference_images`.
2. **GCS `uploads/` URLs only** in `image_urls` — external CDN URLs are silently ignored.
3. **`"2K"`** uppercase — lowercase `"2k"` returns a 400 error.
4. **`file_url`** — not `output_url` when polling task status.
5. **Per-prompt refs** — only include reference images for characters that appear in that specific prompt.
6. **HTTP POST to localhost is blocked** from HTTPS browser tabs — use WebSocket (`ws://`) for browser↔Python data transfer.

All of these were confirmed through real production failures. Details in `PLAYBOOK.md`.
