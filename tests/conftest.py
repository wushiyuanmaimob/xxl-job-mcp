"""Pytest configuration and shared fixtures."""
import logging
import pytest
import structlog
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture(autouse=True)
def configure_structlog():
    """Configure structlog to use standard logging for tests."""
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


@pytest.fixture
def mock_httpx_client():
    """Mock httpx.AsyncClient for testing."""
    client = AsyncMock()
    return client


@pytest.fixture
def sample_config_dict():
    """Sample configuration dictionary."""
    return {
        "base_url": "http://localhost:8080/xxl-job-admin",
        "username": "admin",
        "password": "123456",
        "timeout": 30,
        "max_retries": 3,
    }
