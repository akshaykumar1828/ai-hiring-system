"""
llm_client.py — Unified LLM Client
=====================================
Works with BOTH Groq and Gemini using the same openai SDK.
Switch provider by changing PRIMARY_LLM in .env — zero code changes.

FREE APIs used:
  Groq   → https://console.groq.com       (llama-3.3-70b, 1000 req/day free)
  Gemini → https://aistudio.google.com    (gemini-2.0-flash, 1000 req/day free)
"""

from openai import OpenAI
from app.config import get_llm_config, PRIMARY_LLM


def get_client(provider: str = None) -> tuple[OpenAI, dict]:
    """Returns (openai_client, config_dict) for the chosen provider."""
    cfg = get_llm_config(provider)
    client = OpenAI(
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
    )
    return client, cfg


def chat(
    prompt: str,
    system: str = "You are a helpful assistant.",
    provider: str = None,
    fast: bool = False,
    max_tokens: int = 500,
) -> str:
    """
    Single-turn chat completion.
    fast=True uses smaller/faster model (for simple tasks).

    Example:
        text = chat("Write a short email to Rahul about his application.")
    """
    client, cfg = get_client(provider)
    model = cfg["fast_model"] if fast else cfg["model"]

    response = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()


def chat_json(
    prompt: str,
    system: str = "You are a helpful assistant. Always respond with valid JSON only.",
    provider: str = None,
    max_tokens: int = 800,
) -> str:
    """Chat that returns JSON string. Parse with json.loads()."""
    client, cfg = get_client(provider)

    response = client.chat.completions.create(
        model=cfg["fast_model"],
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()


# ── Fallback: if primary fails, try other provider ──────────────

def chat_with_fallback(prompt: str, system: str = "You are a helpful assistant.", max_tokens: int = 500) -> str:
    """Try PRIMARY_LLM first. If it fails (rate limit etc.), fall back to the other."""
    providers = ["groq", "gemini"] if PRIMARY_LLM == "groq" else ["gemini", "groq"]
    last_err = None
    for p in providers:
        try:
            return chat(prompt, system=system, provider=p, max_tokens=max_tokens)
        except Exception as e:
            last_err = e
            print(f"  [{p}] failed: {e}. Trying fallback...")
    raise RuntimeError(f"All LLM providers failed. Last error: {last_err}")
