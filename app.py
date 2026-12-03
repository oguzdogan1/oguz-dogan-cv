"""FastAPI backend serving the CV website and Gemini-powered CV chatbot."""

import os
from pathlib import Path
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from cv_data import CV_PROFILE, SYSTEM_PROMPT

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODELS = [
    DEFAULT_MODEL,
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
]

app = FastAPI(title="Oğuz Doğan — CV & AI Assistant", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=1500)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=800)
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)


class ChatResponse(BaseModel):
    reply: str
    model: str


def _build_gemini_payload(req: ChatRequest) -> dict:
    contents = []
    for turn in req.history[-8:]:
        contents.append(
            {
                "role": "user" if turn.role == "user" else "model",
                "parts": [{"text": turn.content.strip()}],
            }
        )
    contents.append({"role": "user", "parts": [{"text": req.message.strip()}]})

    return {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 512,
        },
    }


def _extract_reply(data: dict) -> str:
    candidates = data.get("candidates") or []
    if not candidates:
        raise ValueError("No response candidates returned by Gemini API.")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise ValueError("Empty response text returned by Gemini API.")
    return text


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
    }


@app.get("/api/cv")
async def get_cv() -> dict:
    return CV_PROFILE


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="AI assistant is not configured on the server.",
        )

    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    payload = _build_gemini_payload(req)
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    seen_models: list[str] = []
    last_status = 502

    async with httpx.AsyncClient(timeout=20.0) as client:
        for model in FALLBACK_MODELS:
            if model in seen_models:
                continue
            seen_models.append(model)
            url = f"{GEMINI_API_BASE}/{model}:generateContent"
            try:
                resp = await client.post(url, json=payload, headers=headers)
            except httpx.RequestError:
                last_status = 504
                continue

            if resp.status_code == 200:
                try:
                    reply = _extract_reply(resp.json())
                    return ChatResponse(reply=reply, model=model)
                except ValueError:
                    last_status = 502
                    continue

            last_status = resp.status_code
            if resp.status_code in (404, 429, 500, 502, 503):
                continue
            break

    if last_status == 429:
        raise HTTPException(
            status_code=429,
            detail="The AI assistant is temporarily rate-limited. Please try again shortly.",
        )
    raise HTTPException(
        status_code=502,
        detail="Unable to generate a response right now. Please try again in a moment.",
    )
