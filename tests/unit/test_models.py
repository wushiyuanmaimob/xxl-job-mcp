"""Tests for Pydantic models."""

from datetime import datetime, timezone

import pytest

from xxl_job_mcp.models import JobInfo


def test_job_info_basic_fields():
    """Test JobInfo model with basic required fields."""
    data = {
        "id": 1,
        "jobGroup": 2,
        "jobDesc": "Test Job",
        "author": "admin",
        "alarmEmail": "admin@example.com",
        "scheduleType": "CRON",
        "scheduleConf": "0 0 * * * ?",
        "misfireStrategy": "DO_NOTHING",
        "executorRouteStrategy": "FIRST",
        "executorHandler": "testHandler",
        "executorParam": "",
        "executorBlockStrategy": "SERIAL_EXECUTION",
        "executorTimeout": 0,
        "executorFailRetryCount": 0,
        "glueType": "BEAN",
        "glueSource": "",
        "glueRemark": "GLUE代码初始化",
        "addTime": 1609459200000,  # 2021-01-01 00:00:00 UTC
        "updateTime": 1609545600000,  # 2021-01-02 00:00:00 UTC
        "triggerStatus": 1,
        "triggerLastTime": 0,
        "triggerNextTime": 0,
    }

    job = JobInfo(**data)

    assert job.id == 1
    assert job.job_group == 2
    assert job.job_desc == "Test Job"
    assert job.author == "admin"
    assert job.schedule_type == "CRON"
    assert job.schedule_conf == "0 0 * * * ?"
    assert job.executor_handler == "testHandler"
    assert job.trigger_status == 1


def test_job_info_timestamp_conversion():
    """Test that millisecond timestamps are converted to UTC datetime."""
    data = {
        "id": 1,
        "jobGroup": 2,
        "jobDesc": "Test Job",
        "author": "admin",
        "alarmEmail": "admin@example.com",
        "scheduleType": "CRON",
        "scheduleConf": "0 0 * * * ?",
        "misfireStrategy": "DO_NOTHING",
        "executorRouteStrategy": "FIRST",
        "executorHandler": "testHandler",
        "executorParam": "",
        "executorBlockStrategy": "SERIAL_EXECUTION",
        "executorTimeout": 0,
        "executorFailRetryCount": 0,
        "glueType": "BEAN",
        "glueSource": "",
        "glueRemark": "GLUE代码初始化",
        "addTime": 1609459200000,  # 2021-01-01 00:00:00 UTC
        "updateTime": 1609545600000,  # 2021-01-02 00:00:00 UTC
        "triggerStatus": 1,
        "triggerLastTime": 1609632000000,  # 2021-01-03 00:00:00 UTC
        "triggerNextTime": 1609718400000,  # 2021-01-04 00:00:00 UTC
    }

    job = JobInfo(**data)

    # Check that timestamps are converted to datetime objects
    assert isinstance(job.add_time, datetime)
    assert isinstance(job.update_time, datetime)
    assert isinstance(job.trigger_last_time, datetime)
    assert isinstance(job.trigger_next_time, datetime)

    # Check that timestamps are in UTC
    assert job.add_time.tzinfo == timezone.utc
    assert job.update_time.tzinfo == timezone.utc
    assert job.trigger_last_time.tzinfo == timezone.utc
    assert job.trigger_next_time.tzinfo == timezone.utc

    # Check actual values
    assert job.add_time == datetime(2021, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert job.update_time == datetime(2021, 1, 2, 0, 0, 0, tzinfo=timezone.utc)
    assert job.trigger_last_time == datetime(2021, 1, 3, 0, 0, 0, tzinfo=timezone.utc)
    assert job.trigger_next_time == datetime(2021, 1, 4, 0, 0, 0, tzinfo=timezone.utc)


def test_job_info_zero_timestamp():
    """Test that zero timestamps are converted to None."""
    data = {
        "id": 1,
        "jobGroup": 2,
        "jobDesc": "Test Job",
        "author": "admin",
        "alarmEmail": "admin@example.com",
        "scheduleType": "CRON",
        "scheduleConf": "0 0 * * * ?",
        "misfireStrategy": "DO_NOTHING",
        "executorRouteStrategy": "FIRST",
        "executorHandler": "testHandler",
        "executorParam": "",
        "executorBlockStrategy": "SERIAL_EXECUTION",
        "executorTimeout": 0,
        "executorFailRetryCount": 0,
        "glueType": "BEAN",
        "glueSource": "",
        "glueRemark": "GLUE代码初始化",
        "addTime": 1609459200000,
        "updateTime": 1609545600000,
        "triggerStatus": 0,
        "triggerLastTime": 0,  # Zero means no trigger yet
        "triggerNextTime": 0,  # Zero means no next trigger
    }

    job = JobInfo(**data)

    # Zero timestamps should be None
    assert job.trigger_last_time is None
    assert job.trigger_next_time is None

    # Non-zero timestamps should still work
    assert job.add_time == datetime(2021, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert job.update_time == datetime(2021, 1, 2, 0, 0, 0, tzinfo=timezone.utc)
