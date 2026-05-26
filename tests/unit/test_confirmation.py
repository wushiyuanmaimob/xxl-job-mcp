"""Tests for two-phase confirmation manager."""

import time

import pytest

from xxl_job_mcp.confirmation import ConfirmationManager
from xxl_job_mcp.exceptions import ConfirmationError


def test_generate_token():
    """Test token generation format."""
    manager = ConfirmationManager()
    token = manager.generate_token("delete_job", 123, {"job_desc": "测试任务"})

    assert token.startswith("delete_job_123_")
    assert len(token.split("_")) == 4
    assert len(token.split("_")[3]) == 8  # 8-char random suffix


def test_verify_token_success():
    """Test successful token verification."""
    manager = ConfirmationManager()
    preview = {"job_id": 123, "job_desc": "测试任务"}
    token = manager.generate_token("delete_job", 123, preview)

    retrieved = manager.verify_token(token)
    assert retrieved == preview


def test_verify_token_expired():
    """Test expired token raises ConfirmationError."""
    manager = ConfirmationManager(ttl_seconds=1)
    token = manager.generate_token("delete_job", 123, {"job_id": 123})

    time.sleep(1.1)

    with pytest.raises(ConfirmationError, match="已过期"):
        manager.verify_token(token)


def test_verify_token_invalid():
    """Test invalid token raises ConfirmationError."""
    manager = ConfirmationManager()

    with pytest.raises(ConfirmationError, match="无效或已过期"):
        manager.verify_token("invalid_token_123_abc12345")


def test_verify_token_consumed():
    """Test token can only be used once."""
    manager = ConfirmationManager()
    token = manager.generate_token("delete_job", 123, {"job_id": 123})

    manager.verify_token(token)  # First use succeeds

    with pytest.raises(ConfirmationError, match="无效或已过期"):
        manager.verify_token(token)  # Second use fails
