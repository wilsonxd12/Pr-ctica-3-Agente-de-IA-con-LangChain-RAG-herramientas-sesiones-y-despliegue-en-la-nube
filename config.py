"""Lee configuración desde variables de entorno o st.secrets (Streamlit Cloud)."""
import os
from dotenv import load_dotenv

load_dotenv(override=True)

KEYS = [
    "GOOGLE_API_KEY", "TAVILY_API_KEY", "SUPABASE_URL", "SUPABASE_ANON_KEY",
    "DATABASE_URL", "GEMINI_MODEL", "GEMINI_EMBEDDING_MODEL",
]
DEFAULTS = {"GEMINI_MODEL": "gemini-3.5-flash", "GEMINI_EMBEDDING_MODEL": "gemini-embedding-001"}


def _load():
    try:
        import streamlit as st
        for k in KEYS:
            if k in st.secrets and not os.getenv(k):
                os.environ[k] = str(st.secrets[k])
    except Exception:
        pass
    for k, v in DEFAULTS.items():
        os.environ.setdefault(k, v)


_load()


def get(key: str) -> str:
    return os.environ.get(key, "")
