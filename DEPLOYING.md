# Deploy PaperTalk on Render

PaperTalk can run as one Docker web service: FastAPI serves the built React app and its `/api` endpoints from the same origin. Render's persistent disk stores uploaded PDFs; job state and generated answers currently live in process memory.

## Before deployment

1. Push this project to a GitHub repository.
2. In Render, create a Blueprint from that repository and apply `render.yaml`.
3. Set `LLM_API_KEY` in the service environment. The current defaults use Google's OpenAI-compatible Gemini endpoint and `gemini-3.5-flash-lite`. Set `LLM_BASE_URL` and `LLM_MODEL` if using a different compatible provider.
4. Wait for the service to build, then open its `onrender.com` URL. `/healthz` should return `{"status":"ok"}`.

## Important launch limits

- The service has no authentication or per-user quota. Anyone who can reach it can submit papers and consume the configured model API quota. Add usage controls before sharing the URL widely.
- Jobs are held in memory. A restart or deploy interrupts active jobs and makes previous job IDs unavailable, even though uploaded PDFs remain on disk.
- Uploads are retained on the persistent disk without automatic expiry. Add a retention policy before inviting broad public use.
- GROBID is optional and not included in this single-service deployment; parsing falls back to PyMuPDF.
- Render's persistent disk requires a paid web service. Review current [Render pricing](https://render.com/pricing) before applying the Blueprint.

## Local development

Run the API from `backend/` with `uvicorn app:app --reload --port 8000`, and run the frontend with `npm run dev` from `frontend/`. The dev frontend defaults to `http://localhost:8000/api`; the production build uses same-origin `/api`.
