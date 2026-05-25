"""XXL-Job API client with authentication and retry logic."""

from typing import Any

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from xxl_job_mcp.config import XXLJobConfig
from xxl_job_mcp.exceptions import (
    APIError,
    AuthenticationError,
)
from xxl_job_mcp.exceptions import (
    ConnectionError as XXLConnectionError,
)
from xxl_job_mcp.exceptions import (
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
                    raise AuthenticationError(result.get("msg", "登录失败：未知错误"))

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
    async def _api_call(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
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
                response = await client.request(method, url, cookies=self._cookies, **kwargs)
                result = response.json()

                if result.get("code") != 200:
                    raise APIError(
                        result.get("code", 500),
                        result.get("msg", "API调用失败"),
                    )

                content: dict[str, Any] = result.get("content", result)
                return content

        except httpx.TimeoutException as e:
            raise XXLTimeoutError(f"请求超时: {e}") from e
        except httpx.ConnectError as e:
            raise XXLConnectionError(f"连接失败: {e}") from e
