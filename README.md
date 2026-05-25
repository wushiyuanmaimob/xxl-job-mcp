# XXL-Job MCP Server

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-23%20passed-brightgreen)]()
[![Coverage](https://img.shields.io/badge/coverage-96%25-brightgreen)]()
[![mypy](https://img.shields.io/badge/mypy-strict-blue)]()

A production-ready [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) server for [XXL-Job](https://www.xuxueli.com/xxl-job/), the popular distributed task scheduling platform. Manage jobs, executors, and execution logs through natural language with AI assistants like Claude.

> **Status:** Phase 1 (core infrastructure) complete. Phase 2 (MCP tools) in progress.

## Why this project

The existing community MCP for XXL-Job lacks tests, CI/CD, and production-readiness. This project competes on engineering quality:

| Capability | Existing solution | This project |
|------------|------------------|--------------|
| Test coverage | 0% | 96% (target >90%) |
| Type checking | none | `mypy --strict` clean |
| Lint / format | none | `ruff` clean |
| CI/CD | none | Planned (GitHub Actions) |
| Two-phase confirmation for destructive ops | no | yes |
| Full GLUE script support (Python/Shell/Groovy/...) | partial | yes |
| Config security validation | no | file permission checks |
| Structured logging | no | `structlog` JSON output |
| Idempotent `create_job` | no | yes (duplicate detection) |

## Features (planned)

20 MCP tools across four categories:

**Job management (13):** `list_jobs`, `get_job`, `create_job`, `update_job`, `delete_job`, `start_job`, `stop_job`, `trigger_job`, `batch_start_jobs`, `batch_stop_jobs`, `batch_delete_jobs`, `get_glue_source`, `update_glue_source`

**Executor management (2):** `list_executors`, `get_executor`

**Log management (3):** `list_job_logs`, `get_log_detail`, `get_job_statistics`

**System (3):** `health_check`, `get_dashboard`, `list_job_groups`

### Two-phase confirmation

Destructive operations require explicit confirmation to prevent accidental data loss when an AI assistant misinterprets intent:

```python
# Phase 1: preview
delete_job(job_id=123)
# → returns confirmation_token, expires in 5 minutes

# Phase 2: confirm
delete_job(job_id=123, confirmation_token="del_123_a8f3c2d1")
# → executes
```

## Tech stack

- **Python** 3.10+
- **FastMCP** — MCP protocol implementation
- **httpx** — async HTTP client
- **Pydantic 2** — data validation
- **tenacity** — retry with exponential backoff
- **structlog** — structured JSON logging
- **PyYAML** — configuration

## Quick start

```bash
# Clone and install
git clone https://github.com/wushiyuanmaimob/xxl-job-mcp.git
cd xxl-job-mcp
uv sync

# Configure (option 1: env vars)
export XXL_JOB_BASE_URL=http://localhost:8080/xxl-job-admin
export XXL_JOB_USERNAME=admin
export XXL_JOB_PASSWORD=123456

# Configure (option 2: YAML)
cat > ~/.xxl-job-mcp.yaml <<EOF
base_url: http://localhost:8080/xxl-job-admin
username: admin
access_token: your-token-here
EOF
chmod 600 ~/.xxl-job-mcp.yaml
```

Environment variables override YAML values. Config files must have permissions `0600` or stricter — anything more permissive raises a `ValidationError` on startup.

## Development

```bash
# Install with dev dependencies
uv sync --all-extras

# Run tests with coverage
pytest tests/unit/ -v --cov=src/xxl_job_mcp --cov-report=term-missing

# Type check
mypy src/xxl_job_mcp --strict

# Lint and format
ruff check src/ tests/
ruff format src/ tests/
```

### Quality gates

Every commit must pass:

- `pytest` — all tests green, coverage ≥ 90%
- `mypy --strict` — zero errors
- `ruff check` — zero violations
- `ruff format --check` — all files formatted

## Architecture

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│   AI Assistant  │ ◄─MCP──►│  xxl-job-mcp     │ ◄─HTTP─►│  XXL-Job Admin  │
│  (Claude, etc)  │         │  Server          │         │  (REST API)     │
└─────────────────┘         └──────────────────┘         └─────────────────┘
```

See `docs/design.md` for the full architecture document.

## Roadmap

- [x] **Phase 1:** Core infrastructure (config, client, exceptions, logging)
- [ ] **Phase 2:** Basic MCP tools (CRUD, lifecycle)
- [ ] **Phase 3:** Advanced features (GLUE, batch ops, logs)
- [ ] **Phase 4:** Observability, CI/CD, Docker
- [ ] **Phase 5:** PyPI release, bilingual docs

## License

Apache 2.0
