# XXL-Job MCP Server - Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build core infrastructure with configuration management, XXL-Job API client, error handling, and structured logging.

**Architecture:** Python 3.9+ project using FastMCP for MCP protocol, httpx for async HTTP, Pydantic for validation, structlog for logging. Configuration loads from env vars or YAML with security validation. XXLJobClient handles authentication, retry logic, and API calls.

**Tech Stack:** Python 3.9+, FastMCP, httpx, Pydantic 2.0+, PyYAML, tenacity, structlog, pytest

---

## File Structure

```
xxl-job-mcp/
├── pyproject.toml                    # Project metadata and dependencies
├── src/
│   └── xxl_job_mcp/
│       ├── __init__.py               # Package exports
│       ├── config.py                 # Configuration loading and validation
│       ├── exceptions.py             # Custom exception hierarchy
│       ├── client.py                 # XXLJobClient with auth and retry
│       └── logging_config.py         # Structured logging setup
├── tests/
│   ├── __init__.py
│   ├── conftest.py                   # Pytest fixtures
│   └── unit/
│       ├── __init__.py
│       ├── test_config.py            # Config loading tests
│       ├── test_exceptions.py        # Exception tests
│       └── test_client.py            # Client unit tests (mocked)
└── .gitignore

```

## Task 1: Project Structure Setup

**Files:**
- Create: `pyproject.toml`
- Create: `src/xxl_job_mcp/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `.gitignore`

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "xxl-job-mcp"
version = "0.1.0"
description = "MCP server for XXL-Job distributed task scheduling"
authors = [{name = "wushiyuanmaimob"}]
readme = "README.md"
requires-python = ">=3.9"
license = {text = "Apache-2.0"}
dependencies = [
    "fastmcp>=0.2.0",
    "httpx>=0.27.0",
    "pydantic>=2.0.0",
    "pyyaml>=6.0",
    "tenacity>=8.0.0",
    "structlog>=24.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
    "bandit>=1.7.0",
    "safety>=3.0.0",
]

[project.scripts]
xxl-job-mcp = "xxl_job_mcp.server:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "--cov=src/xxl_job_mcp --cov-report=term-missing --cov-report=xml"

[tool.mypy]
python_version = "3.9"
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.ruff]
line-length = 100
target-version = "py39"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP"]
```

- [ ] **Step 2: Create src/xxl_job_mcp/__init__.py**

```python
"""XXL-Job MCP Server - Production-ready MCP server for XXL-Job."""

__version__ = "0.1.0"

from xxl_job_mcp.config import XXLJobConfig
from xxl_job_mcp.exceptions import XXLJobError

__all__ = ["XXLJobConfig", "XXLJobError", "__version__"]
```

- [ ] **Step 3: Create tests/__init__.py and tests/conftest.py**

```python
# tests/__init__.py
"""Test suite for xxl-job-mcp."""
```

```python
# tests/conftest.py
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
```

- [ ] **Step 4: Create .gitignore**

```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/

# IDEs
.vscode/
.idea/
*.swp
*.swo

# Environment
.env
.venv
env/
venv/

# Config files with secrets
.xxl-job-mcp.yaml
```

- [ ] **Step 5: Commit project structure**

```bash
git add pyproject.toml src/ tests/ .gitignore
git commit -m "chore: initialize project structure

- Add pyproject.toml with dependencies
- Create src/xxl_job_mcp package
- Setup tests directory with conftest
- Add .gitignore

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

## Task 2: Exception Hierarchy

**Files:**
- Create: `src/xxl_job_mcp/exceptions.py`
- Create: `tests/unit/test_exceptions.py`

- [ ] **Step 1: Write failing test for exception hierarchy**

```python
# tests/unit/test_exceptions.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_exceptions.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'xxl_job_mcp.exceptions'"

- [ ] **Step 3: Implement exception hierarchy**

