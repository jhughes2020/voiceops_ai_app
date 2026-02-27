# VoiceOps AI - Cisco CUBE Log Analyzer (Backend + UI)

This repo contains a **real Python backend** (FastAPI) and a **configurable frontend UI** for pasting Cisco CUBE logs and receiving:
- Plain-English explanation of why the error is happening
- Likely causes
- Industry-standard remediation approaches
- Suggested Cisco IOS/CUBE commands to confirm and fix

The app works in **two modes**:
1) **Heuristics mode (default):** No API keys needed. It matches common CUBE error signatures and returns safe guidance.
2) **LLM mode (optional):** Set `OPENAI_API_KEY` to get deeper, better explanations. If the LLM fails, it automatically falls back to heuristics.

## Quickstart (local)

### 1) Install backend deps

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Run the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3) Open the UI

With the backend running, open:
- http://localhost:8000/

(Frontend is served from the backend.)

## Enable LLM mode (optional)

Create a `.env` file in `backend/` (or set env vars in your shell):

```bash
export OPENAI_API_KEY="YOUR_KEY"
export OPENAI_MODEL="gpt-4o-mini"  # optional
export OPENAI_BASE_URL="https://api.openai.com/v1"  # optional
```

Then run the server again.

## API

### POST `/api/analyze/cube-log`

Body:
```json
{
  "log_text": "...",
  "context": "optional"
}
```

Returns:
```json
{
  "summary": "...",
  "why_this_happens": "...",
  "likely_causes": ["..."],
  "recommended_fixes": ["..."],
  "suggested_commands": ["..."],
  "confidence": "low|medium|high",
  "used_llm": true
}
```

## Notes
- This MVP is designed to be safe and practical: it recommends verification commands and encourages change-control.
- Next expansion: add file upload, parse `debug ccsip` and `ccapi` blocks, add knowledge base (RAG) over your own runbooks.
# voiceops_ai_app
# voiceops_ai_app
