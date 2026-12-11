import os

MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DB = os.getenv("MONGODB_DB", "ag_cop")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
LLM_MODE = os.getenv("LLM_MODE", "gemini")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "20"))
AGENT_VERSION = os.getenv("AGENT_VERSION", "1.0.0")
MAX_LLM_ATTEMPTS = 2
