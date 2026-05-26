"""Job management MCP tools."""

from typing import Any

from xxl_job_mcp.client import XXLJobClient
from xxl_job_mcp.config import load_config
from xxl_job_mcp.confirmation import ConfirmationManager

# Global instances
_client: XXLJobClient | None = None
_confirmation_manager = ConfirmationManager()


def get_client() -> XXLJobClient:
    """Get or create XXLJobClient singleton."""
    global _client
    if _client is None:
        config = load_config()
        _client = XXLJobClient(config)
    return _client


async def list_jobs_tool(
    group_id: int | None = None,
    executor_handler: str | None = None,
    trigger_status: int | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    """List jobs with filters.

    Args:
        group_id: Filter by job group ID
        executor_handler: Filter by executor handler
        trigger_status: Filter by trigger status (0=stopped, 1=running)
        page: Page number (1-indexed)
        size: Page size

    Returns:
        Dict with jobs list and total count
    """
    client = get_client()
    jobs = await client.list_jobs(
        group_id=group_id,
        executor_handler=executor_handler,
        trigger_status=trigger_status,
        page=page,
        size=size,
    )

    return {
        "jobs": [job.model_dump(mode="json") for job in jobs],
        "total": len(jobs),
        "page": page,
        "size": size,
    }


async def get_job_tool(job_id: int) -> dict[str, Any]:
    """Get job by ID.

    Args:
        job_id: Job ID

    Returns:
        Job dict
    """
    client = get_client()
    job = await client.get_job(job_id)
    result: dict[str, Any] = job.model_dump(mode="json")
    return result


async def create_job_tool(**params: Any) -> dict[str, Any]:
    """Create a new job.

    Args:
        **params: Job parameters (job_group, job_desc, author, etc.)

    Returns:
        Dict with created job_id
    """
    client = get_client()
    job_id = await client.create_job(**params)
    return {"job_id": job_id}


async def update_job_tool(job_id: int, **updates: Any) -> dict[str, Any]:
    """Update an existing job.

    Args:
        job_id: Job ID
        **updates: Fields to update

    Returns:
        Dict with success status
    """
    client = get_client()
    success = await client.update_job(job_id, **updates)
    return {"success": success}


async def delete_job_tool(job_id: int, confirmation_token: str | None = None) -> dict[str, Any]:
    """Delete a job (two-phase confirmation).

    Args:
        job_id: Job ID
        confirmation_token: Confirmation token from first call

    Returns:
        First call: Dict with confirmation_token and preview
        Second call: Dict with success status
    """
    client = get_client()

    if confirmation_token is None:
        # First call: generate token and return preview
        job = await client.get_job(job_id)
        preview = job.model_dump(mode="json")
        token = _confirmation_manager.generate_token("delete_job", job_id, preview)
        return {"confirmation_token": token, "preview": preview}
    else:
        # Second call: verify token and execute
        _confirmation_manager.verify_token(confirmation_token)
        success = await client.delete_job(job_id)
        return {"success": success}


async def start_job_tool(job_id: int) -> dict[str, Any]:
    """Start a job.

    Args:
        job_id: Job ID

    Returns:
        Dict with success status
    """
    client = get_client()
    success = await client.start_job(job_id)
    return {"success": success}


async def stop_job_tool(job_id: int, confirmation_token: str | None = None) -> dict[str, Any]:
    """Stop a job (two-phase confirmation).

    Args:
        job_id: Job ID
        confirmation_token: Confirmation token from first call

    Returns:
        First call: Dict with confirmation_token and preview
        Second call: Dict with success status
    """
    client = get_client()

    if confirmation_token is None:
        # First call: generate token and return preview
        job = await client.get_job(job_id)
        preview = job.model_dump(mode="json")
        token = _confirmation_manager.generate_token("stop_job", job_id, preview)
        return {"confirmation_token": token, "preview": preview}
    else:
        # Second call: verify token and execute
        _confirmation_manager.verify_token(confirmation_token)
        success = await client.stop_job(job_id)
        return {"success": success}
