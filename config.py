from dataclasses import dataclass
import os
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


@dataclass
class Settings:
    # Telegram
    bot_token: str = os.getenv("BOT_TOKEN", "")

    # Polza AI (OpenAI-compatible)
    polza_api_key: str = os.getenv("POLZA_AI_API_KEY", os.getenv("OPENAI_API_KEY", os.getenv("GENAPI_KEY", "")))
    polza_base_url: str = os.getenv("POLZA_BASE_URL", "https://api.polza.ai/api/v1")
    polza_model: str = os.getenv("POLZA_MODEL", "gpt-4o-mini")
    polza_timeout: int = int(os.getenv("POLZA_TIMEOUT", "30"))

    # Defaults
    default_temperature: float = float(os.getenv("DEFAULT_TEMPERATURE", "0.7"))
    default_max_tokens: int = int(os.getenv("DEFAULT_MAX_TOKENS", "500"))

    def validate(self):
        if not self.bot_token:
            raise ValueError("BOT_TOKEN не указан в .env файле")
        if not self.polza_api_key:
            raise ValueError("POLZA_AI_API_KEY / OPENAI_API_KEY / GENAPI_KEY не указан в .env файле")


settings = Settings()