```python
# src/xxl_job_mcp/exceptions.py
"""Custom exceptions for XXL-Job MCP server."""


class XXLJobError(Exception):
    """Base exception for all XXL-Job errors."""

    pass


class AuthenticationError(XXLJobError):
    """Authentication failed."""

    pass


class APIError(XXLJobError):
    """API call failed."""

    def __init__(self, code: int, message: str, details: dict | None = None):
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(f"[{code}] {message}")


class ValidationError(XXLJobError):
    """Parameter validation failed."""

    pass


class ConnectionError(XXLJobError):
    """Connection to XXL-Job failed."""

    pass


class TimeoutError(XXLJobError):
    """Request timeout."""

    pass


class ConfirmationError(XXLJobError):
    """Confirmation token invalid or expired."""

    pass
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_exceptions.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit exception hierarchy**

```bash
git add src/xxl_job_mcp/exceptions.py tests/unit/test_exceptions.py
git commit -m "feat: add custom exception hierarchy

- Base XXLJobError for all exceptions
- AuthenticationError for login failures
- APIError with code/message/details
- ValidationError for parameter validation
- ConnectionError and TimeoutError for network issues
- ConfirmationError for two-phase operations
- Full test coverage

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

## Task 3: Configuration Management

**Files:**
- Create: `src/xxl_job_mcp/config.py`
- Create: `tests/unit/test_config.py`

- [ ] **Step 1: Write failing test for config loading**

```python
# tests/unit/test_config.py
"""Tests for configuration management."""
import os
import tempfile
from pathlib import Path
import pytest
import yaml
from xxl_job_mcp.config import XXLJobConfig, load_config, validate_config_file
from xxl_job_mcp.exceptions import ValidationError


def test_config_model_with_password():
    """Test XXLJobConfig with password."""
    config = XXLJobConfig(
        base_url="http://localhost:8080/xxl-job-admin",
        username="admin",
        password="123456",
    )
    assert config.base_url == "http://localhost:8080/xxl-job-admin"
    assert config.username == "admin"
    assert config.password == "123456"
    assert config.access_token is None
    assert config.timeout == 30
    assert config.max_retries == 3


def test_config_model_with_access_token():
    """Test XXLJobConfig with access_token."""
    config = XXLJobConfig(
        base_url="http://localhost:8080/xxl-job-admin",
        username="admin",
        access_token="token123",
    )
    assert config.access_token == "token123"
    assert config.password is None


def test_config_model_requires_auth():
    """Test XXLJobConfig requires password or access_token."""
    with pytest.raises(ValueError, match="必须提供 password 或 access_token"):
        XXLJobConfig(
            base_url="http://localhost:8080/xxl-job-admin",
            username="admin",
        )


def test_load_config_from_env_vars(monkeypatch):
    """Test loading config from environment variables."""
    monkeypatch.setenv("XXL_JOB_BASE_URL", "http://test:8080/xxl-job-admin")
    monkeypatch.setenv("XXL_JOB_USERNAME", "testuser")
    monkeypatch.setenv("XXL_JOB_PASSWORD", "testpass")
    
    config = load_config()
    assert config.base_url == "http://test:8080/xxl-job-admin"
    assert config.username == "testuser"
    assert config.password == "testpass"


def test_load_config_from_yaml_file(tmp_path):
    """Test loading config from YAML file."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_data = {
        "base_url": "http://yaml:8080/xxl-job-admin",
        "username": "yamluser",
        "password": "yamlpass",
        "timeout": 60,
    }
    config_file.write_text(yaml.dump(config_data))
    config_file.chmod(0o600)
    
    config = load_config(config_file)
    assert config.base_url == "http://yaml:8080/xxl-job-admin"
    assert config.username == "yamluser"
    assert config.timeout == 60


def test_env_vars_override_yaml(tmp_path, monkeypatch):
    """Test environment variables take precedence over YAML."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_data = {
        "base_url": "http://yaml:8080/xxl-job-admin",
        "username": "yamluser",
        "password": "yamlpass",
    }
    config_file.write_text(yaml.dump(config_data))
    config_file.chmod(0o600)
    
    monkeypatch.setenv("XXL_JOB_USERNAME", "envuser")
    monkeypatch.setenv("XXL_JOB_PASSWORD", "envpass")
    
    config = load_config(config_file)
    assert config.username == "envuser"
    assert config.password == "envpass"
    assert config.base_url == "http://yaml:8080/xxl-job-admin"


def test_validate_config_file_permissions_too_open(tmp_path):
    """Test validation fails for overly permissive file."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_file.write_text("base_url: http://test:8080")
    config_file.chmod(0o644)  # group/other can read
    
    with pytest.raises(ValidationError, match="权限过于宽松"):
        validate_config_file(config_file)


def test_validate_config_file_nonexistent():
    """Test validation passes for nonexistent file."""
    validate_config_file(Path("/nonexistent/file.yaml"))  # Should not raise


def test_validate_config_file_warns_plaintext_password(tmp_path, caplog):
    """Test warning for plaintext password without access_token."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_data = {
        "base_url": "http://test:8080",
        "username": "admin",
        "password": "123456",
    }
    config_file.write_text(yaml.dump(config_data))
    config_file.chmod(0o600)
    
    validate_config_file(config_file)
    assert "明文密码" in caplog.text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_config.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'xxl_job_mcp.config'"

- [ ] **Step 3: Implement configuration management (part 1)**

```python
# src/xxl_job_mcp/config.py
"""Configuration management for XXL-Job MCP server."""
import os
from pathlib import Path
from typing import Any

