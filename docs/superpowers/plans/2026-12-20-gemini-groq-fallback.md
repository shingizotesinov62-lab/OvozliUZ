# Gemini + Groq Fallback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Keep the Ovozli UZ `POST /chat` API available by trying Gemini first and using Groq only when Gemini is rate-limited or quota-exhausted.

**Architecture:** Preserve the existing FastAPI endpoint and response contract. Add a Groq provider call, classify Gemini quota/rate-limit failures, and fall back only for those failures; report the actual provider in the response and health endpoint without exposing secrets. Add a simple process-wide request limit to reduce accidental exhaustion of provider quotas.

**Tech Stack:** Python, FastAPI, google-genai, Groq Python SDK, pytest.

**Spec:** Approved in the conversation on 2026-12-20: Gemini primary, Groq fallback on exhausted Gemini quota, readable error if both providers fail, and provider identification. API keys remain in Render Environment only.

## Global Constraints

- Keep `GEMINI_API_KEY` and `GROQ_API_KEY` out of source control and responses.
- Keep `POST /chat` request fields `message` and `language`, and response fields `answer` and `provider`.
- Keep existing mobile test page functional.
- Use free-tier access only; do not enable paid billing.
- Groq model is configurable through `GROQ_MODEL`; default to `openai/gpt-oss-20b`, a currently listed Groq model.
- Limit the public `/chat` endpoint to 10 requests per minute per running server process.

## Review Focus

- Gemini quota/rate-limit errors trigger Groq fallback.
- Non-quota Gemini errors do not silently switch providers.
- Missing Groq key after Gemini quota exhaustion returns a clear setup error.
- Groq quota/auth/network failures return a readable error without leaking provider details or secrets.
- Empty provider responses are rejected clearly; `/health` reports key presence only, never key values.
- The process-wide request limit blocks the 11th request within a 60-second window.

---

### Task 1: Add Groq dependency and provider fallback

**Files:**
- Modify: `server/requirements.txt`
- Modify: `server/main.py`

**Interfaces:**
- `POST /chat` continues returning `{"answer": str, "provider": "Gemini" | "Groq"}`.
- `GET /health` returns `status`, `gemini_configured`, `groq_configured`, and `provider_order`.

- [ ] Add the Groq SDK dependency to `server/requirements.txt`.
- [ ] Add a helper `generate_with_groq(message: str, instructions: str) -> str` using `GROQ_API_KEY` and `GROQ_MODEL`.
- [ ] Refactor Gemini generation so only quota/rate-limit errors invoke the Groq helper.
- [ ] If Gemini quota is exhausted and Groq is not configured, return HTTP 503 with a concise Uzbek setup message.
- [ ] If Groq fails, log provider name and exception class only; return a safe Uzbek error that does not expose credentials or raw provider response.
- [ ] Update `/health` and the browser test page to show configured providers and which provider answered.
- [ ] Add process-wide throttling of 10 chat requests per 60 seconds.
- [ ] Verify Python syntax and manually inspect the response contract before committing.

### Task 2: Add automated fallback tests

**Files:**
- Create: `server/tests/conftest.py`
- Create: `server/tests/test_fallback.py`

**Interfaces:**
- Tests call the FastAPI app through its test client and mock provider SDK calls; no live API keys are required.

- [ ] Test Gemini success returns provider `Gemini` and does not call Groq.
- [ ] Test Gemini quota error calls Groq and returns provider `Groq`.
- [ ] Test Gemini quota error with no Groq key returns HTTP 503.
- [ ] Test a non-quota Gemini error does not call Groq.
- [ ] Test Groq failure returns a safe error and does not expose raw exception text.
- [ ] Test `/health` reports key presence without exposing key values.
- [ ] Test empty Groq responses and process-wide rate limiting.
- [ ] Run the tests and confirm all pass.

### Task 3: Deploy and verify

**Files:**
- No additional source files.

- [ ] Commit tested changes to a feature branch; do not change the shared `main` branch without a separate merge approval.
- [ ] After the branch is merged by the user, allow Render auto-deploy and verify `/health`.
- [ ] Verify the service starts and the browser test page still loads.
- [ ] Ask the user to add `GROQ_API_KEY` in Render Environment themselves; never request the key in chat.
- [ ] Once the user adds the key, test a normal chat request and confirm the returned `provider` field.

## Execution rulings

- Ruling: Use `openai/gpt-oss-20b` instead of the original plan's `llama-3.3-70b-versatile` because Groq's official deprecation page says the latter was shut down on 2026-08-16; the GPT-OSS 20B model is currently listed. Cost if wrong: Groq may retire or change the model later; `GROQ_MODEL` remains configurable.
- Ruling: Keep implementation on `gemini-groq-fallback` rather than committing to `main`; this avoids changing the live Render deployment before review. Cost if wrong: deployment waits until the branch is merged.
- Ruling: Add a process-wide 10-requests-per-minute limit because the existing public endpoint could otherwise burn the user's limited provider quota if discovered by others. Cost if wrong: all users of this single server share the same cap; a multi-user deployment should move rate limiting to a shared store and consider per-user authentication.
