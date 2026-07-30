"""
Central configuration for Jarvis.
Loads from environment variables / .env file.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    # LLM backend selection: "ollama" or "openai"
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "ollama")

    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    MODEL_NAME: str = os.getenv("MODEL_NAME", "llama3.1")

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    DATA_PATH: str = os.getenv("DATA_PATH", str(BASE_DIR / "data"))
    CHROMA_PATH: str = os.getenv("CHROMA_PATH", str(BASE_DIR / "data" / "chroma"))
    SQLITE_PATH: str = os.getenv("SQLITE_PATH", str(BASE_DIR / "data" / "jarvis.db"))

    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Safety: commands requiring explicit user confirmation before execution
    DANGEROUS_TOOLS = {"shutdown_system", "restart_system", "delete_file", "run_shell_command"}

    MAX_TOOL_HOPS: int = int(os.getenv("MAX_TOOL_HOPS", "6"))


settings = Settings()

for p in (settings.DATA_PATH, settings.CHROMA_PATH):
    Path(p).mkdir(parents=True, exist_ok=True)
