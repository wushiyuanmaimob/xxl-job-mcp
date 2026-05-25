"""Pytest configuration and shared fixtures."""
import pytest
from unittest.mock import AsyncMock, MagicMock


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
