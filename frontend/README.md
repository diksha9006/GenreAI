# GenreAI Frontend

React + TypeScript + Vite + Tailwind CSS website for **GenreAI**, which talks to the FastAPI backend in `../backend`.
It uploads audio or video, shows the backend's real prediction (predicted genre, confidence, top three, probability
chart) and keeps a per-tab session history. It never invents predictions: if a model is not trained, the app says so.

## 1. Required software

| Tool | Version |
| --- | --- |
| Node.js | **20.19 or newer** (22 LTS recommended). Vite 7 does not run on older versions. |
| npm | 10 or newer (ships with Node) |
| Python | for the backend, see `../backend/requirements.txt` |
| FFmpeg | optional, used by the backend as a fallback decoder |

Check with `node -v` and `npm -v`.

## 2. Install the frontend dependencies

```powershell
cd frontend
npm install
```

## 3. Configure `.env`

```powershell
copy .env.example .env      # macOS/Linux: cp .env.example .env
```

`.env` contains one setting:

```
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Vite reads this when it starts (restart `npm run dev` after editing it) and **bakes it into production builds**.

## 4. Run everything locally (two terminals)

**Terminal 1 — backend**

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

**Terminal 2 — frontend**

```powershell
cd frontend
npm install
npm run dev
```

The frontend is configured to run at **http://localhost:5173** (`vite.config.ts` sets `strictPort`, so if the port is
busy Vite stops with an error instead of silently choosing another one). Always confirm the address printed in
Vite's output.

No dev proxy is needed: the backend's default `CORS_ORIGINS` already allows `http://localhost:5173` and
`http://127.0.0.1:5173`.

## 5. Test and build

```powershell
npm test            # Vitest + React Testing Library (single run)
npm run test:watch  # re-run on change
npm run typecheck   # TypeScript only
npm run build       # type-check, then production build into dist/
npm run preview     # serve dist/ locally on http://localhost:4173
```

There is no ESLint setup, so there is no `npm run lint`; `npm run typecheck` is the static check.

`npm run preview` uses port 4173, which is **not** in the backend's default CORS list. Add it to `CORS_ORIGINS` in
`backend/.env` (see below) if you want to try the production build against your local backend.

## 6. Backend API used

Confirmed from the backend source (`backend/app/routes/*.py`, `schemas.py`, `errors.py`):

| Method | Path | Used for |
| --- | --- | --- |
| GET | `/api/health` | backend status, per-model readiness, upload limit (`max_upload_mb`) |
| GET | `/api/music/genres`, `/api/video/genres` | available in `src/services/api.ts` (`getGenres`) |
| POST | `/api/music/predict` | audio upload (multipart field **`file`**; WAV, MP3, FLAC) |
| POST | `/api/video/predict` | video upload (multipart field **`file`**; MP4, MOV, AVI, WebM) |

Probabilities and `confidence` are **fractions between 0 and 1**. The UI converts them to percentages only for
display. All errors look like `{"error": {"code", "message", "hint"}}`; `src/services/api.ts` maps them to messages:

| Situation | Backend | What the user sees |
| --- | --- | --- |
| Backend not running / CORS blocked | (network error) | "Cannot reach the backend" with the address and CORS advice |
| Empty file | 400 `empty_file` | backend message |
| File too large | 413 `file_too_large` | "File too large" |
| Wrong type | 415 `unsupported_file_type` | "Unsupported file type" with accepted formats |
| Corrupt / too short / too long | 422 `invalid_media`, `processing_limit_exceeded` | "The file could not be analyzed" |
| Malformed request | 422 `invalid_request` | "Request rejected" |
| Model not trained | 503 `model_not_ready` (or 500 `model_load_failed`) | the missing-model message plus training steps |
| FFmpeg missing | 503 `ffmpeg_unavailable` | "Server problem" with the backend's explanation |
| Unrecognised 2xx body | n/a | "Unexpected response" |

