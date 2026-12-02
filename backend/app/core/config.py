import logging
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

_DEV_JWT_SECRET = "dev-insecure-change-me"


def _env(name: str, default: str | None = None) -> str | None:
    """Lê uma variável tratando valor vazio ("CHAVE=" no .env) como ausente."""
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip()


class Settings:
    def __init__(self):
        self.APIFY_API_KEY = _env("APIFY_API_KEY")
        self.GEMINI_API_KEY = _env("GEMINI_API_KEY")
        self.GEMINI_MODEL = _env("GEMINI_MODEL", "gemini-3.5-flash-lite")

        # Autenticação (JWT).
        self.JWT_SECRET = _env("JWT_SECRET", _DEV_JWT_SECRET)
        self.JWT_EXPIRE_MINUTES = int(_env("JWT_EXPIRE_MINUTES", "1440"))

        # Ambiente
        self.ENVIRONMENT = (_env("ENVIRONMENT", "development") or "development").lower()
        self.DEBUG = self.ENVIRONMENT != "production"

        # Origens permitidas para CORS (separadas por vírgula no .env)
        self.ALLOWED_ORIGINS = [
            origin.strip()
            for origin in _env(
                "ALLOWED_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
            ).split(",")
            if origin.strip()
        ]

        self.APP_NAME = "Modera AI Backend"
        self._validate()

    def _validate(self) -> None:
        problems = []
        if not self.GEMINI_API_KEY:
            problems.append("GEMINI_API_KEY não definida no .env")
        if not self.APIFY_API_KEY:
            problems.append("APIFY_API_KEY não definida no .env")
        if self.JWT_SECRET == _DEV_JWT_SECRET or len(self.JWT_SECRET) < 32:
            problems.append("JWT_SECRET inseguro (use: openssl rand -hex 32)")

        if not problems:
            return
        if self.ENVIRONMENT == "production":
            raise ValueError("Configuração inválida para produção: " + "; ".join(problems))
        for p in problems:
            logger.warning("[config] %s", p)


settings = Settings()
