import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

app = FastAPI(title="Ovozli UZ API", version="0.2.0")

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
    return {"app": "Ovozli UZ", "status": "running", "provider": "Gemini"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ai_configured": bool(os.getenv("GEMINI_API_KEY")),
        "provider": "Gemini",
    }


@app.post("/chat")
def chat(body: ChatRequest):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Gemini API kaliti hali sozlanmagan. Uni Render Environment bo‘limiga GEMINI_API_KEY nomi bilan qo‘shish kerak.",
        )

    language_hint = ""
    if body.language and body.language.lower() not in ("auto", "same", "default"):
        language_hint = f" Reply in this language: {body.language}."

    instructions = (
        "You are Ovozli UZ, a friendly and helpful voice assistant. "
        "Reply in the same language as the user's message unless the user requests another language. "
        "Be concise, accurate, and easy to understand when read aloud. "
        "If you are unsure, say so. Do not invent facts."
        + language_hint
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            contents=body.message,
            config=types.GenerateContentConfig(
                system_instruction=instructions,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                temperature=0.5,
                max_output_tokens=700,
            ),
        )
        answer = (response.text or "").strip()
    except Exception as exc:
        # Do not expose credentials or full provider internals to the app.
        message = str(exc).lower()
        if "quota" in message or "resource_exhausted" in message or "429" in message:
            raise HTTPException(
                status_code=429,
                detail="Bepul Gemini so‘rov limiti vaqtincha tugadi. Keyinroq qayta urinib ko‘ring.",
            )
        raise HTTPException(
            status_code=502,
            detail="Gemini xizmatiga ulanishda xatolik yuz berdi. Server sozlamalarini tekshiring.",
        )

    if not answer:
        raise HTTPException(status_code=502, detail="AI javobi bo‘sh qaytdi.")
    return {"answer": answer, "provider": "Gemini"}
