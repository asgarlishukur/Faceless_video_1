"""Thin Claude API wrapper: streaming, prompt caching, refusal fallback, cost recording, JSON extraction."""
from __future__ import annotations

import json
import os
import re

from .costs import CostLedger


class LLMError(RuntimeError):
    pass


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def ask_json(system: str, user: str, *, model: str, effort: str = "high", ledger: CostLedger | None = None, purpose: str = "",
             max_tokens: int = 64000, est_usd: float = 0.5):
    """One Claude call that must return a single JSON value. System prompt is cached (it is stable across episodes)."""
    import anthropic

    if ledger:
        ledger.check(est_usd, f"LLM {purpose}")
    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=model,
        max_tokens=max_tokens,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": effort},
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user}],
    ) as stream:
        msg = stream.get_final_message()
    if ledger:
        u = msg.usage
        ledger.record_llm(model, u.input_tokens + (u.cache_creation_input_tokens or 0), u.output_tokens, purpose,
                          cached_input_tokens=u.cache_read_input_tokens or 0)
    if msg.stop_reason == "refusal":
        raise LLMError(f"refused ({purpose}): {getattr(msg, 'stop_details', None)}")
    if msg.stop_reason == "max_tokens":
        raise LLMError(f"output truncated ({purpose})")
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return extract_json(text)


def extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    if start < 0:
        raise LLMError("no JSON in response")
    return json.loads(text[start:text.rfind("}" if text[start] == "{" else "]") + 1])
