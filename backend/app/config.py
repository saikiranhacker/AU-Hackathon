"""Environment-driven settings."""
from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (KEY=VALUE lines); real environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


_load_dotenv(BACKEND_DIR / ".env")
_load_dotenv(ROOT_DIR / ".env")


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


PORT = int(_env("PORT", "8765"))
PUBLIC_BASE_URL = _env("PUBLIC_BASE_URL", f"http://127.0.0.1:{PORT}").rstrip("/")
DATA_DIR = Path(_env("DATA_DIR", str(BACKEND_DIR / "data")))
# CORPUS: 'real' = snapshot of pages from https://www.au.bank.in (default); 'sample' = invented demo site (tests, benchmark)
CORPUS = _env("CORPUS", "real").lower()
# 'live' = crawl the real au.bank.in sitemaps directly (needs the bank to allow the crawler; see docs/ARCHITECTURE.md)
LIVE_SEEDS = "https://www.au.bank.in/sitemap-index.xml,https://www.au.bank.in/sitemap.xml,https://www.au.bank.in/blog-sitemap.xml"
_DEFAULT_SEED = (f"{PUBLIC_BASE_URL}/site/sitemap.xml" if CORPUS == "sample"
                 else LIVE_SEEDS if CORPUS == "live" else f"{PUBLIC_BASE_URL}/snapshot/sitemap.xml")
CRAWL_DELAY_SECONDS = float(_env("CRAWL_DELAY_SECONDS", "2" if CORPUS == "live" else "0"))
CRAWL_SEEDS = [s.strip() for s in _env("CRAWL_SEEDS", _DEFAULT_SEED).split(",") if s.strip()]
OFFICIAL_SITE = _env("OFFICIAL_SITE", "https://www.au.bank.in").rstrip("/")
ADMIN_KEY = _env("ADMIN_KEY", "demo-admin")
SESSION_SECRET = os.environ.get("SESSION_SECRET")  # random per process when unset
ADMIN_TOKEN_TTL_S = int(_env("ADMIN_TOKEN_TTL_S", str(8 * 3600)))
# Visitor details are deleted after this many days and encrypted at rest when LEAD_ENCRYPTION_KEY is set
# (generate a key with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())").
LEAD_RETENTION_DAYS = int(_env("LEAD_RETENTION_DAYS", "180"))
LEAD_ENCRYPTION_KEY = _env("LEAD_ENCRYPTION_KEY", "")
CRAWL_INTERVAL_HOURS = float(_env("CRAWL_INTERVAL_HOURS", "24"))
SITE_ID = _env("SITE_ID", "au-demo")
# Optional LLM answer writer: rewrites already-verified facts into a clear reply (see llm.py). LLM_ENABLED=0 turns it off.
def _key(name: str) -> str:  # variable names are matched case-insensitively (Gemini_API_KEY works)
    return next((v for k, v in os.environ.items() if k.upper() == name and v), "")


_BEDROCK_KEY, _GEMINI_KEY, _OPENAI_KEY = _key("AWS_BEARER_TOKEN_BEDROCK"), _key("GEMINI_API_KEY"), _key("OPENAI_API_KEY")
# Amazon Bedrock is preferred when its token is set, then Gemini, then OpenAI.
LLM_PROVIDER = "bedrock" if _BEDROCK_KEY else "gemini" if _GEMINI_KEY else ("openai" if _OPENAI_KEY else "")
LLM_API_KEY = _BEDROCK_KEY or _GEMINI_KEY or _OPENAI_KEY
BEDROCK_REGION = _env("AWS_REGION", _env("AWS_DEFAULT_REGION", "ap-southeast-2"))
_PROFILE_PREFIX = {"ap-southeast-2": "au", "ap-southeast-4": "au"}  # in-country inference profile for the region


def _bedrock_model(model_id: str) -> str:
    """Newer Claude models are only callable through an inference profile (au.<id>); add the prefix when it is missing."""
    if not model_id or model_id.split(".")[0] in ("au", "apac", "global", "us", "eu", "jp"):
        return model_id
    p = _PROFILE_PREFIX.get(BEDROCK_REGION)
    return f"{p}.{model_id}" if p else model_id


# Tried in order; the next one is used when a model is not enabled for the AWS account (HTTP 403/404).
BEDROCK_MODELS = list(dict.fromkeys(_bedrock_model(m) for m in (
    _env("BEDROCK_MODEL_ID", ""), _env("BEDROCK_FALLBACK_MODEL_ID", "apac.amazon.nova-lite-v1:0")) if m))
LLM_MODEL = BEDROCK_MODELS[0] if LLM_PROVIDER == "bedrock" else _env(
    "LLM_MODEL", "gemini-2.5-flash" if LLM_PROVIDER == "gemini" else "gpt-4o-mini")
LLM_BASE_URL = _env("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai" if LLM_PROVIDER == "gemini"
                    else "https://api.openai.com/v1").rstrip("/")
LLM_ENABLED = _env("LLM_ENABLED", "1") != "0"
LLM_TIMEOUT_S = float(_env("LLM_TIMEOUT_S", "15"))
ALLOWED_ORIGINS = [o.strip() for o in _env("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
SAMPLE_SITE_DIR = BACKEND_DIR / "sample_site"
SNAPSHOT_DIR = BACKEND_DIR / "real_snapshot"
WIDGET_DIR = ROOT_DIR / "widget"
DEMO_DIR = ROOT_DIR / "demo"
ADMIN_DIR = ROOT_DIR / "admin"
