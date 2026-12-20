import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

app = FastAPI(title="Ovozli UZ API", version="0.3.0")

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


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse("""<!doctype html>
<html lang="uz"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ovozli UZ — sinov</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0b1220;color:#eef3ff;font:16px system-ui;min-height:100vh;display:grid;place-items:center;padding:18px}
main{width:min(100%,520px);background:#151f33;border:1px solid #2b3a57;border-radius:22px;padding:22px}
h1{margin:0 0 5px;font-size:26px}p{color:#aab9d3;margin:0 0 20px}
#log{min-height:220px;max-height:48vh;overflow:auto;background:#0d1729;border-radius:14px;padding:14px;margin:14px 0;white-space:pre-wrap}
input{width:100%;padding:14px;border-radius:12px;border:1px solid #405273;background:#0d1729;color:white;font:inherit}
button{border:0;border-radius:12px;padding:13px 16px;background:#7c9cff;color:#071124;font-weight:700;font:inherit}
.actions{display:flex;gap:9px;margin-top:10px}.actions button{flex:1}
small{display:block;color:#9aabc8;margin-top:12px}
</style>
<main><h1>◉ Ovozli UZ</h1><p>Gemini serveriga ulanish sinovi</p>
<div id="log">Salom! Menga savol yozib yubor.</div>
<input id="msg" maxlength="8000" placeholder="Masalan: O‘zbekiston poytaxti qaysi?">
<div class="actions"><button id="send">Yuborish</button><button id="speak">Ovozli o‘qish: ON</button></div>
<small id="status">Server tayyor bo‘lishi kutilmoqda…</small></main>
<script>
const log=document.getElementById('log'),msg=document.getElementById('msg'),status=document.getElementById('status'),send=document.getElementById('send'),speak=document.getElementById('speak');
let voiceOn=true,busy=false;
fetch('/health').then(r=>r.json()).then(d=>status.textContent=d.ai_configured?'Server tayyor. Gemini kaliti topildi.':'Serverda API kaliti topilmadi.').catch(()=>status.textContent='Serverga ulanib bo‘lmadi.');
function add(who,text){log.textContent+=(log.textContent?'\\n\\n':'')+who+': '+text;log.scrollTop=log.scrollHeight}
async function ask(){const q=msg.value.trim();if(!q||busy)return;busy=true;send.disabled=true;add('Siz',q);msg.value='';status.textContent='Javob tayyorlanmoqda…';
try{const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q,language:'auto'})});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Xatolik');add('Ovozli UZ',d.answer);if(voiceOn&&'speechSynthesis'in window){speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(d.answer);u.lang='uz-UZ';speechSynthesis.speak(u)}status.textContent='Tayyor.'}
catch(e){add('Xatolik',e.message);status.textContent='So‘rov bajarilmadi.'}
finally{busy=false;send.disabled=false;msg.focus()}}
send.addEventListener('click',ask);msg.addEventListener('keydown',e=>{if(e.key==='Enter')ask()});speak.addEventListener('click',()=>{voiceOn=!voiceOn;speak.textContent='Ovozli o‘qish: '+(voiceOn?'ON':'OFF');if(!voiceOn&&'speechSynthesis'in window)speechSynthesis.cancel()});
</script></html>""")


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
            detail="Gemini API kaliti hali sozlanmagan. Render Environment bo‘limida GEMINI_API_KEY ni sozlang.",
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
