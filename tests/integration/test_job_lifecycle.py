"""Integration tests for full job lifecycle."""

import pytest


@pytest.mark.asyncio
async def test_full_job_lifecycle(xxl_client):
    """Test create → start → stop → delete job lifecycle."""
    # Create job
    job_id = await xxl_client.create_job(
        job_group=1,
        job_desc="集成测试任务",
        author="test",
        schedule_type="CRON",
        schedule_conf="0 0 * * * ?",
        executor_handler="testHandler",
        executor_block_strategy="SERIAL_EXECUTION",
        glue_type="BEAN",
    )
    assert job_id > 0

    # Get job
    job = await xxl_client.get_job(job_id)
    assert job.id == job_id
    assert job.job_desc == "集成测试任务"
    assert job.trigger_status == 0  # Initially stopped

    # Start job
    success = await xxl_client.start_job(job_id)
    assert success is True

    # Verify started
    job = await xxl_client.get_job(job_id)
    assert job.trigger_status == 1

    # Stop job
    success = await xxl_client.stop_job(job_id)
    assert success is True

    # Verify stopped
    job = await xxl_client.get_job(job_id)
    assert job.trigger_status == 0

    # Delete job
    success = await xxl_client.delete_job(job_id)
    assert success is True

    # Verify deleted (should raise or return None)
    with pytest.raises(Exception):
        await xxl_client.get_job(job_id)
