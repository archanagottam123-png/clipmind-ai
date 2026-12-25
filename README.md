# ClipMind AI

ClipMind AI is an independent, local-first AI video editing application. Users upload footage, review an AI-assisted editing strategy, approve an edit decision list (EDL), render an export, and inspect quality checks.

## Development

### Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

FFmpeg and ffprobe must be on `PATH`. You can install them on Windows with `winget install --id Gyan.FFmpeg -e`.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

FFmpeg and ffprobe must be available on PATH. The API remains usable without an LLM key for deterministic analysis and rendering.