import structlog
import yaml
from pydantic import BaseModel, model_validator

from xxl_job_mcp.exceptions import ValidationError

logger = structlog.get_logger()


class XXLJobConfig(BaseModel):
    """Configuration for XXL-Job MCP server."""

    base_url: str
    username: str
    password: str | None = None
    access_token: str | None = None
    timeout: int = 30
    max_retries: int = 3
    slow_request_threshold_ms: int = 3000
    enable_metrics: bool = False

    @model_validator(mode="after")
    def check_auth(self) -> "XXLJobConfig":
        """Validate that either password or access_token is provided."""
        if not self.password and not self.access_token:
            raise ValueError("必须提供 password 或 access_token")
        return self


def validate_config_file(path: Path) -> None:
    """Validate configuration file security.
    
    Args:
        path: Path to configuration file
        
    Raises:
        ValidationError: If file permissions are too permissive
    """
    if not path.exists():
        return

    stat = path.stat()
    # Check file permissions (owner read/write only)
    if stat.st_mode & 0o077:  # group/other have any permission
        raise ValidationError(
            f"配置文件 {path} 权限过于宽松（当前 {oct(stat.st_mode)[-3:]}）\n"
            f"安全建议: chmod 600 {path}"
        )

    # Warn about plaintext passwords
    config = yaml.safe_load(path.read_text())
    if config.get("password") and not config.get("access_token"):
        logger.warning(
            "config_plaintext_password",
            path=str(path),
            message="配置文件包含明文密码。生产环境建议使用环境变量或 access_token",
        )


def load_config(config_path: Path | None = None) -> XXLJobConfig:
    """Load configuration from environment variables and YAML file.
    
    Priority (high to low):
    1. Environment variables
    2. User config file (~/.xxl-job-mcp.yaml)
    3. Current directory config file (./.xxl-job-mcp.yaml)
    
    Args:
        config_path: Optional explicit config file path
        
    Returns:
        XXLJobConfig instance
        
    Raises:
        ValidationError: If config file has insecure permissions
    """
    config_data: dict[str, Any] = {}

    # Load from YAML file
    if config_path:
        paths = [config_path]
    else:
        paths = [
            Path.home() / ".xxl-job-mcp.yaml",
            Path.cwd() / ".xxl-job-mcp.yaml",
        ]

    for path in paths:
        if path.exists():
            validate_config_file(path)
            config_data = yaml.safe_load(path.read_text())
            logger.info("config_loaded", path=str(path))
            break

    # Override with environment variables
    if base_url := os.getenv("XXL_JOB_BASE_URL"):
        config_data["base_url"] = base_url
    if username := os.getenv("XXL_JOB_USERNAME"):
        config_data["username"] = username
    if password := os.getenv("XXL_JOB_PASSWORD"):
        config_data["password"] = password
    if access_token := os.getenv("XXL_JOB_ACCESS_TOKEN"):
        config_data["access_token"] = access_token

    return XXLJobConfig(**config_data)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_config.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit configuration management**

