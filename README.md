
# VeriDoc

Evidence-grounded intelligent invoice processing platform.

## Technology Stack

- Frontend: React, Vite, Tailwind CSS
- Backend: FastAPI, Python
- PDF Processing: PyMuPDF
- OCR: Tesseract
- LLM: Google Gemini
- Validation: Pydantic and deterministic business rules
- Database: PostgreSQL / Supabase
- Testing: Pytest and Vitest
- Deployment: Vercel and Render

## Project Structure

- backend/: API and document processing
- frontend/: React application
- docs/: Architecture and technical documentation

## Backend Setup

```bash
cd backend
uv sync --group dev
uv run uvicorn app.main:app --reload
```

## Backend Tests

```bash
cd backend
uv run pytest -v
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Frontend Tests

```bash
cd frontend
npm run test
npm run build
```
