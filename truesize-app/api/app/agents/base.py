"""Shared by all GPT agents: the mode switch and one small OpenAI call (docs/02, section 5.1).

Uses httpx directly so the backend needs no extra package. Nothing here runs in mock mode.
"""
import base64
import io
import json
from dataclasses import dataclass, field

import httpx
from PIL import Image

from .. import config


def live() -> bool:
    return config.AGENT_MODE == "live" and bool(config.OPENAI_API_KEY)


class AgentError(Exception):
    """GPT could not be reached or gave an unusable answer. Callers fall back to their code rules."""


@dataclass
class ToolCall:
    name: str
    args: dict
    tokens: int = 0
    raw: dict = field(default_factory=dict)


def image_part(im: Image.Image, longest=768, detail="low") -> dict:
    """An image for the chat API: downsized, JPEG, low detail by default to keep the cost small."""
    im = im.convert("RGB")
    im.thumbnail((longest, longest))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=80)
    data = base64.b64encode(b.getvalue()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}", "detail": detail}}


def call_tool(system: str, content: list[dict], tools: list[dict], model: str | None = None) -> ToolCall:
    """One chat completion in which the model must call exactly one of `tools`."""
    body = {
        "model": model or config.OPENAI_MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
        "tools": [{"type": "function", "function": t} for t in tools],
        "tool_choice": "required",
        "parallel_tool_calls": False,
    }
    try:
        r = httpx.post(f"{config.OPENAI_BASE_URL}/chat/completions", json=body,
                       headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
                       timeout=config.OPENAI_TIMEOUT_SECONDS)
    except httpx.HTTPError as e:
        raise AgentError(f"OpenAI could not be reached ({type(e).__name__})")
    if r.status_code != 200:
        try:
            why = r.json()["error"]["message"]
        except Exception:
            why = r.text[:200]
        raise AgentError(f"OpenAI answered {r.status_code}: {why}")
    try:
        data = r.json()
        call = data["choices"][0]["message"]["tool_calls"][0]["function"]
        args = json.loads(call["arguments"] or "{}")
        assert isinstance(args, dict)
        return ToolCall(call["name"], args, int((data.get("usage") or {}).get("total_tokens") or 0))
    except Exception:
        raise AgentError("OpenAI's answer did not contain a usable tool call")
