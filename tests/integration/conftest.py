"""Integration test fixtures."""
import asyncio
import subprocess
import time
import pytest
import httpx


@pytest.fixture(scope="session")
def docker_compose_file():
    """Path to docker-compose test file."""
    return "docker-compose.test.yml"


@pytest.fixture(scope="session")
def xxl_job_service(docker_compose_file):
    """Start XXL-Job service via docker-compose."""
    # Start services
    subprocess.run(
        ["docker", "compose", "-f", docker_compose_file, "up", "-d"],
        check=True,
    )

    # Wait for XXL-Job to be healthy
    max_wait = 120
    start = time.time()
    while time.time() - start < max_wait:
        try:
            response = httpx.get("http://localhost:8081/xxl-job-admin", follow_redirects=True)
            if response.status_code == 200:
                break
        except Exception:
            pass
        time.sleep(2)
    else:
        raise TimeoutError("XXL-Job did not start in time")

    yield "http://localhost:8081/xxl-job-admin"

    # Cleanup
    subprocess.run(
        ["docker", "compose", "-f", docker_compose_file, "down", "-v"],
        check=True,
    )


@pytest.fixture
async def xxl_client(xxl_job_service):
    """Authenticated XXL-Job client."""
    from xxl_job_mcp.client import XXLJobClient
    from xxl_job_mcp.config import XXLJobConfig

    config = XXLJobConfig(
        base_url=xxl_job_service,
        username="admin",
        password="123456",
    )
    client = XXLJobClient(config)
    await client.login()
    return client
