"""Central runtime configuration for Web3Coders.

Single source of truth for env-backed settings used by FastAPI, LLM service,
and MCP server. Loads .env once at import.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except Exception:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except Exception:
        return default


def _path(name: str, default: Path) -> Path:
    raw = (os.getenv(name) or "").strip()
    p = Path(raw) if raw else default
    if not p.is_absolute():
        p = (BASE_DIR / p).resolve()
    return p


def _normalize_chat_url(url: str) -> str:
    value = (url or "").strip().rstrip("/")
    if not value:
        return ""
    if value.endswith("/chat/completions"):
        return value
    if value.endswith("/v1"):
        return value + "/chat/completions"
    return value + "/v1/chat/completions"


@dataclass(frozen=True)
class Settings:
    # Paths
    base_dir: Path = BASE_DIR

    # Storage / data
    data_dir: Path = _path("WEB3CODERS_DATA_DIR", Path(os.getenv("TMPDIR", "/tmp")) / "web3coders-data" if os.getenv("VERCEL") else BASE_DIR / "data")
    dataset_dir: Path = _path("WEB3CODERS_DATASET_DIR", BASE_DIR / "plugin" / "Web3-Dataset")
    blob_provider: str = os.getenv("WEB3CODERS_BLOB_PROVIDER", os.getenv("BLOB_PROVIDER", "local")).strip().lower()
    s3_bucket: str = os.getenv("WEB3CODERS_S3_BUCKET", os.getenv("S3_BUCKET", "")).strip()
    s3_region: str = os.getenv("WEB3CODERS_S3_REGION", os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1"))).strip()
    s3_endpoint_url: str = os.getenv("WEB3CODERS_S3_ENDPOINT_URL", os.getenv("S3_ENDPOINT_URL", "")).strip()
    s3_prefix: str = os.getenv("WEB3CODERS_S3_PREFIX", os.getenv("S3_PREFIX", "")).strip().strip("/")
    aws_access_key_id: str = os.getenv("AWS_ACCESS_KEY_ID", "").strip()
    aws_secret_access_key: str = os.getenv("AWS_SECRET_ACCESS_KEY", "").strip()
    aws_session_token: str = os.getenv("AWS_SESSION_TOKEN", "").strip()

    # Domain / endpoints
    domain_url: str = os.getenv("WEB3CODERS_DOMAIN_URL", "https://kurnia-kadir.xyz").rstrip("/")
    mcp_path: str = os.getenv("WEB3CODERS_MCP_PATH", "/mcp")
    webhook_path: str = os.getenv("WEB3CODERS_WEBHOOK_PATH", "/api/webhooks/mcp")
    callback_path: str = os.getenv("WEB3CODERS_CALLBACK_PATH", "/api/oauth/callback")
    redirect_uri: str = os.getenv("WEB3CODERS_REDIRECT_URI", "")

    # Security
    webhook_secret: str = os.getenv("WEB3CODERS_WEBHOOK_SECRET", "")
    mcp_auth_token: str = os.getenv("WEB3CODERS_MCP_AUTH_TOKEN", "")

    # LLM
    llm_api_key: str = (os.getenv("LLM_API_KEY") or "").strip()
    llm_base_url: str = (os.getenv("LLM_BASE_URL") or "").strip()
    llm_model: str = os.getenv("LLM_MODEL") or os.getenv("MODEL_ID") or "Qwen/Qwen2.5-Coder-32B-Instruct"
    llm_timeout: float = _float("LLM_TIMEOUT", 180.0)
    llm_max_tokens: int = _int("LLM_MAX_TOKENS", 2048)
    llm_temperature: float = _float("LLM_TEMPERATURE", 0.2)
    llm_top_p: float = _float("LLM_TOP_P", 0.95)

    # Vercel AI SDK / AI Gateway (optional)
    ai_sdk_enabled: bool = _bool("AI_SDK_ENABLED", False)
    ai_sdk_provider: str = (os.getenv("AI_SDK_PROVIDER") or "gateway").strip().lower()
    ai_sdk_default_model: str = (os.getenv("AI_SDK_DEFAULT_MODEL") or os.getenv("AI_GATEWAY_MODEL") or "").strip()
    ai_gateway_api_key: str = (os.getenv("AI_GATEWAY_API_KEY") or "").strip()

    # Runtime
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = _int("PORT", 7860)
    log_level: str = os.getenv("LOG_LEVEL", "info")
    cors_allow_origins: str = os.getenv("CORS_ALLOW_ORIGINS", "*")
    vector_backend: str = os.getenv("WEB3CODERS_VECTOR_BACKEND", "memory").strip().lower()

    # Limits
    max_message_length: int = _int("MAX_MESSAGE_LENGTH", 8000)
    max_history_length: int = _int("MAX_HISTORY_LENGTH", 20)
    max_request_bytes: int = _int("MAX_REQUEST_BYTES", 1024 * 1024)
    chat_rate_limit: str = os.getenv("CHAT_RATE_LIMIT", "30/minute")

    def __post_init__(self) -> None:
        # normalize paths
        object.__setattr__(self, "mcp_path", self._norm_path(self.mcp_path, "/mcp"))
        object.__setattr__(self, "webhook_path", self._norm_path(self.webhook_path, "/api/webhooks/mcp"))
        object.__setattr__(self, "callback_path", self._norm_path(self.callback_path, "/api/oauth/callback"))
        if not self.redirect_uri:
            object.__setattr__(self, "redirect_uri", f"{self.domain_url}{self.callback_path}")
        # Ensure base data dir exists (serverless FS may be read-only; fall back to /tmp).
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            fallback = Path(os.getenv("TMPDIR", "/tmp")) / "web3coders-data"
            object.__setattr__(self, "data_dir", fallback)
            fallback.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _norm_path(value: str, default: str) -> str:
        v = (value or default).strip()
        if not v.startswith("/"):
            v = "/" + v
        return v.rstrip("/") or default

    @property
    def llm_chat_url(self) -> str:
        return _normalize_chat_url(self.llm_base_url)

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key and self.llm_chat_url)

    @property
    def blob_s3_configured(self) -> bool:
        return bool(self.s3_bucket)

    @property
    def mcp_url(self) -> str:
        return f"{self.domain_url}{self.mcp_path}"

    @property
    def webhook_url(self) -> str:
        return f"{self.domain_url}{self.webhook_path}"


settings = Settings()
