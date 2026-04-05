"""config.py — loads all settings from .env"""
import os
from dotenv import load_dotenv
load_dotenv()

# Free LLM APIs
GROQ_API_KEY        = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY      = os.getenv("GEMINI_API_KEY", "")
HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "")
PRIMARY_LLM         = os.getenv("PRIMARY_LLM", "groq")   # "groq" or "gemini"

# Gmail
GMAIL_CREDENTIALS   = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
GMAIL_TOKEN         = os.getenv("GMAIL_TOKEN_FILE", "token.json")
GMAIL_SENDER        = os.getenv("GMAIL_SENDER_EMAIL", "")

# DB
DATABASE_URL        = os.getenv("DATABASE_URL", "sqlite:///./hiring_system.db")

# App
APP_NAME            = os.getenv("APP_NAME", "Autonomous Hiring System")
APP_VERSION         = os.getenv("APP_VERSION", "1.0.0")
DEBUG               = os.getenv("DEBUG", "True") == "True"
PORT                = int(os.getenv("PORT", 8080))

# Email
EMAIL_SUBJECT_PREFIX = os.getenv("EMAIL_SUBJECT_PREFIX", "[Hiring]")

# Self-learning
LEARNING_TRIGGER    = int(os.getenv("LEARNING_TRIGGER_EVERY", 10))

# LLM endpoints (Groq and Gemini both speak OpenAI-compatible API)
LLM_CONFIGS = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key":  GROQ_API_KEY,
        "model":    "llama-3.3-70b-versatile",
        "fast_model": "llama-3.1-8b-instant",   # for simple tasks
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "api_key":  GEMINI_API_KEY,
        "model":    "gemini-2.0-flash",
        "fast_model": "gemini-2.0-flash-lite",
    },
}
print("GEMINI KEY LOADED:", GEMINI_API_KEY )
def get_llm_config(provider: str = None) -> dict:
    return LLM_CONFIGS.get(provider or PRIMARY_LLM, LLM_CONFIGS["groq"])
