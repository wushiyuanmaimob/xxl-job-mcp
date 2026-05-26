"""Tests for XXLJobClient job CRUD methods."""

from unittest.mock import MagicMock, patch

import pytest

from xxl_job_mcp.client import XXLJobClient
from xxl_job_mcp.config import XXLJobConfig
from xxl_job_mcp.models import JobInfo


@pytest.fixture
def config():
    """Sample config for testing."""
    return XXLJobConfig(
        base_url="http://localhost:8080/xxl-job-admin",
        username="admin",
        password="123456",
    )


@pytest.mark.asyncio
async def test_list_jobs_success(config):
    """Test list_jobs returns JobInfo list."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": {
            "data": [
                {
                    "id": 1,
                    "jobGroup": 1,
                    "jobDesc": "测试任务",
                    "author": "admin",
                    "scheduleType": "CRON",
                    "scheduleConf": "0 0 * * * ?",
                    "executorHandler": "testHandler",
                    "executorBlockStrategy": "SERIAL_EXECUTION",
                    "glueType": "BEAN",
                    "triggerStatus": 1,
                    "triggerLastTime": 0,
                    "triggerNextTime": 0,
                }
            ],
            "recordsTotal": 1,
        },
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response):
        jobs = await client.list_jobs(group_id=1, page=1, size=20)

    assert len(jobs) == 1
    assert isinstance(jobs[0], JobInfo)
    assert jobs[0].id == 1
    assert jobs[0].job_desc == "测试任务"


@pytest.mark.asyncio
async def test_list_jobs_uses_post_with_sentinels(config):
    """Real XXL-Job Admin requires triggerStatus/jobGroup as primitive int via POST."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": {"data": [], "recordsTotal": 0},
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response) as mock_req:
        await client.list_jobs(page=1, size=10)  # no filters

    call_args = mock_req.call_args
    assert call_args.args[0] == "POST"
    sent = call_args.kwargs["data"]
    assert sent["jobGroup"] == -1
    assert sent["triggerStatus"] == -1
    assert sent["executorHandler"] == ""
    assert sent["start"] == 0
    assert sent["length"] == 10


@pytest.mark.asyncio
async def test_api_call_auto_logs_in_when_no_cookies(config):
    """_api_call should call login() when cookies are empty."""
    client = XXLJobClient(config)
    assert not client._cookies

    login_response = MagicMock()
    login_response.json.return_value = {"code": 200}
    login_response.cookies = {"XXL_JOB_LOGIN_IDENTITY": "auto"}

    api_response = MagicMock()
    api_response.json.return_value = {
        "code": 200,
        "content": {"data": [], "recordsTotal": 0},
    }

    with (
        patch("httpx.AsyncClient.post", return_value=login_response) as mock_login,
        patch("httpx.AsyncClient.request", return_value=api_response),
    ):
        await client.list_jobs(page=1, size=5)

    mock_login.assert_called_once()
    assert client._cookies == {"XXL_JOB_LOGIN_IDENTITY": "auto"}


@pytest.mark.asyncio
async def test_get_job_success(config):
    """Test get_job returns single JobInfo."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": {
            "data": [
                {
                    "id": 1,
                    "jobGroup": 1,
                    "jobDesc": "测试任务",
                    "author": "admin",
                    "scheduleType": "CRON",
                    "scheduleConf": "0 0 * * * ?",
                    "executorHandler": "testHandler",
                    "executorBlockStrategy": "SERIAL_EXECUTION",
                    "glueType": "BEAN",
                    "triggerStatus": 1,
                    "triggerLastTime": 0,
                    "triggerNextTime": 0,
                }
            ],
        },
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response):
        job = await client.get_job(job_id=1)

    assert isinstance(job, JobInfo)
    assert job.id == 1
    assert job.job_desc == "测试任务"


@pytest.mark.asyncio
async def test_create_job_success(config):
    """Test create_job returns job_id."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": 123,
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response):
        job_id = await client.create_job(
            job_group=1,
            job_desc="新任务",
            author="admin",
            schedule_type="CRON",
            schedule_conf="0 0 * * * ?",
            executor_handler="testHandler",
            executor_block_strategy="SERIAL_EXECUTION",
            glue_type="BEAN",
        )

    assert job_id == 123


@pytest.mark.asyncio
async def test_update_job_success(config):
    """Test update_job returns True on success."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    # Mock get_job response (called internally by update_job)
    mock_get_response = MagicMock()
    mock_get_response.status_code = 200
    mock_get_response.json.return_value = {
        "code": 200,
        "content": {
            "data": [
                {
                    "id": 1,
                    "jobGroup": 1,
                    "jobDesc": "测试任务",
                    "author": "admin",
                    "scheduleType": "CRON",
                    "scheduleConf": "0 0 * * * ?",
                    "executorHandler": "testHandler",
                    "executorBlockStrategy": "SERIAL_EXECUTION",
                    "glueType": "BEAN",
                    "triggerStatus": 1,
                    "triggerLastTime": 0,
                    "triggerNextTime": 0,
                }
            ],
        },
    }

    # Mock update response
    mock_update_response = MagicMock()
    mock_update_response.status_code = 200
    mock_update_response.json.return_value = {
        "code": 200,
        "content": None,
    }

    with patch("httpx.AsyncClient.request", side_effect=[mock_get_response, mock_update_response]):
        success = await client.update_job(job_id=1, job_desc="更新后的任务")

    assert success is True


@pytest.mark.asyncio
async def test_delete_job_success(config):
    """Test delete_job returns True on success."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": None,
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response):
        success = await client.delete_job(job_id=1)

    assert success is True


@pytest.mark.asyncio
async def test_start_job_success(config):
    """Test start_job returns True on success."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": None,
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response):
        success = await client.start_job(job_id=1)

    assert success is True


@pytest.mark.asyncio
async def test_stop_job_success(config):
    """Test stop_job returns True on success."""
    client = XXLJobClient(config)
    client._cookies = {"XXL_JOB_LOGIN_IDENTITY": "test_cookie"}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 200,
        "content": None,
    }

    with patch("httpx.AsyncClient.request", return_value=mock_response):
        success = await client.stop_job(job_id=1)

    assert success is True
