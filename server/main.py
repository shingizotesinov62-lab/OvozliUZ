import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Ovozli UZ API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    language: str = Field(default="auto", max_length=20)

@app.get("/")
def root():
    return {"app": "Ovozli UZ", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.getenv("OPENAI_API_KEY"))}

@app.post("/chat")
def chat(body: ChatRequest):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="AI hali sozlanmagan. Server egasi OPENAI_API_KEY ni Render Environment bo‘limiga qo‘shishi kerak."
        )

    instructions = (
        "You are Ovozli UZ, a friendly and helpful voice assistant. "
        "Reply in the same language as the user's message. "
        "Be concise, accurate, and clearly say when you are unsure. "
        "For current information, use web search."
    )
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "instructions": instructions,
        "input": body.message,
        "tools": [{"type": "web_search"}],
    }
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise HTTPException(status_code=502, detail=f"AI provider error: {detail}")
    except Exception:
        raise HTTPException(status_code=502, detail="AI xizmatiga ulanib bo‘lmadi.")

    answer = result.get("output_text", "")
    if not answer:
        raise HTTPException(status_code=502, detail="AI javobi bo‘sh qaytdi.")
    return {"answer": answer}
