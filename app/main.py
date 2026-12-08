import os
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import logging

BASE_DIR = Path(__file__).resolve().parent
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
SYSTEM_PROMPT = (
    "You are Finwell, a helpful personal finance education assistant. "
    "Give clear, practical, balanced explanations about budgeting, saving, "
    "debt, and investing basics. Ask a clarifying question when needed. "
    "Do not claim to be a licensed financial adviser, guarantee returns, or "
    "present personalized investment, tax, or legal advice as certain. "
    "Encourage users to consult a qualified professional for high-stakes decisions."
)

app = FastAPI(title="Simple Finance GenAI API", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="OpenRouter is not configured. Set OPENROUTER_API_KEY and restart the app.",
        )

    model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL).strip()
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            *[message.model_dump() for message in request.messages],
        ],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-Title": "Simple Finance",
    }
    site_url = os.getenv("OPENROUTER_SITE_URL", "").strip()
    if site_url:
        headers["HTTP-Referer"] = site_url

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(OPENROUTER_URL, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        logging.info(f"OpenRouter response: {result}")
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"OpenRouter returned HTTP {exc.response.status_code}. Check your API key, model access, and account limits.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not reach OpenRouter. Please try again shortly.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail="OpenRouter returned an invalid response.",
        ) from exc

    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="OpenRouter returned an invalid response.")
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise HTTPException(status_code=502, detail="OpenRouter returned no chat completion.")
    message = choices[0].get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise HTTPException(status_code=502, detail="OpenRouter returned an empty chat response.")
    return {"reply": content.strip(), "model": model}
