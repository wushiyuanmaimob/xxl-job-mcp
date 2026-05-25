"""Tests for structured logging configuration."""

import json

import structlog

from xxl_job_mcp.logging_config import configure_logging


def test_configure_logging_json_format(capsys):
    """Test logging outputs JSON format."""
    configure_logging()
    logger = structlog.get_logger()

    logger.info("test_event", key="value", count=42)

    captured = capsys.readouterr()
    log_line = captured.err.strip()
    log_data = json.loads(log_line)

    assert log_data["event"] == "test_event"
    assert log_data["key"] == "value"
    assert log_data["count"] == 42
    assert log_data["level"] == "info"
    assert "timestamp" in log_data


def test_configure_logging_includes_trace_id(capsys):
    """Test logging includes trace_id when bound."""
    configure_logging()
    logger = structlog.get_logger()

    bound_logger = logger.bind(trace_id="abc123")
    bound_logger.info("test_with_trace")

    captured = capsys.readouterr()
    log_data = json.loads(captured.err.strip())

    assert log_data["trace_id"] == "abc123"