```bash
git add src/xxl_job_mcp/config.py tests/unit/test_config.py
git commit -m "feat: add configuration management

- XXLJobConfig Pydantic model with validation
- Load from env vars (highest priority) or YAML files
- File permission validation (must be 600)
- Warning for plaintext passwords
- Full test coverage

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

## Task 4: Structured Logging Setup

**Files:**
- Create: `src/xxl_job_mcp/logging_config.py`
- Create: `tests/unit/test_logging_config.py`

- [ ] **Step 1: Write failing test for logging setup**

```python
# tests/unit/test_logging_config.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_logging_config.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'xxl_job_mcp.logging_config'"

- [ ] **Step 3: Implement structured logging**

```python
# src/xxl_job_mcp/logging_config.py
"""Structured logging configuration using structlog."""
import logging
import sys

import structlog


def configure_logging() -> None:
    """Configure structlog for JSON output."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_logging_config.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit logging setup**

```bash
git add src/xxl_job_mcp/logging_config.py tests/unit/test_logging_config.py
git commit -m "feat: add structured logging with structlog

- JSON output format for production
- ISO 8601 timestamps in UTC
- Support for bound context (trace_id, tool, etc)
- Full test coverage

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

## Task 5: XXLJobClient with Authentication

**Files:**
- Create: `src/xxl_job_mcp/client.py`
- Create: `tests/unit/test_client.py`

- [ ] **Step 1: Write failing test for client authentication**

```python
# tests/unit/test_client.py
"""Tests for XXLJobClient."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
from xxl_job_mcp.client import XXLJobClient
from xxl_job_mcp.config import XXLJobConfig
from xxl_job_mcp.exceptions import AuthenticationError, APIError


@pytest.fixture
def config():
    """Sample config for testing."""
    return XXLJobConfig(
        base_url="http://localhost:8080/xxl-job-admin",
        username="admin",
        password="123456",
        timeout=30,
        max_retries=3,
    )


@pytest.mark.asyncio
async def test_login_success(config):
    """Test successful login."""
    client = XXLJobClient(config)
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"code": 200, "msg": None}
    mock_response.cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}
    
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        await client.login()
    
    assert client._cookies == {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}


@pytest.mark.asyncio
async def test_login_failure_invalid_credentials(config):
    """Test login failure with invalid credentials."""
    client = XXLJobClient(config)
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"code": 500, "msg": "账号或密码错误"}
    
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        with pytest.raises(AuthenticationError, match="账号或密码错误"):
            await client.login()


@pytest.mark.asyncio
async def test_api_call_with_authentication(config):
    """Test API call includes authentication cookie."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"code": 200, "content": {"data": []}}
    
    with patch("httpx.AsyncClient.request", return_value=mock_response) as mock_request:
        result = await client._api_call("GET", "/jobinfo/pageList")
    
    assert result == {"data": []}
    mock_request.assert_called_once()
    call_kwargs = mock_request.call_args[1]
    assert call_kwargs["cookies"] == {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}


@pytest.mark.asyncio
async def test_api_call_handles_error_response(config):
    """Test API call raises APIError on error response."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"code": 500, "msg": "系统异常"}
    
    with patch("httpx.AsyncClient.request", return_value=mock_response):
        with pytest.raises(APIError, match="系统异常"):
            await client._api_call("GET", "/test")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_client.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'xxl_job_mcp.client'"

- [ ] **Step 3: Implement XXLJobClient (part 1 - basic structure)**

```python
# src/xxl_job_mcp/client.py
"""XXL-Job API client with authentication and retry logic."""
from typing import Any

import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from xxl_job_mcp.config import XXLJobConfig
from xxl_job_mcp.exceptions import (
    AuthenticationError,
    APIError,
    ConnectionError as XXLConnectionError,
    TimeoutError as XXLTimeoutError,
)

