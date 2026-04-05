"""
config.py — central config loader for all agents.
Place this in your project root. Agents import from here.

Usage:
    from config import GROQ_API_KEY, LLM_MODEL
"""

import os
from dotenv import load_dotenv

# Loads variables from .env into os.environ
load_dotenv()

def _require(key: str) -> str:
    """Fetch a required env var or raise a clear error."""
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Missing required environment variable: '{key}'\n"
            f"Add it to your .env file."
        )
    return value

# ── API Keys ────────────────────────────────────────────────
GROQ_API_KEY        = _require("GROQ_API_KEY")
ANTHROPIC_API_KEY   = os.getenv("ANTHROPIC_API_KEY")   # optional
GOOGLE_API_KEY      = os.getenv("GOOGLE_API_KEY")       # optional
OPENROUTER_API_KEY  = os.getenv("OPENROUTER_API_KEY")  # optional
DEEPSEEK_API_KEY    = os.getenv("DEEPSEEK_API_KEY")    # optional

# ── Active LLM Settings ──────────────────────────────────────
LLM_PROVIDER    = os.getenv("LLM_PROVIDER", "groq")
LLM_MODEL       = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
LLM_MAX_TOKENS  = int(os.getenv("LLM_MAX_TOKENS", "1024"))
