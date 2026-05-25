"""Configuration management for XXL-Job MCP server."""

import os
from pathlib import Path
from typing import Any

import structlog
import yaml
from pydantic import BaseModel, model_validator

from xxl_job_mcp.exceptions import ValidationError

logger = structlog.get_logger()


class XXLJobConfig(BaseModel):
    """Configuration for XXL-Job MCP server."""

    base_url: str
    username: str
    password: str | None = None
    access_token: str | None = None
    timeout: int = 30
    max_retries: int = 3
    slow_request_threshold_ms: int = 3000
    enable_metrics: bool = False

    @model_validator(mode="after")
    def check_auth(self) -> "XXLJobConfig":
        """Validate that either password or access_token is provided."""
        if not self.password and not self.access_token:
            raise ValueError("必须提供 password 或 access_token")
        return self


def validate_config_file(path: Path) -> None:
    """Validate configuration file security.

    Args:
        path: Path to configuration file

    Raises:
        ValidationError: If file permissions are too permissive
    """
    if not path.exists():
        return

    stat = path.stat()
    # Check file permissions (owner read/write only)
    if stat.st_mode & 0o077:  # group/other have any permission
        raise ValidationError(
            f"配置文件 {path} 权限过于宽松（当前 {oct(stat.st_mode)[-3:]}）\n"
            f"安全建议: chmod 600 {path}"
        )

    # Warn about plaintext passwords
    config = yaml.safe_load(path.read_text())
    if config.get("password") and not config.get("access_token"):
        logger.warning(
            "config_plaintext_password",
            path=str(path),
            message="配置文件包含明文密码。生产环境建议使用环境变量或 access_token",
        )


def load_config(config_path: Path | None = None) -> XXLJobConfig:
    """Load configuration from environment variables and YAML file.

    Priority (high to low):
    1. Environment variables
    2. User config file (~/.xxl-job-mcp.yaml)
    3. Current directory config file (./.xxl-job-mcp.yaml)

    Args:
        config_path: Optional explicit config file path

    Returns:
        XXLJobConfig instance

    Raises:
        ValidationError: If config file has insecure permissions
    """
    config_data: dict[str, Any] = {}

    # Load from YAML file
    if config_path:
        paths = [config_path]
    else:
        paths = [
            Path.home() / ".xxl-job-mcp.yaml",
            Path.cwd() / ".xxl-job-mcp.yaml",
        ]

    for path in paths:
        if path.exists():
            validate_config_file(path)
            config_data = yaml.safe_load(path.read_text())
            logger.info("config_loaded", path=str(path))
            break

    # Override with environment variables
    if base_url := os.getenv("XXL_JOB_BASE_URL"):
        config_data["base_url"] = base_url
    if username := os.getenv("XXL_JOB_USERNAME"):
        config_data["username"] = username
    if password := os.getenv("XXL_JOB_PASSWORD"):
        config_data["password"] = password
    if access_token := os.getenv("XXL_JOB_ACCESS_TOKEN"):
        config_data["access_token"] = access_token

    return XXLJobConfig(**config_data)
