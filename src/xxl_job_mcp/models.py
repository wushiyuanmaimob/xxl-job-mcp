"""Pydantic models for XXL-Job data structures."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class JobInfo(BaseModel):
    """Model representing an XXL-Job task.

    Maps XXL-Job API response fields to Python objects with proper type conversion.
    Timestamps from the API (in milliseconds) are converted to UTC datetime objects.
    """

    id: int
    job_group: int = Field(alias="jobGroup")
    job_desc: str = Field(alias="jobDesc")
    author: str
    alarm_email: str = Field(alias="alarmEmail")
    schedule_type: str = Field(alias="scheduleType")
    schedule_conf: str = Field(alias="scheduleConf")
    misfire_strategy: str = Field(alias="misfireStrategy")
    executor_route_strategy: str = Field(alias="executorRouteStrategy")
    executor_handler: str = Field(alias="executorHandler")
    executor_param: str = Field(alias="executorParam")
    executor_block_strategy: str = Field(alias="executorBlockStrategy")
    executor_timeout: int = Field(alias="executorTimeout")
    executor_fail_retry_count: int = Field(alias="executorFailRetryCount")
    glue_type: str = Field(alias="glueType")
    glue_source: str = Field(alias="glueSource")
    glue_remark: str = Field(alias="glueRemark")
    add_time: datetime = Field(alias="addTime")
    update_time: datetime = Field(alias="updateTime")
    trigger_status: int = Field(alias="triggerStatus")
    trigger_last_time: Optional[datetime] = Field(alias="triggerLastTime")
    trigger_next_time: Optional[datetime] = Field(alias="triggerNextTime")

    model_config = {"populate_by_name": True}

    @field_validator("add_time", "update_time", "trigger_last_time", "trigger_next_time", mode="before")
    @classmethod
    def parse_timestamp(cls, v: int) -> Optional[datetime]:
        """Convert millisecond timestamp to UTC datetime.

        Args:
            v: Timestamp in milliseconds since epoch, or 0 for null timestamps

        Returns:
            datetime object in UTC timezone, or None if timestamp is 0
        """
        if v == 0:
            return None
        return datetime.fromtimestamp(v / 1000, tz=timezone.utc)
