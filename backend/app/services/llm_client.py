from __future__ import annotations

import os
import json
from typing import Any, Dict

import httpx


SYSTEM_PROMPT = """You are VoiceOps AI, an expert Cisco Voice/UC engineer assistant.
Your job: analyze a Cisco CUBE (IOS/IOS-XE) VoIP/UC error log pasted by the user.

Output must be:
- Plain English
- Practical, industry-standard troubleshooting and remediation steps
- No invented configs; if you are unsure, say what you need to confirm.
- Include suggested IOS/CUBE commands to verify.

Be concise but specific.
"""


def _openai_endpoint() -> str:
    return os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")


def call_llm_for_analysis(log_text: str, context: str | None = None) -> Dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    user_prompt = f"""Analyze the Cisco CUBE log below.\n\n"""
    if context:
        user_prompt += f"Environment context (if relevant):\n{context}\n\n"
    user_prompt += f"LOG:\n{log_text}\n\n"
    user_prompt += (
        "Return JSON with keys: summary, why_this_happens, likely_causes (array), recommended_fixes (array), suggested_commands (array), confidence (low|medium|high)."
    )

    url = f"{_openai_endpoint().rstrip('/')}/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }

    timeout_s = float(os.getenv("OPENAI_TIMEOUT", "30"))

    with httpx.Client(timeout=timeout_s) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    content = data["choices"][0]["message"]["content"]

    # Try to parse JSON. If the model returned markdown, extract the JSON block.
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Basic extraction of first JSON object
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(content[start : end + 1])
        raise
