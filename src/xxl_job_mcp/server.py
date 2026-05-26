"""FastMCP server for XXL-Job."""

from typing import Any

from fastmcp import FastMCP

from xxl_job_mcp.logging_config import configure_logging
from xxl_job_mcp.tools import job_tools

# Configure logging
configure_logging()

# Create MCP server
mcp = FastMCP("xxl-job-mcp")


@mcp.tool()
async def list_jobs(
    group_id: int | None = None,
    executor_handler: str | None = None,
    trigger_status: int | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    """List XXL-Job tasks with filters.

    所有时间字段均为 UTC 时区，AI 需根据用户所在时区进行转换展示。
    """
    return await job_tools.list_jobs_tool(
        group_id=group_id,
        executor_handler=executor_handler,
        trigger_status=trigger_status,
        page=page,
        size=size,
    )


@mcp.tool()
async def get_job(job_id: int) -> dict[str, Any]:
    """Get XXL-Job task by ID.

    所有时间字段均为 UTC 时区，AI 需根据用户所在时区进行转换展示。
    """
    return await job_tools.get_job_tool(job_id=job_id)


@mcp.tool()
async def create_job(
    job_group: int,
    job_desc: str,
    author: str,
    schedule_type: str,
    schedule_conf: str,
    executor_handler: str,
    executor_param: str | None = None,
    executor_block_strategy: str = "SERIAL_EXECUTION",
    executor_timeout: int = 0,
    executor_fail_retry_count: int = 0,
    glue_type: str = "BEAN",
    glue_source: str | None = None,
    glue_remark: str | None = None,
) -> dict[str, Any]:
    """Create a new XXL-Job task.

    Returns the created job ID.
    """
    return await job_tools.create_job_tool(
        job_group=job_group,
        job_desc=job_desc,
        author=author,
        schedule_type=schedule_type,
        schedule_conf=schedule_conf,
        executor_handler=executor_handler,
        executor_param=executor_param,
        executor_block_strategy=executor_block_strategy,
        executor_timeout=executor_timeout,
        executor_fail_retry_count=executor_fail_retry_count,
        glue_type=glue_type,
        glue_source=glue_source,
        glue_remark=glue_remark,
    )


@mcp.tool()
async def update_job(
    job_id: int,
    job_group: int | None = None,
    job_desc: str | None = None,
    author: str | None = None,
    schedule_type: str | None = None,
    schedule_conf: str | None = None,
    executor_handler: str | None = None,
    executor_param: str | None = None,
    executor_block_strategy: str | None = None,
    executor_timeout: int | None = None,
    executor_fail_retry_count: int | None = None,
    glue_type: str | None = None,
    glue_source: str | None = None,
    glue_remark: str | None = None,
) -> dict[str, Any]:
    """Update an existing XXL-Job task.

    Pass any fields you want to update. Only provided fields will be updated.
    """
    updates: dict[str, Any] = {}
    if job_group is not None:
        updates["job_group"] = job_group
    if job_desc is not None:
        updates["job_desc"] = job_desc
    if author is not None:
        updates["author"] = author
    if schedule_type is not None:
        updates["schedule_type"] = schedule_type
    if schedule_conf is not None:
        updates["schedule_conf"] = schedule_conf
    if executor_handler is not None:
        updates["executor_handler"] = executor_handler
    if executor_param is not None:
        updates["executor_param"] = executor_param
    if executor_block_strategy is not None:
        updates["executor_block_strategy"] = executor_block_strategy
    if executor_timeout is not None:
        updates["executor_timeout"] = executor_timeout
    if executor_fail_retry_count is not None:
        updates["executor_fail_retry_count"] = executor_fail_retry_count
    if glue_type is not None:
        updates["glue_type"] = glue_type
    if glue_source is not None:
        updates["glue_source"] = glue_source
    if glue_remark is not None:
        updates["glue_remark"] = glue_remark

    return await job_tools.update_job_tool(job_id=job_id, **updates)


@mcp.tool()
async def delete_job(job_id: int, confirmation_token: str | None = None) -> dict[str, Any]:
    """Delete an XXL-Job task (two-phase confirmation).

    First call without confirmation_token returns a token and preview.
    Second call with confirmation_token executes the deletion.
    """
    return await job_tools.delete_job_tool(job_id=job_id, confirmation_token=confirmation_token)


@mcp.tool()
async def start_job(job_id: int) -> dict[str, Any]:
    """Start an XXL-Job task (enable scheduling)."""
    return await job_tools.start_job_tool(job_id=job_id)


@mcp.tool()
async def stop_job(job_id: int, confirmation_token: str | None = None) -> dict[str, Any]:
    """Stop an XXL-Job task (two-phase confirmation).

    First call without confirmation_token returns a token and preview.
    Second call with confirmation_token executes the stop.
    """
    return await job_tools.stop_job_tool(job_id=job_id, confirmation_token=confirmation_token)


def main() -> None:
    """Entry point for xxl-job-mcp command."""
    mcp.run()


if __name__ == "__main__":
    main()
