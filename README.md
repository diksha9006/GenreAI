# GenreAI — AI-Powered Music and Video Genre Classification

```
GenreAI/
  backend/    FastAPI + TensorFlow inference API (unchanged from the checkpoint project)
  frontend/   React + TypeScript + Vite website  -> see frontend/README.md
  datasets/   put GTZAN / your video folders here (see datasets/README.md)
```

Quick start (two terminals):

```powershell
# Terminal 1 — backend
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload

# Terminal 2 — frontend
cd frontend
npm install
copy .env.example .env
npm run dev
```

## Developer

**Diksha Waghmare**

Then open the address Vite prints (normally http://localhost:5173).

Predictions are only available once the models are trained. Until then the website shows a clear "model not trained"
message and instructions. Details, troubleshooting and deployment notes are in [`frontend/README.md`](frontend/README.md).
