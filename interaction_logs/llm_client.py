"""
llm_client.py — Free LLM Client (Groq + Gemini)
=================================================
WHERE AI IS USED IN THIS PROJECT:
  1. Scoring (scorer.py)         — AI-phrase detection (pattern ML)
  2. Email generation            — Groq LLaMA 3.3 70B writes personalized emails
  3. Learning insights           — Groq analyzes hiring patterns and gives insights
  4. Anti-cheat baseline         — Groq generates what an AI answer would look like,
                                   then we compare it to the candidate's answer

Both Groq and Gemini use the same OpenAI-compatible API format.
"""
from openai import OpenAI
from config import get_llm_config, PRIMARY_LLM


def _client(provider=None):
    cfg = get_llm_config(provider)
    return OpenAI(api_key=cfg["api_key"], base_url=cfg["base_url"]), cfg


def chat(prompt: str, system: str = "You are a helpful assistant.",
         provider=None, fast=False, max_tokens=500) -> str:
    client, cfg = _client(provider)
    model = cfg["fast_model"] if fast else cfg["model"]
    r = client.chat.completions.create(
        model=model, max_tokens=max_tokens,
        messages=[{"role":"system","content":system},{"role":"user","content":prompt}]
    )
    return r.choices[0].message.content.strip()


def chat_with_fallback(prompt: str, system: str = "You are a helpful assistant.", max_tokens=500) -> str:
    """Try primary LLM, auto-fall back to secondary on failure."""
    providers = ["groq","gemini"] if PRIMARY_LLM == "groq" else ["gemini","groq"]
    for p in providers:
        try:
            return chat(prompt, system=system, provider=p, max_tokens=max_tokens)
        except Exception as e:
            print(f"  [{p}] failed: {e}. Trying fallback...")
    return "LLM unavailable — check API keys in .env"