Only the audio/video formats above are accepted by the backend. Music clips must be at least 3 seconds long.

## 7. Troubleshooting connection errors

- **"Cannot reach the backend" / "Backend not reachable"**
  1. Is Terminal 1 running? Open http://127.0.0.1:8000/api/health in the browser. You should see JSON.
  2. Does `VITE_API_BASE_URL` in `.env` match the backend address? Restart `npm run dev` after changing it.
  3. Is the page's address allowed by the backend? Look at the browser console: a CORS error means the origin is not
     in `CORS_ORIGINS`. Set it in `backend/.env`, for example
     `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`, then restart `uvicorn`.
- **Vite says port 5173 is already in use.** Close the other dev server. Do not switch ports without also adding the
  new origin to `CORS_ORIGINS`.
- **Upload rejected as too large.** The limit is `MAX_UPLOAD_MB` in `backend/.env` (default 100). The page reads the
  live limit from `/api/health`.
- **`npm install` fails.** Check the Node version (`node -v` must be 20.19+) and your internet connection.

## 8. Missing-model instructions

The Music and Video pages read `/api/health` and show whether each model is trained. If not, Analyze is disabled and
the page shows what to do. The backend only treats a model as ready when all of its artifact files exist in
`backend/models/`.

**Music** (GTZAN, 10 genres): download GTZAN yourself (see `../datasets/README.md`) into `datasets/gtzan`, then

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.train_music_model --dataset-dir ..\datasets\gtzan
```

**Video**: assemble `datasets/video/<category>/*.mp4` with at least 2 categories and at least 10 videos each (30+
recommended), then

```powershell
python -m scripts.train_video_model --dataset-dir ..\datasets\video --download-backbone
```

The video model classifies **sampled frames only**. It does not model motion, timing or audio, so it is not true
video-action recognition, and it can only name the categories you trained it on.

After training, click **Re-check** on the page. No backend restart is needed.

## 9. Cloud deployment limitations

- `127.0.0.1` always means "the computer running the browser". A frontend hosted in the cloud **cannot** reach a
  backend running on your own PC at `http://127.0.0.1:8000`. The same applies to anyone else opening your hosted site.
- To deploy, the backend must be reachable on the internet too (with TensorFlow, FFmpeg and the trained files from
  `backend/models/`, which are not stored in Git). Then:
  1. Build the frontend with `VITE_API_BASE_URL=https://your-backend.example.com npm run build` (Vite bakes the
     value in, so rebuild when it changes).
  2. Add the frontend's exact origin to the backend's `CORS_ORIGINS`.
  3. Serve both over HTTPS. Browsers block an HTTPS page from calling an `http://` API (mixed content).
- Because routing is client-side, a static host must serve `index.html` for unknown paths (a "single-page app"
  fallback), otherwise refreshing `/music` returns 404.
- A temporary tunnel (for example ngrok) can expose your local backend for a demo, but it needs the same CORS and HTTPS
  setup and should not be left open.

## 10. Project layout

```
frontend/
  index.html, vite.config.ts, tsconfig.json, package.json, .env.example
  public/favicon.svg
  src/
    main.tsx, App.tsx, index.css
    types/index.ts              API types copied from backend/app/schemas.py
    services/api.ts             the only file that calls the backend
    services/history.ts         session history (sessionStorage)
    hooks/                      useAnalysis, useHealth, usePageTitle
    utils/                      format, validation, messages
    components/                 Navbar, Footer, UploadZone, PredictionCard, ProbabilityChart,
                                LoadingState, ErrorMessage, ModelStatusBanner, AnalysisWorkbench
    pages/                      Home, MusicAnalysis, VideoAnalysis, History, HowItWorks
    test/                       Vitest setup and test fixtures
```

Files named `*.test.ts(x)` sit next to the code they test. Test fixtures in `src/test/fixtures.ts` are used only by
tests and are never imported by the app.
