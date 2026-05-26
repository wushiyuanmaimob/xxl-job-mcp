"""Pydantic models for XXL-Job data structures."""

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, field_serializer, field_validator


class JobInfo(BaseModel):
    """Job information model."""

    id: int
    job_group: int
    job_desc: str
    author: str
    schedule_type: str  # CRON | FIX_RATE
    schedule_conf: str
    executor_handler: str
    executor_param: str | None = None
    executor_block_strategy: str = "SERIAL_EXECUTION"
    executor_timeout: int = 0
    executor_fail_retry_count: int = 0
    glue_type: str = "BEAN"
    glue_source: str | None = None
    glue_remark: str | None = None
    trigger_status: int  # 0=stopped, 1=running
    trigger_last_time: datetime | None = None
    trigger_next_time: datetime | None = None

    @field_validator("trigger_last_time", "trigger_next_time", mode="before")
    @classmethod
    def parse_timestamp(cls, v: Any) -> datetime | None:
        """Parse millisecond timestamp to UTC datetime."""
        if v is None or v == 0:
            return None
        if isinstance(v, datetime):
            return v
        # XXL-Job returns millisecond timestamp
        return datetime.fromtimestamp(v / 1000, tz=timezone.utc)

    @field_serializer("trigger_last_time", "trigger_next_time")
    def serialize_datetime(self, dt: datetime | None) -> int:
        """Serialize datetime to millisecond timestamp."""
        if dt is None:
            return 0
        return int(dt.timestamp() * 1000)
