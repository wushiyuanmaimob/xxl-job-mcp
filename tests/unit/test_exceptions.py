"""Tests for custom exceptions."""
import pytest
from xxl_job_mcp.exceptions import (
    XXLJobError,
    AuthenticationError,
    APIError,
    ValidationError,
    ConnectionError,
    TimeoutError,
    ConfirmationError,
)


def test_base_exception():
    """Test base XXLJobError."""
    error = XXLJobError("base error")
    assert str(error) == "base error"
    assert isinstance(error, Exception)


def test_authentication_error():
    """Test AuthenticationError inherits from XXLJobError."""
    error = AuthenticationError("login failed")
    assert isinstance(error, XXLJobError)
    assert str(error) == "login failed"


def test_api_error_with_code_and_message():
    """Test APIError stores code, message, and details."""
    error = APIError(500, "Internal error", {"trace": "abc123"})
    assert error.code == 500
    assert error.message == "Internal error"
    assert error.details == {"trace": "abc123"}
    assert str(error) == "[500] Internal error"
    assert isinstance(error, XXLJobError)


def test_api_error_without_details():
    """Test APIError with no details."""
    error = APIError(404, "Not found")
    assert error.code == 404
    assert error.details == {}


def test_validation_error():
    """Test ValidationError."""
    error = ValidationError("invalid param")
    assert isinstance(error, XXLJobError)


def test_connection_error():
    """Test ConnectionError."""
    error = ConnectionError("connection refused")
    assert isinstance(error, XXLJobError)


def test_timeout_error():
    """Test TimeoutError."""
    error = TimeoutError("request timeout")
    assert isinstance(error, XXLJobError)


def test_confirmation_error():
    """Test ConfirmationError."""
    error = ConfirmationError("token expired")
    assert isinstance(error, XXLJobError)
