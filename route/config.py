import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
ENV_PATH = os.path.join(BASE_DIR, "interaction_logs", ".env")

load_dotenv(ENV_PATH)

GROQ_API_KEY       = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY     = os.getenv("GEMINI_API_KEY", "")
GMAIL_CREDENTIALS  = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
GMAIL_TOKEN        = os.getenv("GMAIL_TOKEN_FILE", "token.json")
GMAIL_SENDER       = os.getenv("GMAIL_SENDER_EMAIL", "")
DATABASE_URL       = os.getenv("DATABASE_URL", "sqlite:///./hiring_system.db")
PRIMARY_LLM        = os.getenv("PRIMARY_LLM", "groq")
PORT               = int(os.getenv("PORT", 8080))

# Security
JWT_SECRET_KEY     = os.getenv("JWT_SECRET_KEY", "changeme-insecure-default")
JWT_ALGORITHM      = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", 480))

# Recruiter accounts from .env  (username:password,username2:password2)
_raw_accounts      = os.getenv("RECRUITER_ACCOUNTS", "admin:Admin@123")
RECRUITER_ACCOUNTS = {}
for pair in _raw_accounts.split(","):
    pair = pair.strip()
    if ":" in pair:
        u, p = pair.split(":", 1)
        RECRUITER_ACCOUNTS[u.strip()] = p.strip()

LLM_CONFIGS = {
    "groq": {
        "base_url":   "https://api.groq.com/openai/v1",
        "api_key":    GROQ_API_KEY,
        "model":      "llama-3.3-70b-versatile",
        "fast_model": "llama-3.1-8b-instant",
    },
    "gemini": {
        "base_url":   "https://generativelanguage.googleapis.com/v1beta/openai/",
        "api_key":    GEMINI_API_KEY,
        "model":      "gemini-2.0-flash",
        "fast_model": "gemini-2.0-flash-lite",
    },
}

def get_llm_config(provider=None):
    return LLM_CONFIGS.get(provider or PRIMARY_LLM, LLM_CONFIGS["groq"])