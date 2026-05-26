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

    async def list_jobs(
        self,
        group_id: int | None = None,
        executor_handler: str | None = None,
        trigger_status: int | None = None,
        page: int = 1,
        size: int = 20,
    ) -> list["JobInfo"]:
        """List jobs with filters.

        Args:
            group_id: Filter by job group ID
            executor_handler: Filter by executor handler
            trigger_status: Filter by trigger status (0=stopped, 1=running)
            page: Page number (1-indexed)
            size: Page size

        Returns:
            List of JobInfo objects
        """
        from xxl_job_mcp.models import JobInfo

        params = {
            "start": (page - 1) * size,
            "length": size,
        }
        if group_id is not None:
            params["jobGroup"] = group_id
        if executor_handler is not None:
            params["executorHandler"] = executor_handler
        if trigger_status is not None:
            params["triggerStatus"] = trigger_status

        result = await self._api_call("GET", "/jobinfo/pageList", params=params)

        jobs_data = result.get("data", [])
        return [
            JobInfo(
                id=job["id"],
                job_group=job["jobGroup"],
                job_desc=job["jobDesc"],
                author=job["author"],
                schedule_type=job["scheduleType"],
                schedule_conf=job["scheduleConf"],
                executor_handler=job["executorHandler"],
                executor_param=job.get("executorParam"),
                executor_block_strategy=job["executorBlockStrategy"],
                executor_timeout=job.get("executorTimeout", 0),
                executor_fail_retry_count=job.get("executorFailRetryCount", 0),
                glue_type=job["glueType"],
                glue_source=job.get("glueSource"),
                glue_remark=job.get("glueRemark"),
                trigger_status=job["triggerStatus"],
                trigger_last_time=job.get("triggerLastTime", 0),
                trigger_next_time=job.get("triggerNextTime", 0),
            )
            for job in jobs_data
        ]

    async def get_job(self, job_id: int) -> "JobInfo":
        """Get job by ID.

        Args:
            job_id: Job ID

        Returns:
            JobInfo object
        """
        from xxl_job_mcp.models import JobInfo

        result = await self._api_call("GET", "/jobinfo/info", params={"id": job_id})

        return JobInfo(
            id=result["id"],
            job_group=result["jobGroup"],
            job_desc=result["jobDesc"],
            author=result["author"],
            schedule_type=result["scheduleType"],
            schedule_conf=result["scheduleConf"],
            executor_handler=result["executorHandler"],
            executor_param=result.get("executorParam"),
            executor_block_strategy=result["executorBlockStrategy"],
            executor_timeout=result.get("executorTimeout", 0),
            executor_fail_retry_count=result.get("executorFailRetryCount", 0),
            glue_type=result["glueType"],
            glue_source=result.get("glueSource"),
            glue_remark=result.get("glueRemark"),
            trigger_status=result["triggerStatus"],
            trigger_last_time=result.get("triggerLastTime", 0),
            trigger_next_time=result.get("triggerNextTime", 0),
        )

    async def create_job(self, **params: Any) -> int:
        """Create a new job.

        Args:
            **params: Job parameters (job_group, job_desc, author, etc.)

        Returns:
            Created job ID
        """
        # Convert snake_case to camelCase for API
        data = {
            "jobGroup": params.get("job_group"),
            "jobDesc": params.get("job_desc"),
            "author": params.get("author"),
            "scheduleType": params.get("schedule_type"),
            "scheduleConf": params.get("schedule_conf"),
            "executorHandler": params.get("executor_handler"),
            "executorParam": params.get("executor_param", ""),
            "executorBlockStrategy": params.get("executor_block_strategy", "SERIAL_EXECUTION"),
            "executorTimeout": params.get("executor_timeout", 0),
            "executorFailRetryCount": params.get("executor_fail_retry_count", 0),
            "glueType": params.get("glue_type", "BEAN"),
            "glueSource": params.get("glue_source", ""),
            "glueRemark": params.get("glue_remark", "GLUE代码初始化"),
        }

        result = await self._api_call("POST", "/jobinfo/add", data=data)
        return int(result)

    async def update_job(self, job_id: int, **updates: Any) -> bool:
        """Update an existing job.

        Args:
            job_id: Job ID
            **updates: Fields to update

        Returns:
            True on success
        """
        # Get current job data first
        job = await self.get_job(job_id)

        # Build update data with current values as defaults
        data = {
            "id": job_id,
            "jobGroup": updates.get("job_group", job.job_group),
            "jobDesc": updates.get("job_desc", job.job_desc),
            "author": updates.get("author", job.author),
            "scheduleType": updates.get("schedule_type", job.schedule_type),
            "scheduleConf": updates.get("schedule_conf", job.schedule_conf),
            "executorHandler": updates.get("executor_handler", job.executor_handler),
            "executorParam": updates.get("executor_param", job.executor_param or ""),
            "executorBlockStrategy": updates.get("executor_block_strategy", job.executor_block_strategy),
            "executorTimeout": updates.get("executor_timeout", job.executor_timeout),
            "executorFailRetryCount": updates.get("executor_fail_retry_count", job.executor_fail_retry_count),
            "glueType": updates.get("glue_type", job.glue_type),
            "glueSource": updates.get("glue_source", job.glue_source or ""),
            "glueRemark": updates.get("glue_remark", job.glue_remark or "GLUE代码初始化"),
        }

        await self._api_call("POST", "/jobinfo/update", data=data)
        return True

    async def delete_job(self, job_id: int) -> bool:
        """Delete a job.

        Args:
            job_id: Job ID

        Returns:
            True on success
        """
        await self._api_call("POST", "/jobinfo/remove", data={"id": job_id})
        return True

    async def start_job(self, job_id: int) -> bool:
        """Start a job.

        Args:
            job_id: Job ID

        Returns:
            True on success
        """
        await self._api_call("POST", "/jobinfo/start", data={"id": job_id})
        return True

    async def stop_job(self, job_id: int) -> bool:
        """Stop a job.

        Args:
            job_id: Job ID

        Returns:
            True on success
        """
        await self._api_call("POST", "/jobinfo/stop", data={"id": job_id})
        return True
