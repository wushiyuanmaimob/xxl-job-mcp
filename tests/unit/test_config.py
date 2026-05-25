"""Tests for configuration management."""
import os
import tempfile
from pathlib import Path
import pytest
import yaml
from xxl_job_mcp.config import XXLJobConfig, load_config, validate_config_file
from xxl_job_mcp.exceptions import ValidationError


def test_config_model_with_password():
    """Test XXLJobConfig with password."""
    config = XXLJobConfig(
        base_url="http://localhost:8080/xxl-job-admin",
        username="admin",
        password="123456",
    )
    assert config.base_url == "http://localhost:8080/xxl-job-admin"
    assert config.username == "admin"
    assert config.password == "123456"
    assert config.access_token is None
    assert config.timeout == 30
    assert config.max_retries == 3


def test_config_model_with_access_token():
    """Test XXLJobConfig with access_token."""
    config = XXLJobConfig(
        base_url="http://localhost:8080/xxl-job-admin",
        username="admin",
        access_token="token123",
    )
    assert config.access_token == "token123"
    assert config.password is None


def test_config_model_requires_auth():
    """Test XXLJobConfig requires password or access_token."""
    with pytest.raises(ValueError, match="必须提供 password 或 access_token"):
        XXLJobConfig(
            base_url="http://localhost:8080/xxl-job-admin",
            username="admin",
        )


def test_load_config_from_env_vars(monkeypatch):
    """Test loading config from environment variables."""
    monkeypatch.setenv("XXL_JOB_BASE_URL", "http://test:8080/xxl-job-admin")
    monkeypatch.setenv("XXL_JOB_USERNAME", "testuser")
    monkeypatch.setenv("XXL_JOB_PASSWORD", "testpass")

    config = load_config()
    assert config.base_url == "http://test:8080/xxl-job-admin"
    assert config.username == "testuser"
    assert config.password == "testpass"


def test_load_config_from_yaml_file(tmp_path):
    """Test loading config from YAML file."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_data = {
        "base_url": "http://yaml:8080/xxl-job-admin",
        "username": "yamluser",
        "password": "yamlpass",
        "timeout": 60,
    }
    config_file.write_text(yaml.dump(config_data))
    config_file.chmod(0o600)

    config = load_config(config_file)
    assert config.base_url == "http://yaml:8080/xxl-job-admin"
    assert config.username == "yamluser"
    assert config.timeout == 60


def test_env_vars_override_yaml(tmp_path, monkeypatch):
    """Test environment variables take precedence over YAML."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_data = {
        "base_url": "http://yaml:8080/xxl-job-admin",
        "username": "yamluser",
        "password": "yamlpass",
    }
    config_file.write_text(yaml.dump(config_data))
    config_file.chmod(0o600)

    monkeypatch.setenv("XXL_JOB_USERNAME", "envuser")
    monkeypatch.setenv("XXL_JOB_PASSWORD", "envpass")

    config = load_config(config_file)
    assert config.username == "envuser"
    assert config.password == "envpass"
    assert config.base_url == "http://yaml:8080/xxl-job-admin"


def test_validate_config_file_permissions_too_open(tmp_path):
    """Test validation fails for overly permissive file."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_file.write_text("base_url: http://test:8080")
    config_file.chmod(0o644)  # group/other can read

    with pytest.raises(ValidationError, match="权限过于宽松"):
        validate_config_file(config_file)


def test_validate_config_file_nonexistent():
    """Test validation passes for nonexistent file."""
    validate_config_file(Path("/nonexistent/file.yaml"))  # Should not raise


def test_validate_config_file_warns_plaintext_password(tmp_path, caplog):
    """Test warning for plaintext password without access_token."""
    config_file = tmp_path / ".xxl-job-mcp.yaml"
    config_data = {
        "base_url": "http://test:8080",
        "username": "admin",
        "password": "123456",
    }
    config_file.write_text(yaml.dump(config_data))
    config_file.chmod(0o600)

    validate_config_file(config_file)
    assert "明文密码" in caplog.text
