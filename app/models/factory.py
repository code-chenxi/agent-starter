"""Construct the configured model client without performing network work."""

from __future__ import annotations

import logging

import httpx

from app.core.config import Settings
from app.models.base import ModelClient
from app.models.mock import MockModelClient
from app.models.openai_compat import OpenAICompatibleClient

logger = logging.getLogger(__name__)


def build_model_client(
    settings: Settings,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> ModelClient:
    if settings.effective_model_mode == "mock":
        if settings.fell_back_to_mock:
            logger.warning(
                "Model API key is missing; falling back to deterministic mock mode"
            )
        return MockModelClient()

    assert settings.model_api_key is not None
    return OpenAICompatibleClient(
        api_key=settings.model_api_key,
        base_url=settings.model_base_url,
        model_name=settings.model_name,
        timeout_seconds=settings.model_timeout_seconds,
        max_attempts=settings.model_max_attempts,
        retry_backoff_seconds=settings.model_retry_backoff_seconds,
        http_client=http_client,
    )