logger = structlog.get_logger()


class XXLJobClient:
    """Client for XXL-Job Admin API."""

    def __init__(self, config: XXLJobConfig):
        """Initialize client with configuration.
        
        Args:
            config: XXLJobConfig instance
        """
        self.config = config
        self._cookies: dict[str, str] = {}

    async def login(self) -> None:
        """Authenticate with XXL-Job Admin.
        
        Raises:
            AuthenticationError: If login fails
        """
        url = f"{self.config.base_url}/login"
        data = {
            "userName": self.config.username,
            "password": self.config.password,
        }

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                response = await client.post(url, data=data)
                result = response.json()

                if result.get("code") != 200:
                    raise AuthenticationError(
                        result.get("msg", "登录失败：未知错误")
                    )

                # Store authentication cookie
                self._cookies = dict(response.cookies)
                logger.info("login_success", username=self.config.username)

        except httpx.TimeoutException as e:
            raise XXLTimeoutError(f"登录超时: {e}") from e
        except httpx.ConnectError as e:
            raise XXLConnectionError(f"无法连接到 XXL-Job: {e}") from e

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((XXLConnectionError, XXLTimeoutError)),
    )
    async def _api_call(
        self, method: str, path: str, **kwargs: Any
    ) -> dict[str, Any]:
        """Make authenticated API call with retry.
        
        Args:
            method: HTTP method
            path: API path (without base_url)
            **kwargs: Additional httpx request parameters
            
        Returns:
            Response content dict
            
        Raises:
            APIError: If API returns error
            XXLConnectionError: If connection fails
            XXLTimeoutError: If request times out
        """
        url = f"{self.config.base_url}{path}"
        
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                response = await client.request(
                    method, url, cookies=self._cookies, **kwargs
                )
                result = response.json()

                if result.get("code") != 200:
                    raise APIError(
                        result.get("code", 500),
                        result.get("msg", "API调用失败"),
                    )

                return result.get("content", result)

        except httpx.TimeoutException as e:
            raise XXLTimeoutError(f"请求超时: {e}") from e
        except httpx.ConnectError as e:
            raise XXLConnectionError(f"连接失败: {e}") from e
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/unit/test_client.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit XXLJobClient**

```bash
git add src/xxl_job_mcp/client.py tests/unit/test_client.py
git commit -m "feat: add XXLJobClient with authentication

- Cookie-based authentication via /login endpoint
- Retry logic with exponential backoff (tenacity)
- Proper error handling and exception mapping
- Full test coverage with mocked httpx

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 6: Run Full Test Suite and Check Coverage

**Files:**
- Verify: All test files

- [ ] **Step 1: Install dependencies**

Run: `pip install -e ".[dev]"`
Expected: All dependencies installed successfully

- [ ] **Step 2: Run all unit tests with coverage**

Run: `pytest tests/unit/ -v --cov=src/xxl_job_mcp --cov-report=term-missing`
Expected: All tests PASS, coverage >80%

- [ ] **Step 3: Run type checking**

Run: `mypy src/xxl_job_mcp --strict`
Expected: Success: no issues found

- [ ] **Step 4: Run linting**

Run: `ruff check src/ tests/`
Expected: No violations found

- [ ] **Step 5: Run formatting check**

Run: `ruff format --check src/ tests/`
Expected: All files formatted correctly

- [ ] **Step 6: Commit if any formatting needed**

```bash
# If formatting was needed:
ruff format src/ tests/
git add -u
git commit -m "style: apply ruff formatting

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Phase 1 Complete

**Deliverables:**
- ✅ Project structure with pyproject.toml
- ✅ Custom exception hierarchy
- ✅ Configuration management with security validation
- ✅ Structured logging with structlog
- ✅ XXLJobClient with authentication and retry
- ✅ >80% test coverage
- ✅ Type checking passes
- ✅ Linting passes

**Next Phase:** Phase 2 - Basic MCP Tools (list/get/create/update/delete/start/stop jobs)

