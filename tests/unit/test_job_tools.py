"""Tests for MCP job tools."""
from unittest.mock import AsyncMock, patch
import pytest
from xxl_job_mcp.tools.job_tools import (
    list_jobs_tool,
    get_job_tool,
    create_job_tool,
    update_job_tool,
    delete_job_tool,
    start_job_tool,
    stop_job_tool,
)
from xxl_job_mcp.models import JobInfo
from xxl_job_mcp.exceptions import ConfirmationError


@pytest.mark.asyncio
async def test_list_jobs_tool():
    """Test list_jobs tool returns formatted response."""
    mock_client = AsyncMock()
    mock_client.list_jobs.return_value = [
        JobInfo(
            id=1,
            job_group=1,
            job_desc="测试任务",
            author="admin",
            schedule_type="CRON",
            schedule_conf="0 0 * * * ?",
            executor_handler="testHandler",
            executor_block_strategy="SERIAL_EXECUTION",
            glue_type="BEAN",
            trigger_status=1,
            trigger_last_time=None,
            trigger_next_time=None,
        )
    ]

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await list_jobs_tool(group_id=1, page=1, size=20)

    assert "jobs" in result
    assert len(result["jobs"]) == 1
    assert result["jobs"][0]["id"] == 1
    assert result["total"] == 1


@pytest.mark.asyncio
async def test_get_job_tool():
    """Test get_job tool returns single job."""
    mock_client = AsyncMock()
    mock_client.get_job.return_value = JobInfo(
        id=1,
        job_group=1,
        job_desc="测试任务",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        executor_block_strategy="SERIAL_EXECUTION",
        glue_type="BEAN",
        trigger_status=1,
        trigger_last_time=None,
        trigger_next_time=None,
    )

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await get_job_tool(job_id=1)

    assert result["id"] == 1
    assert result["job_desc"] == "测试任务"
    mock_client.get_job.assert_called_once_with(1)


@pytest.mark.asyncio
async def test_create_job_tool():
    """Test create_job tool returns job_id."""
    mock_client = AsyncMock()
    mock_client.create_job.return_value = 123

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await create_job_tool(
            job_group=1,
            job_desc="新任务",
            author="admin",
            schedule_type="CRON",
            schedule_conf="0 0 * * * ?",
            executor_handler="testHandler",
        )

    assert result["job_id"] == 123
    mock_client.create_job.assert_called_once()


@pytest.mark.asyncio
async def test_update_job_tool():
    """Test update_job tool returns success."""
    mock_client = AsyncMock()
    mock_client.update_job.return_value = True

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await update_job_tool(job_id=1, job_desc="更新后的任务")

    assert result["success"] is True
    mock_client.update_job.assert_called_once_with(1, job_desc="更新后的任务")


@pytest.mark.asyncio
async def test_delete_job_tool_first_call():
    """Test delete_job tool first call returns confirmation token."""
    mock_client = AsyncMock()
    mock_client.get_job.return_value = JobInfo(
        id=1,
        job_group=1,
        job_desc="测试任务",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        executor_block_strategy="SERIAL_EXECUTION",
        glue_type="BEAN",
        trigger_status=0,
        trigger_last_time=None,
        trigger_next_time=None,
    )

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await delete_job_tool(job_id=1)

    assert "confirmation_token" in result
    assert "preview" in result
    assert result["preview"]["id"] == 1
    assert result["preview"]["job_desc"] == "测试任务"
    mock_client.get_job.assert_called_once_with(1)
    mock_client.delete_job.assert_not_called()


@pytest.mark.asyncio
async def test_delete_job_tool_second_call():
    """Test delete_job tool second call with token executes deletion."""
    mock_client = AsyncMock()
    mock_client.get_job.return_value = JobInfo(
        id=1,
        job_group=1,
        job_desc="测试任务",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        executor_block_strategy="SERIAL_EXECUTION",
        glue_type="BEAN",
        trigger_status=0,
        trigger_last_time=None,
        trigger_next_time=None,
    )
    mock_client.delete_job.return_value = True

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        # First call to get token
        first_result = await delete_job_tool(job_id=1)
        token = first_result["confirmation_token"]

        # Second call with token
        second_result = await delete_job_tool(job_id=1, confirmation_token=token)

    assert second_result["success"] is True
    mock_client.delete_job.assert_called_once_with(1)


@pytest.mark.asyncio
async def test_start_job_tool():
    """Test start_job tool returns success."""
    mock_client = AsyncMock()
    mock_client.start_job.return_value = True

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await start_job_tool(job_id=1)

    assert result["success"] is True
    mock_client.start_job.assert_called_once_with(1)


@pytest.mark.asyncio
async def test_stop_job_tool_first_call():
    """Test stop_job tool first call returns confirmation token."""
    mock_client = AsyncMock()
    mock_client.get_job.return_value = JobInfo(
        id=1,
        job_group=1,
        job_desc="测试任务",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        executor_block_strategy="SERIAL_EXECUTION",
        glue_type="BEAN",
        trigger_status=1,
        trigger_last_time=None,
        trigger_next_time=None,
    )

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        result = await stop_job_tool(job_id=1)

    assert "confirmation_token" in result
    assert "preview" in result
    assert result["preview"]["id"] == 1
    assert result["preview"]["job_desc"] == "测试任务"
    mock_client.get_job.assert_called_once_with(1)
    mock_client.stop_job.assert_not_called()


@pytest.mark.asyncio
async def test_stop_job_tool_second_call():
    """Test stop_job tool second call with token executes stop."""
    mock_client = AsyncMock()
    mock_client.get_job.return_value = JobInfo(
        id=1,
        job_group=1,
        job_desc="测试任务",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        executor_block_strategy="SERIAL_EXECUTION",
        glue_type="BEAN",
        trigger_status=1,
        trigger_last_time=None,
        trigger_next_time=None,
    )
    mock_client.stop_job.return_value = True

    with patch("xxl_job_mcp.tools.job_tools.get_client", return_value=mock_client):
        # First call to get token
        first_result = await stop_job_tool(job_id=1)
        token = first_result["confirmation_token"]

        # Second call with token
        second_result = await stop_job_tool(job_id=1, confirmation_token=token)

    assert second_result["success"] is True
    mock_client.stop_job.assert_called_once_with(1)
