# XXL-Job MCP Server Design Document

**Project:** xxl-job-mcp  
**Author:** wushiyuanmaimob  
**Date:** 2026-05-25  
**Status:** Draft

## Executive Summary

This document describes the design of a high-quality MCP (Model Context Protocol) server for XXL-Job, a popular distributed task scheduling platform. The project aims to enable AI assistants (like Claude) to manage XXL-Job tasks through natural language, while demonstrating strong engineering practices for career advancement.

### Key Differentiators vs Existing Solution

The existing [xxl-job-mcp](https://github.com/zz-wenzb/xxl-job-mcp) (0 stars, minimal adoption) provides basic functionality but lacks:
- Test coverage (0%)
- CI/CD pipeline
- Comprehensive documentation
- Production-ready features

Our implementation will compete through:
1. **Engineering Excellence**: >90% test coverage, full CI/CD, code quality tools
2. **Documentation Quality**: Bilingual docs, architecture diagrams, video demos
3. **Enhanced Features**: Batch operations, alerting integration, job templates
4. **Developer Experience**: Better error messages, configuration validation, debugging support
5. **Community Engagement**: Technical blogs, tutorials, active issue management

## Project Goals

### Primary Goals
- Create a production-ready MCP server for XXL-Job with >90% test coverage
- Demonstrate strong software engineering practices for job applications
- Build a portfolio project that showcases full-stack development skills

### Success Metrics (3 months)
- GitHub Stars > 50
- PyPI downloads > 500
- At least 3 external contributors
- Technical blog views > 5,000

## Architecture

### System Overview

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│   AI Assistant  │ ◄─MCP──►│  xxl-job-mcp     │ ◄─HTTP─►│  XXL-Job Admin  │
│  (Claude, etc)  │         │  Server          │         │  (REST API)     │
└─────────────────┘         └──────────────────┘         └─────────────────┘
                                     │
                                     │
                                     ▼
                            ┌──────────────────┐
                            │  Configuration   │
                            │  (YAML/ENV)      │
                            └──────────────────┘
```

### Project Structure

```
xxl-job-mcp/
├── src/
│   └── xxl_job_mcp/
│       ├── __init__.py
│       ├── server.py           # MCP server entry point
│       ├── client.py           # XXL-Job API client
│       ├── models.py           # Pydantic data models
│       ├── tools.py            # MCP tools definitions
│       ├── config.py           # Configuration management
│       └── exceptions.py       # Custom exceptions
├── tests/
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   ├── e2e/                    # End-to-end tests
│   └── fixtures/               # Test data
├── docs/
│   ├── en/                     # English documentation
│   ├── zh/                     # Chinese documentation
│   └── demo/                   # Demo videos/screenshots
├── examples/                   # Usage examples
├── .github/
│   └── workflows/              # CI/CD pipelines
├── pyproject.toml              # Project configuration
├── README.md                   # Bilingual README
├── README_zh.md                # Chinese README
└── Dockerfile                  # Docker support
```

### Core Components

#### 1. XXLJobClient
Encapsulates XXL-Job REST API interactions.

**Responsibilities:**
- Authentication management (cookie-based login)
- HTTP request/response handling
- Automatic retry with exponential backoff
- Connection pooling
- Unified error handling

**Key Methods:**
```python
class XXLJobClient:
    async def login() -> None
    async def list_jobs(group_id, page, size) -> list[JobInfo]
    async def get_job(job_id) -> JobInfo
    async def create_job(job_data) -> int
    async def update_job(job_id, updates) -> bool
    async def delete_job(job_id) -> bool
    async def start_job(job_id) -> bool
    async def stop_job(job_id) -> bool
    async def trigger_job(job_id, param) -> int
    async def list_logs(filters) -> list[JobLog]
    async def get_log_detail(log_id, from_line) -> LogDetail
```

#### 2. MCPServer
FastMCP-based server that exposes XXL-Job operations as MCP tools.

**Responsibilities:**
- Register all MCP tools
- Route tool invocations to XXLJobClient
- Handle tool parameter validation
- Format responses according to MCP protocol
- Provide unified error responses

#### 3. Data Models (Pydantic)
Type-safe data structures for configuration, requests, and responses.

**Key Models:**
```python
class XXLJobConfig(BaseModel):
    base_url: str
    username: str
    password: str
    access_token: str | None = None
    timeout: int = 30
    max_retries: int = 3

class JobInfo(BaseModel):
    id: int
    job_group: int
    job_desc: str
    author: str
    schedule_type: str  # CRON, FIX_RATE
    schedule_conf: str
    executor_handler: str
    executor_param: str | None = None
    executor_block_strategy: str
    executor_timeout: int = 0
    executor_fail_retry_count: int = 0
    glue_type: str
    trigger_status: int  # 0=stopped, 1=running
    trigger_last_time: int = 0
    trigger_next_time: int = 0

class JobLog(BaseModel):
    id: int
    job_id: int
    executor_address: str | None = None
    executor_handler: str
    trigger_time: datetime
    trigger_code: int
    trigger_msg: str | None = None
    handle_time: datetime | None = None
    handle_code: int | None = None
    handle_msg: str | None = None

class JobStatistics(BaseModel):
    job_id: int
    total_count: int
    success_count: int
    fail_count: int
    success_rate: float
    avg_handle_time: float
```

## MCP Tools Design

### Tool Naming Convention
- Verb prefix: `list_`, `get_`, `create_`, `update_`, `delete_`, `start_`, `stop_`, `trigger_`, `batch_`
- Plural nouns for collections: `jobs`, `executors`, `logs`
- snake_case for parameters
- Optional parameters documented with `?`

### Tool Categories

#### 1. Job Management (10 tools)

**Basic CRUD:**
```python
list_jobs(group_id?: int, executor?: str, status?: int, page: int = 1, size: int = 20)
  → Returns paginated job list with filtering

get_job(job_id: int)
  → Returns detailed job information

create_job(
    job_group: int,
    job_desc: str,
    author: str,
    schedule_type: str,
    schedule_conf: str,
    executor_handler: str,
    executor_param?: str,
    executor_block_strategy: str = "SERIAL_EXECUTION",
    executor_timeout: int = 0,
    executor_fail_retry_count: int = 0,
    glue_type: str = "BEAN"
)
  → Creates new job, returns job_id

update_job(job_id: int, **updates)
  → Updates job configuration

delete_job(job_id: int)
  → Deletes job permanently
```

**Lifecycle Control:**
```python
start_job(job_id: int)
  → Starts job scheduling

stop_job(job_id: int)
  → Stops job scheduling

trigger_job(job_id: int, executor_param?: str)
  → Manually triggers job execution
```

**Batch Operations (Differentiator):**
```python
batch_start_jobs(job_ids: list[int])
  → Starts multiple jobs atomically

batch_stop_jobs(job_ids: list[int])
  → Stops multiple jobs atomically

batch_delete_jobs(job_ids: list[int])
  → Deletes multiple jobs atomically
```

#### 2. Executor Management (2 tools)

```python
list_executors(page: int = 1, size: int = 20)
  → Lists all registered executors

get_executor(executor_id: int)
  → Returns executor details including online status and registered nodes
```

#### 3. Log Management (3 tools)

```python
list_job_logs(
    job_id?: int,
    status?: int,
    start_date?: str,
    end_date?: str,
    page: int = 1,
    size: int = 20
)
  → Queries execution logs with multi-dimensional filtering

get_log_detail(log_id: int, from_line: int = 0)
  → Retrieves detailed log content with pagination support

get_job_statistics(job_id: int, days: int = 7)
  → Returns job statistics: success rate, avg duration, failure count
```

#### 4. System Management (3 tools)

```python
health_check()
  → Checks XXL-Job service health status

get_dashboard(start_date?: str, end_date?: str)
  → Returns dashboard data: total jobs, executor count, today's executions

list_job_groups(page: int = 1, size: int = 20)
  → Lists all job groups
```

### Total: 18 MCP Tools

## Error Handling

### Exception Hierarchy

```python
class XXLJobError(Exception):
    """Base exception for all XXL-Job errors"""
    pass

class AuthenticationError(XXLJobError):
    """Authentication failed"""
    pass

class APIError(XXLJobError):
    """API call failed"""
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")

class ValidationError(XXLJobError):
    """Parameter validation failed"""
    pass

class ConnectionError(XXLJobError):
    """Connection to XXL-Job failed"""
    pass

class TimeoutError(XXLJobError):
    """Request timeout"""
    pass
```

### Retry Strategy

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((ConnectionError, TimeoutError))
)
async def api_call_with_retry(...):
    ...
```

### Error Response Format

All MCP tool errors follow this structure:

```json
{
  "error": {
    "code": "AUTHENTICATION_FAILED",
    "message": "Login failed: incorrect username or password",
    "details": {
      "username": "admin",
      "suggestion": "Please check username and password in configuration file"
    }
  }
}
```

### Error Codes

- `AUTHENTICATION_FAILED`: Login credentials invalid
- `CONNECTION_ERROR`: Cannot connect to XXL-Job
- `VALIDATION_ERROR`: Invalid parameters
- `NOT_FOUND`: Job/executor/log not found
- `PERMISSION_DENIED`: Insufficient permissions
- `INTERNAL_ERROR`: Unexpected server error

## Testing Strategy

### Test Pyramid (Target: >90% Coverage)

#### 1. Unit Tests (60% of tests)

**Scope:**
- `XXLJobClient` methods (mocked HTTP responses)
- Pydantic model validation
- Configuration parsing
- Error handling logic
- Retry mechanism

**Example Tests:**
```python
# tests/unit/test_client.py
async def test_login_success()
async def test_login_failure_invalid_credentials()
async def test_cookie_persistence()
async def test_api_call_with_retry()
async def test_request_timeout()

# tests/unit/test_models.py
def test_job_info_validation()
def test_config_validation_missing_required()
def test_invalid_cron_expression()

# tests/unit/test_tools.py
async def test_list_jobs_parameters()
async def test_batch_operations_validation()
```

#### 2. Integration Tests (30% of tests)

**Scope:**
- Full job lifecycle (create → start → trigger → stop → delete)
- Log query with filters
- Executor registration
- Batch operations
- Error scenarios with real XXL-Job instance

**Test Environment:**
```yaml
# docker-compose.test.yml
services:
  xxl-job-admin:
    image: xuxueli/xxl-job-admin:2.4.0
    ports:
      - "8080:8080"
    environment:
      PARAMS: "--spring.datasource.url=jdbc:mysql://mysql:3306/xxl_job"
  
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: root
      MYSQL_DATABASE: xxl_job
```

**Example Tests:**
```python
# tests/integration/test_xxl_job_api.py
async def test_full_job_lifecycle()
async def test_log_query_with_filters()
async def test_batch_operations()
async def test_concurrent_job_triggers()
```

#### 3. E2E Tests (10% of tests)

**Scope:**
- MCP protocol tool invocation
- Error handling through MCP
- Concurrent requests
- Configuration loading

**Example Tests:**
```python
# tests/e2e/test_mcp_server.py
async def test_mcp_tool_invocation()
async def test_error_handling_in_mcp()
async def test_concurrent_requests()
```

### Quality Gates

All checks must pass before merge:

- **Code Coverage ≥ 90%** (pytest-cov)
- **Type Checking 100%** (mypy strict mode)
- **Code Formatting** (ruff format)
- **Linting** (ruff check)
- **Security Scan** (bandit)
- **Dependency Check** (safety)

## CI/CD Pipeline

### GitHub Actions Workflows

#### 1. CI Workflow (`.github/workflows/ci.yml`)

Triggers: `push`, `pull_request`

**Jobs:**
```yaml
lint:
  - ruff check src/ tests/
  - ruff format --check src/ tests/
  - mypy src/

test:
  - pytest tests/unit --cov --cov-report=xml
  - pytest tests/integration --cov-append --cov-report=xml
  - pytest tests/e2e --cov-append --cov-report=xml
  - codecov upload

security:
  - bandit -r src/
  - safety check

build:
  - python -m build
  - twine check dist/*
```

#### 2. Release Workflow (`.github/workflows/release.yml`)

Triggers: `push` to tags matching `v*`

**Jobs:**
```yaml
release:
  - Generate changelog from commits
  - Build package: python -m build
  - Publish to PyPI: twine upload dist/*
  - Create GitHub Release with changelog
  - Build and push Docker image to Docker Hub
```

#### 3. Documentation Workflow (`.github/workflows/docs.yml`)

Triggers: `push` to `main`

**Jobs:**
```yaml
docs:
  - Generate API documentation (pdoc)
  - Deploy to GitHub Pages
```

## Documentation Plan

### 1. README.md (Bilingual)

**Sections:**
- Project introduction with differentiators
- Quick start (5-minute setup)
- Configuration guide
- Usage examples
- Comparison table with existing solution
- Contributing guidelines
- License

### 2. Detailed Documentation (`docs/`)

**Structure:**
```
docs/
├── en/
│   ├── architecture.md       # System design with Mermaid diagrams
│   ├── api-reference.md      # Auto-generated from docstrings
│   ├── configuration.md      # All config options
│   ├── best-practices.md     # Usage patterns
│   ├── troubleshooting.md    # Common issues and solutions
│   └── contributing.md       # Development guide
├── zh/
│   └── (same structure in Chinese)
└── demo/
    ├── screenshots/          # Claude Desktop usage
    ├── architecture.png      # System diagram
    └── demo-video.mp4        # 3-5 minute walkthrough
```

### 3. Demo Materials

**Video Demo (3-5 minutes):**
- Introduction and problem statement
- Installation and configuration
- Using Claude to manage XXL-Job tasks
- Batch operations demonstration
- Error handling showcase

**Screenshots:**
- Claude Desktop integration
- Job creation through natural language
- Log query results
- Batch operations

**Architecture Diagram:**
```mermaid
graph LR
    A[AI Assistant] -->|MCP Protocol| B[xxl-job-mcp Server]
    B -->|HTTP/REST| C[XXL-Job Admin]
    C -->|gRPC| D[Executor 1]
    C -->|gRPC| E[Executor 2]
    C -->|gRPC| F[Executor N]
    C -->|JDBC| G[MySQL]
```

## Deployment

### 1. PyPI Installation (Recommended)

```bash
# Install
pip install xxl-job-mcp

# Configure
cat > ~/.xxl-job-mcp.yaml <<EOF
base_url: http://localhost:8080/xxl-job-admin
username: admin
password: 123456
EOF

# Run
xxl-job-mcp

# Claude Desktop configuration
# ~/Library/Application Support/Claude/claude_desktop_config.json
{
  "mcpServers": {
    "xxl-job": {
      "command": "xxl-job-mcp"
    }
  }
}
```

### 2. Docker Deployment

```bash
docker run -d \
  -e XXL_JOB_BASE_URL=http://xxl-job:8080/xxl-job-admin \
  -e XXL_JOB_USERNAME=admin \
  -e XXL_JOB_PASSWORD=123456 \
  wushiyuanmaimob/xxl-job-mcp:latest
```

### 3. Source Installation (Developers)

```bash
git clone https://github.com/wushiyuanmaimob/xxl-job-mcp.git
cd xxl-job-mcp
uv sync
uv run xxl-job-mcp
```

## Development Roadmap

### Phase 1: MVP (Weeks 1-2)

- [x] Project structure setup
- [ ] Core architecture implementation
- [ ] Basic CRUD tools (7 tools)
- [ ] Authentication and error handling
- [ ] Unit tests (coverage > 80%)
- [ ] Basic documentation (README + quick start)

**Deliverable:** Working MCP server with basic job management

### Phase 2: Enhanced Features (Weeks 3-4)

- [ ] Batch operations
- [ ] Log query and statistics
- [ ] Integration tests + E2E tests
- [ ] CI/CD pipeline setup
- [ ] Docker support
- [ ] Test coverage > 90%

**Deliverable:** Production-ready server with comprehensive testing

### Phase 3: Differentiation Features (Weeks 5-6)

- [ ] Alerting integration (DingTalk/Feishu/WeCom)
- [ ] Job templates
- [ ] Health check tool
- [ ] Detailed documentation (bilingual)
- [ ] Demo video
- [ ] v1.0.0 release

**Deliverable:** Feature-complete server with excellent documentation

### Phase 4: Community Engagement (Week 7+)

- [ ] Open issue in xxl-job repository introducing the project
- [ ] Technical blog posts (Juejin/CSDN/Zhihu)
- [ ] Tutorial videos (Bilibili/YouTube)
- [ ] Collect feedback and iterate
- [ ] Respond to issues and PRs

**Deliverable:** Growing community adoption

## Technology Stack

### Core Dependencies

```toml
[project]
name = "xxl-job-mcp"
version = "0.1.0"
requires-python = ">=3.9"
dependencies = [
    "fastmcp>=0.2.0",
    "httpx>=0.27.0",
    "pydantic>=2.0.0",
    "pyyaml>=6.0",
    "tenacity>=8.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
    "bandit>=1.7.0",
    "safety>=3.0.0",
]
```

### Development Tools

- **Package Manager:** uv (fast, modern)
- **Formatter:** ruff format
- **Linter:** ruff check
- **Type Checker:** mypy (strict mode)
- **Test Framework:** pytest
- **Coverage:** pytest-cov
- **Security:** bandit, safety
- **CI/CD:** GitHub Actions
- **Documentation:** pdoc, MkDocs

## Success Metrics

### Technical Metrics

- Code coverage > 90%
- Type coverage 100%
- Zero security vulnerabilities
- Build time < 2 minutes
- All tests pass on Python 3.9, 3.10, 3.11, 3.12

### Community Metrics (3 months)

- GitHub Stars > 50
- PyPI downloads > 500
- At least 3 external contributors
- Technical blog views > 5,000
- At least 10 GitHub issues/discussions

### Career Impact Metrics

- Featured in resume/portfolio
- Mentioned in job interviews
- Demonstrates:
  - Full-stack development skills
  - Testing and quality practices
  - Documentation abilities
  - Open source experience
  - Product thinking

## Risk Mitigation

### Technical Risks

**Risk:** XXL-Job API changes breaking compatibility  
**Mitigation:** Pin to specific XXL-Job version (2.4.x), add integration tests, monitor XXL-Job releases

**Risk:** MCP protocol changes  
**Mitigation:** Use stable FastMCP version, follow MCP spec updates, add protocol tests

**Risk:** Performance issues with large job lists  
**Mitigation:** Implement pagination, add caching layer if needed, load test with realistic data

### Project Risks

**Risk:** Low community adoption  
**Mitigation:** Active promotion (blogs, videos), engage with XXL-Job community, provide excellent docs

**Risk:** Competing project improves  
**Mitigation:** Focus on quality differentiators (tests, docs), iterate based on feedback, add unique features

**Risk:** Time constraints  
**Mitigation:** MVP-first approach, prioritize core features, defer nice-to-haves to later phases

## Appendix

### A. XXL-Job API Reference

**Base URL:** `{xxl-job-admin}/api/`

**Authentication:** Cookie-based (login first) + optional access token header

**Key Endpoints:**
- `POST /login` - Authenticate
- `GET /jobinfo/pageList` - List jobs
- `POST /jobinfo/add` - Create job
- `POST /jobinfo/update` - Update job
- `POST /jobinfo/remove` - Delete job
- `POST /jobinfo/start` - Start job
- `POST /jobinfo/stop` - Stop job
- `POST /jobinfo/trigger` - Trigger job
- `GET /joblog/pageList` - List logs
- `GET /joblog/logDetailCat` - Get log detail

### B. MCP Protocol Overview

MCP (Model Context Protocol) is a standard for connecting AI assistants to external tools and data sources.

**Key Concepts:**
- **Tools:** Functions that AI can invoke
- **Resources:** Data that AI can read
- **Prompts:** Templates for AI interactions

**Transport:** stdio or HTTP

**Message Format:** JSON-RPC 2.0

### C. Comparison with Existing Solution

| Feature | xxl-job-mcp (existing) | Our Implementation |
|---------|------------------------|-------------------|
| Test Coverage | 0% | >90% |
| CI/CD | None | Full pipeline |
| Documentation | Basic README | Bilingual + videos |
| Batch Operations | No | Yes |
| Alerting | No | DingTalk/Feishu/WeCom |
| Job Templates | No | Yes |
| Health Check | No | Yes |
| Error Messages | Basic | Detailed + suggestions |
| Community | 0 stars | Active promotion |
| Maintenance | Minimal | Active development |

---

**Document Version:** 1.0  
**Last Updated:** 2026-05-25  
**Next Review:** After Phase 1 completion
