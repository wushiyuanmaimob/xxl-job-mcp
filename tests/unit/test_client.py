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
