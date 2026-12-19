"""Thin Claude API wrapper: streaming, prompt caching, refusal fallback, cost recording, JSON extraction."""
from __future__ import annotations

import json
import os
import re

from .costs import CostLedger


class LLMError(RuntimeError):
    pass


RUN_SPENT = {"usd": 0.0, "calls": 0}  # Claude spend of this process (one GitHub Actions run)


def run_cap_usd() -> float:
    """Hard ceiling on Claude spend per run, whatever the episode/month budgets say (user lost money to a stale run, 2026-12-04)."""
    return float(os.environ.get("STUDIO_RUN_CLAUDE_CAP_USD", "6"))


def disabled() -> bool:
    """Owner 2026-12-19: scripts and scenes are written in the claude.ai chat (subscription), never through the paid API.
    config llm.provider: none switches every Claude API call off, whatever keys the workflow has."""
    from .config import channel

    return str(channel().get("llm", {}).get("provider", "anthropic")).lower() in ("none", "off", "chat", "")


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY")) and not disabled()


def ask_json(system: str, user: str, *, model: str, effort: str = "high", ledger: CostLedger | None = None, purpose: str = "",
             max_tokens: int = 128000, est_usd: float = 0.5, _retry: bool = True):
    """One Claude call that must return a single JSON value. System prompt is cached (it is stable across episodes)."""
    if disabled():
        raise LLMError(f"Claude API is switched off (llm.provider: none); '{purpose}' must be written in the chat")
    import anthropic

    from .costs import BudgetExceeded

    if RUN_SPENT["usd"] + est_usd > run_cap_usd():
        raise BudgetExceeded(f"run Claude cap {run_cap_usd()}$ reached ({RUN_SPENT['usd']:.2f}$ in {RUN_SPENT['calls']} calls this run)")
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
    u = msg.usage
    from .costs import pricing

    p = pricing()["llm"].get(model) or pricing()["llm"]["default"]
    RUN_SPENT["calls"] += 1
    RUN_SPENT["usd"] += ((u.input_tokens + (u.cache_creation_input_tokens or 0)) * p["input_per_1m"] + u.output_tokens * p["output_per_1m"]
                         + (u.cache_read_input_tokens or 0) * p.get("cache_read_per_1m", 0)) / 1e6
    print(f"   Claude {purpose}: run total ${RUN_SPENT['usd']:.2f} ({RUN_SPENT['calls']} calls)", flush=True)
    if ledger:
        ledger.record_llm(model, u.input_tokens + (u.cache_creation_input_tokens or 0), u.output_tokens, purpose,
                          cached_input_tokens=u.cache_read_input_tokens or 0)
    if msg.stop_reason == "refusal":
        raise LLMError(f"refused ({purpose}): {getattr(msg, 'stop_details', None)}")
    if msg.stop_reason == "max_tokens":
        # thinking tokens count toward max_tokens: retry once at a lower effort (less thinking, same output)
        lower = {"max": "high", "xhigh": "high", "high": "medium", "medium": "low"}.get(effort)
        if _retry and lower:
            return ask_json(system, user, model=model, effort=lower, ledger=ledger, purpose=purpose,
                            max_tokens=max_tokens, est_usd=est_usd, _retry=False)
        raise LLMError(f"output truncated ({purpose}, {u.output_tokens} tokens)")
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
