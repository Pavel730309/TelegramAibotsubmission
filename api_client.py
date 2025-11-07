import time
import logging
from typing import List, Dict, Tuple, Optional

from config import settings
from openai import OpenAI

logger = logging.getLogger(__name__)

Message = Dict[str, str]


class LLMClient:
    def __init__(self):
        self._client = OpenAI(
            base_url=settings.polza_base_url,
            api_key=settings.polza_api_key,
        )
        self.model = settings.polza_model
        self.timeout = settings.polza_timeout
        # Примерные цены за 1K токенов (prompt/completion). Можно скорректировать под провайдера.
        self.prices_per_1k = {
            "gpt-4o-mini": {"prompt": 0.0005, "completion": 0.0005},
            "gpt-4.1-mini": {"prompt": 0.0006, "completion": 0.0006},
        }

    def chat(self, messages: List[Message],
             temperature: Optional[float] = None,
             max_tokens: Optional[int] = None) -> Tuple[str, Dict]:
        """
        Возвращает (text, meta), где meta содержит usage/ids по мере возможности.
        """
        temperature = temperature if temperature is not None else settings.default_temperature
        max_tokens = max_tokens if max_tokens is not None else settings.default_max_tokens

        logger.info({
            "event": "api_request",
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages_count": len(messages)
        })

        t0 = time.time()
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        latency = int((time.time() - t0) * 1000)
        text = resp.choices[0].message.content if resp.choices else ""
        usage = getattr(resp, "usage", None)

        # Расчёт примерной стоимости
        approx_cost = None
        try:
            model_prices = self.prices_per_1k.get(self.model) or self.prices_per_1k.get("gpt-4o-mini")
            if usage and model_prices:
                pt = getattr(usage, "prompt_tokens", 0) or 0
                ct = getattr(usage, "completion_tokens", 0) or 0
                approx_cost = (pt * model_prices["prompt"] + ct * model_prices["completion"]) / 1000.0
        except Exception:
            logger.debug("cost_calc_error", exc_info=True)

        meta = {
            "provider": "polza",
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "latency_ms": latency,
            "usage_prompt_tokens": getattr(usage, "prompt_tokens", None) if usage else None,
            "usage_completion_tokens": getattr(usage, "completion_tokens", None) if usage else None,
            "usage_total_tokens": getattr(usage, "total_tokens", None) if usage else None,
            "request_id": getattr(resp, "id", None),
            "approx_cost_usd": approx_cost,
        }
        logger.info({"event": "api_response", **meta})
        return text, meta