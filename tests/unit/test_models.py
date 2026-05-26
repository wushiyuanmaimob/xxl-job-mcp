"""Tests for Pydantic data models."""
from datetime import datetime, timezone
import pytest
from xxl_job_mcp.models import JobInfo


def test_job_info_basic_fields():
    """Test JobInfo with basic required fields."""
    job = JobInfo(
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
    )
    assert job.id == 1
    assert job.job_desc == "测试任务"
    assert job.trigger_status == 1


def test_job_info_timestamp_parsing():
    """Test timestamp fields parse milliseconds to UTC datetime."""
    job = JobInfo(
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
        trigger_last_time=1716624000000,  # 2024-05-25 10:00:00 UTC
        trigger_next_time=1716627600000,  # 2024-05-25 11:00:00 UTC
    )
    assert job.trigger_last_time == datetime(2024, 5, 25, 8, 0, 0, tzinfo=timezone.utc)
    assert job.trigger_next_time == datetime(2024, 5, 25, 9, 0, 0, tzinfo=timezone.utc)


def test_job_info_zero_timestamp_becomes_none():
    """Test zero timestamp converts to None."""
    job = JobInfo(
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
        trigger_last_time=0,
        trigger_next_time=0,
    )
    assert job.trigger_last_time is None
    assert job.trigger_next_time is None


def test_job_info_datetime_serialization():
    """Test datetime fields serialize to millisecond timestamps."""
    job = JobInfo(
        id=1,
        job_group=1,
        job_desc="测试任务",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        trigger_status=1,
        trigger_last_time=datetime(2024, 5, 25, 8, 0, 0, tzinfo=timezone.utc),
        trigger_next_time=datetime(2024, 5, 25, 9, 0, 0, tzinfo=timezone.utc),
    )

    # Serialize to dict
    data = job.model_dump(mode="json")

    # Check timestamps serialized to milliseconds
    assert data["trigger_last_time"] == 1716624000000
    assert data["trigger_next_time"] == 1716627600000

    # Check None serializes to 0
    job_no_time = JobInfo(
        id=2,
        job_group=1,
        job_desc="测试任务2",
        author="admin",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        trigger_status=0,
    )
    data_no_time = job_no_time.model_dump(mode="json")
    assert data_no_time["trigger_last_time"] == 0
    assert data_no_time["trigger_next_time"] == 0
