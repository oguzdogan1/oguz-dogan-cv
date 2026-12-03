# Oğuz Doğan — Personal CV & AI Assistant

A minimalist, responsive personal CV website with an integrated Gemini-powered AI chatbot, built with FastAPI and deployed on Render's free tier.

## Stack

- **Backend:** Python 3, FastAPI, Uvicorn, `httpx`
- **Frontend:** Semantic HTML5, CSS3, Vanilla JavaScript (served directly by FastAPI)
- **AI:** Google Gemini REST API (`gemini-3.5-flash-lite`) grounded strictly on verified CV data
- **Deployment:** Render Free Web Service (`render.yaml`)

## Endpoints

- `GET /` — Personal CV website and interactive chatbot UI
- `GET /api/health` — Health check endpoint
- `GET /api/cv` — Structured CV JSON
- `POST /api/chat` — Chatbot endpoint accepting `{ "message": "...", "history": [...] }`

## Local Setup

```bash
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

Set `GEMINI_API_KEY` in a local `.env` file (never committed to source control) or in your hosting provider's environment variables.
