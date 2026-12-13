import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./incidents.db")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    # Leave empty for OpenAI. For Groq / Gemini use their OpenAI-compatible URL.
    LLM_BASE_URL: str | None = os.getenv("LLM_BASE_URL") or None
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")


settings = Settings()
