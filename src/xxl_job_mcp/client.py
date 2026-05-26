"""XXL-Job API client with authentication and retry logic."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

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

if TYPE_CHECKING:
    from xxl_job_mcp.models import JobInfo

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

        if not self._cookies:
            await self.login()

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                response = await client.request(method, url, cookies=self._cookies, **kwargs)
                result = response.json()

                # Check if response has 'code' field (standard XXL-Job API response)
                if "code" in result and result.get("code") != 200:
                    raise APIError(
                        result.get("code", 500),
                        result.get("msg", "API调用失败"),
                    )

                # For standard API responses, return content; for DataTables responses, return as-is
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
    ) -> list[JobInfo]:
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

        # XXL-Job Admin requires jobGroup and triggerStatus as primitive int.
        # Use -1 as sentinel for "all" when filter not specified.
        params: dict[str, Any] = {
            "jobGroup": group_id if group_id is not None else -1,
            "triggerStatus": trigger_status if trigger_status is not None else -1,
            "executorHandler": executor_handler if executor_handler is not None else "",
            "jobDesc": "",
            "author": "",
            "start": (page - 1) * size,
            "length": size,
        }

        result = await self._api_call("POST", "/jobinfo/pageList", data=params)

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

    async def get_job(self, job_id: int) -> JobInfo:
        """Get job by ID.

        Args:
            job_id: Job ID

        Returns:
            JobInfo object
        """
        from xxl_job_mcp.models import JobInfo

        result = await self._api_call(
            "POST",
            "/jobinfo/pageList",
            data={
                "jobGroup": -1,  # -1 means all groups
                "triggerStatus": -1,  # -1 means all statuses
                "jobDesc": "",
                "executorHandler": "",
                "author": "",
                "start": 0,
                "length": 1000,
            },
        )

        # Extract job from paginated response
        jobs_data = result.get("data", [])
        job_data = None
        for job in jobs_data:
            if job["id"] == job_id:
                job_data = job
                break

        if not job_data:
            raise APIError(404, f"Job {job_id} not found")

        return JobInfo(
            id=job_data["id"],
            job_group=job_data["jobGroup"],
            job_desc=job_data["jobDesc"],
            author=job_data["author"],
            schedule_type=job_data["scheduleType"],
            schedule_conf=job_data["scheduleConf"],
            executor_handler=job_data["executorHandler"],
            executor_param=job_data.get("executorParam"),
            executor_block_strategy=job_data["executorBlockStrategy"],
            executor_timeout=job_data.get("executorTimeout", 0),
            executor_fail_retry_count=job_data.get("executorFailRetryCount", 0),
            glue_type=job_data["glueType"],
            glue_source=job_data.get("glueSource"),
            glue_remark=job_data.get("glueRemark"),
            trigger_status=job_data["triggerStatus"],
            trigger_last_time=job_data.get("triggerLastTime", 0),
            trigger_next_time=job_data.get("triggerNextTime", 0),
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
            "misfireStrategy": params.get("misfire_strategy", "DO_NOTHING"),
            "executorRouteStrategy": params.get("executor_route_strategy", "FIRST"),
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
        # API returns job_id directly in content field
        if isinstance(result, int):
            return result
        elif isinstance(result, str):
            return int(result)
        else:
            # Fallback: try to extract from dict
            raise APIError(500, f"Unexpected response type: {type(result)}")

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
            "executorBlockStrategy": updates.get(
                "executor_block_strategy", job.executor_block_strategy
            ),
            "executorTimeout": updates.get("executor_timeout", job.executor_timeout),
            "executorFailRetryCount": updates.get(
                "executor_fail_retry_count", job.executor_fail_retry_count
            ),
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
