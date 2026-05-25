# XXL-Job MCP Server - Implementation Spec

**Date:** 2026-05-25  
**Status:** Approved for Implementation  
**Base Document:** docs/design.md

## Overview

This spec refines the original design document with validated architectural decisions for implementing a production-ready MCP server for XXL-Job. Key differentiators: >90% test coverage, two-phase dangerous operations, full GLUE support, security-first configuration, and comprehensive observability.

## Technology Stack

**Core:**
- Python 3.9+
- FastMCP 0.2.0+ (MCP protocol implementation)
- httpx 0.27.0+ (async HTTP client)
- Pydantic 2.0+ (data validation)
- PyYAML 6.0+ (configuration)
- tenacity 8.0+ (retry logic)
- structlog (structured logging)

**Development:**
- pytest + pytest-asyncio + pytest-cov (testing)
- ruff (formatting + linting)
- mypy (type checking)
- bandit + safety (security)

## Architecture Refinements

### 1. Two-Phase Dangerous Operations

All destructive operations (`delete_*`, `batch_delete_*`, `stop_*`) require explicit confirmation:

**Phase 1 - Preview:**
```python
delete_job(job_id=123)
→ {
    "status": "pending_confirmation",
    "preview": {
        "job_id": 123,
        "job_desc": "每日数据同步任务",
        "author": "admin",
        "last_trigger": "2026-05-25T10:00:00Z",
        "total_executions": 1247,
        "trigger_status": 1  # 运行中
    },
    "confirmation_token": "del_123_a8f3c2d1",
    "expires_in": 300,
    "message": "请使用 confirmation_token 再次调用以确认删除"
}
```

**Phase 2 - Execution:**
```python
delete_job(job_id=123, confirmation_token="del_123_a8f3c2d1")
→ {
    "status": "deleted",
    "job_id": 123,
    "message": "任务已删除"
}
```

**Implementation Details:**
- Confirmation tokens stored in-memory with TTL (5 minutes)
- Token format: `{operation}_{resource_id}_{random_8_chars}`
- Batch operations preview shows first 10 items + total count
- Expired token returns clear error with re-call instruction

**Affected Tools:**
- `delete_job`
- `batch_delete_jobs`
- `stop_job`
- `batch_stop_jobs`
- `update_glue_source` (modifies code)

### 2. Full GLUE Script Support

**Extended `create_job` Parameters:**
```python
create_job(
    job_group: int,
    job_desc: str,
    author: str,
    schedule_type: str,  # CRON | FIX_RATE
    schedule_conf: str,
    glue_type: str = "BEAN",  # BEAN | GLUE_GROOVY | GLUE_SHELL | GLUE_PYTHON | GLUE_PHP | GLUE_NODEJS | GLUE_POWERSHELL
    executor_handler: str | None = None,  # Required for BEAN, optional for GLUE_*
    glue_source: str | None = None,  # Required for GLUE_*, must be None for BEAN
    glue_remark: str | None = None,  # Version remark for GLUE scripts
    executor_param: str | None = None,
    executor_block_strategy: str = "SERIAL_EXECUTION",
    executor_timeout: int = 0,
    executor_fail_retry_count: int = 0
)
```

**Validation Logic:**
```python
@model_validator(mode='after')
def validate_glue_config(self) -> 'JobCreateRequest':
    if self.glue_type == "BEAN":
        if not self.executor_handler:
            raise ValueError("BEAN 模式必须指定 executor_handler")
        if self.glue_source:
            raise ValueError("BEAN 模式不能指定 glue_source")
    elif self.glue_type.startswith("GLUE_"):
        if not self.glue_source:
            raise ValueError(f"{self.glue_type} 模式必须提供 glue_source")
    else:
        raise ValueError(f"不支持的 glue_type: {self.glue_type}")
    return self
```

**New Tools for GLUE Management:**
```python
get_glue_source(job_id: int) -> dict
  # Returns current script source for GLUE jobs
  → {
      "job_id": 123,
      "glue_type": "GLUE_PYTHON",
      "glue_source": "#!/usr/bin/env python3\n...",
      "glue_remark": "v1.2 - 修复边界条件",
      "glue_update_time": "2026-05-25T10:00:00Z"
  }

update_glue_source(job_id: int, glue_source: str, glue_remark: str) -> dict
  # Updates GLUE script (requires two-phase confirmation)
  # Phase 1: returns diff preview
  # Phase 2: applies changes
```

**Total Tool Count:** 20 (18 original + 2 GLUE tools)

### 3. Configuration Management

**Loading Priority (high to low):**
1. Environment variables: `XXL_JOB_BASE_URL`, `XXL_JOB_USERNAME`, `XXL_JOB_PASSWORD`, `XXL_JOB_ACCESS_TOKEN`
2. `~/.xxl-job-mcp.yaml`
3. `./.xxl-job-mcp.yaml` (current directory)

**Configuration Model:**
```python
class XXLJobConfig(BaseModel):
    base_url: str
    username: str
    password: str | None = None
    access_token: str | None = None  # Preferred over password
    timeout: int = 30
    max_retries: int = 3
    slow_request_threshold_ms: int = 3000
    enable_metrics: bool = False
    
    @model_validator(mode='after')
    def check_auth(self) -> 'XXLJobConfig':
        if not self.password and not self.access_token:
            raise ValueError("必须提供 password 或 access_token")
        return self
```

**Security Validation on Startup:**
```python
def validate_config_file(path: Path) -> None:
    if not path.exists():
        return
    
    stat = path.stat()
    # Check file permissions (owner read/write only)
    if stat.st_mode & 0o077:  # group/other have any permission
        raise ConfigError(
            f"配置文件 {path} 权限过于宽松（当前 {oct(stat.st_mode)[-3:]}）\n"
            f"安全建议: chmod 600 {path}"
        )
    
    # Warn about plaintext passwords
    config = yaml.safe_load(path.read_text())
    if config.get("password") and not config.get("access_token"):
        logger.warning(
            f"配置文件 {path} 包含明文密码。"
            "生产环境建议使用环境变量或 access_token"
        )
```

**Example Configuration:**
```yaml
# ~/.xxl-job-mcp.yaml (chmod 600)
base_url: http://localhost:8080/xxl-job-admin
username: admin
access_token: your-token-here  # Preferred
# password: 123456  # Fallback, not recommended
timeout: 30
max_retries: 3
slow_request_threshold_ms: 3000
enable_metrics: false
```

### 4. Idempotency & Retry Safety

**`create_job` Duplicate Detection:**
```python
async def create_job(self, **params) -> dict:
    # Check for existing job with same (job_group, job_desc, executor_handler)
    existing = await self.list_jobs(
        group_id=params['job_group'],
        executor=params.get('executor_handler')
    )
    
    duplicates = [
        job for job in existing 
        if job.job_desc == params['job_desc']
        and job.executor_handler == params.get('executor_handler')
    ]
    
    if duplicates:
        return {
            "status": "already_exists",
            "job_id": duplicates[0].id,
            "message": f"任务已存在（ID: {duplicates[0].id}），跳过创建",
            "existing_job": duplicates[0].model_dump()
        }
    
    # Create new job
    job_id = await self._do_create_job(**params)
    return {
        "status": "created",
        "job_id": job_id,
        "message": "任务创建成功"
    }
```

**Tool Descriptions for AI Guidance:**
- `create_job`: "创建前会自动检查重复（基于 job_group + job_desc + executor_handler），重试安全"
- `update_job`: "幂等操作，多次调用相同参数结果一致"
- `delete_job`: "需二次确认，确认后幂等（重复删除返回 not_found）"
- `trigger_job`: "⚠️ 非幂等操作，每次调用产生新的执行记录，重试会触发多次执行"
- `start_job` / `stop_job`: "幂等操作，重复调用返回当前状态"

### 5. Timezone Handling

**Unified Strategy: All timestamps in UTC**

**Pydantic Models:**
```python
from datetime import datetime, timezone

class JobInfo(BaseModel):
    id: int
    job_desc: str
    # ... other fields
    trigger_last_time: datetime | None = None  # UTC
    trigger_next_time: datetime | None = None  # UTC
    
    @field_validator('trigger_last_time', 'trigger_next_time', mode='before')
    @classmethod
    def parse_timestamp(cls, v):
        if v is None or v == 0:
            return None
        # XXL-Job returns millisecond timestamp
        return datetime.fromtimestamp(v / 1000, tz=timezone.utc)
    
    @field_serializer('trigger_last_time', 'trigger_next_time')
    def serialize_datetime(self, dt: datetime | None) -> int:
        if dt is None:
            return 0
        return int(dt.timestamp() * 1000)

class JobLog(BaseModel):
    id: int
    job_id: int
    trigger_time: datetime  # UTC
    handle_time: datetime | None = None  # UTC
    # ... other fields
    
    # Same validators/serializers
```

**MCP Tool Responses:**
All datetime fields serialized as ISO 8601 with UTC timezone:
```json
{
  "job_id": 123,
  "trigger_last_time": "2026-05-25T10:30:00Z",
  "trigger_next_time": "2026-05-25T11:00:00Z"
}
```

**Tool Descriptions:**
Each tool that returns timestamps includes: "所有时间字段均为 UTC 时区，AI 需根据用户所在时区进行转换展示"

### 6. Observability

**Structured Logging with structlog:**
```python
import structlog
import uuid
import time

logger = structlog.get_logger()

async def handle_tool_call(tool_name: str, params: dict) -> dict:
    trace_id = str(uuid.uuid4())
    log = logger.bind(trace_id=trace_id, tool=tool_name)
    
    log.info("tool_call_start", params=params)
    start = time.time()
    
    try:
        result = await execute_tool(tool_name, params)
        duration_ms = (time.time() - start) * 1000
        
        # Slow request warning
        if duration_ms > config.slow_request_threshold_ms:
            log.warning("slow_request", duration_ms=duration_ms)
        else:
            log.info("tool_call_success", duration_ms=duration_ms)
        
        return result
    except Exception as e:
        duration_ms = (time.time() - start) * 1000
        log.error(
            "tool_call_failed",
            error=str(e),
            error_type=type(e).__name__,
            duration_ms=duration_ms,
            exc_info=True
        )
        raise
```

**Log Output Format (JSON):**
```json
{
  "timestamp": "2026-05-25T10:30:00.123Z",
  "level": "info",
  "trace_id": "a8f3c2d1-4b5e-6f7a-8b9c-0d1e2f3a4b5c",
  "tool": "list_jobs",
  "event": "tool_call_success",
  "duration_ms": 245.3,
  "params": {"group_id": 1, "page": 1, "size": 20}
}
```

**Metrics (Optional):**
When `enable_metrics: true`, expose Prometheus metrics on `/metrics`:
- `xxl_job_mcp_tool_calls_total{tool, status}` - Counter
- `xxl_job_mcp_tool_duration_seconds{tool}` - Histogram
- `xxl_job_mcp_api_errors_total{error_type}` - Counter

**Health Check Endpoint:**
```python
@app.get("/health")
async def health_check():
    try:
        await xxl_client.health_check()
        return {"status": "healthy", "xxl_job": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}, 503
```

## Complete Tool List (20 Tools)

### Job Management (12 tools)
1. `list_jobs` - List jobs with filters
2. `get_job` - Get job details
3. `create_job` - Create new job (with duplicate detection)
4. `update_job` - Update job configuration
5. `delete_job` - Delete job (two-phase)
6. `start_job` - Start job scheduling
7. `stop_job` - Stop job scheduling (two-phase)
8. `trigger_job` - Manually trigger execution
9. `batch_start_jobs` - Start multiple jobs
10. `batch_stop_jobs` - Stop multiple jobs (two-phase)
11. `batch_delete_jobs` - Delete multiple jobs (two-phase)
12. `get_glue_source` - Get GLUE script source (NEW)
13. `update_glue_source` - Update GLUE script (two-phase, NEW)

### Executor Management (2 tools)
14. `list_executors` - List registered executors
15. `get_executor` - Get executor details

### Log Management (3 tools)
16. `list_job_logs` - Query execution logs
17. `get_log_detail` - Get detailed log content
18. `get_job_statistics` - Get job statistics

### System Management (3 tools)
19. `health_check` - Check XXL-Job service health
20. `get_dashboard` - Get dashboard data
21. `list_job_groups` - List job groups

## Error Handling

### Exception Hierarchy
```python
class XXLJobError(Exception):
    """Base exception"""
    pass

class AuthenticationError(XXLJobError):
    """Login failed"""
    pass

class APIError(XXLJobError):
    """API call failed"""
    def __init__(self, code: int, message: str, details: dict | None = None):
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(f"[{code}] {message}")

class ValidationError(XXLJobError):
    """Parameter validation failed"""
    pass

class ConnectionError(XXLJobError):
    """Connection failed"""
    pass

class TimeoutError(XXLJobError):
    """Request timeout"""
    pass

class ConfirmationError(XXLJobError):
    """Confirmation token invalid/expired"""
    pass
```

### Retry Strategy
```python
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((ConnectionError, TimeoutError))
)
async def api_call_with_retry(self, method: str, url: str, **kwargs):
    async with httpx.AsyncClient() as client:
        response = await client.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()
```

### Error Response Format
```json
{
  "error": {
    "code": "AUTHENTICATION_FAILED",
    "message": "登录失败：用户名或密码错误",
    "details": {
      "username": "admin",
      "suggestion": "请检查配置文件中的用户名和密码"
    },
    "trace_id": "a8f3c2d1-..."
  }
}
```

## Testing Strategy

### Test Pyramid (Target: >90% Coverage)

**Unit Tests (60%):**
- `XXLJobClient` methods with mocked httpx responses
- Pydantic model validation
- Configuration loading and validation
- Error handling and retry logic
- Confirmation token generation and validation
- Timezone conversion logic

**Integration Tests (30%):**
- Full job lifecycle with real XXL-Job instance (Docker)
- GLUE script creation and updates
- Two-phase dangerous operations
- Batch operations
- Log queries with filters
- Authentication flow

**E2E Tests (10%):**
- MCP protocol tool invocation via FastMCP
- Error propagation through MCP
- Concurrent tool calls
- Configuration loading from different sources

### Test Environment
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

### Quality Gates (CI)
- Code coverage ≥ 90%
- Type coverage 100% (mypy --strict)
- Zero ruff violations
- Zero bandit high/medium issues
- All tests pass on Python 3.9, 3.10, 3.11, 3.12

## Implementation Phases

### Phase 1: Core Infrastructure (Week 1)
- [ ] Project structure setup (pyproject.toml, src/, tests/)
- [ ] Configuration management with validation
- [ ] XXLJobClient with authentication
- [ ] Basic error handling and retry logic
- [ ] Structured logging setup
- [ ] Unit tests for core components (>80% coverage)

### Phase 2: Basic Tools (Week 2)
- [ ] Implement 7 basic CRUD tools (list/get/create/update/delete/start/stop jobs)
- [ ] Two-phase confirmation mechanism
- [ ] Pydantic models for all data structures
- [ ] Integration tests with Docker XXL-Job
- [ ] Tool descriptions for AI guidance

### Phase 3: Advanced Features (Week 3)
- [ ] Full GLUE support (get_glue_source, update_glue_source)
- [ ] Batch operations (batch_start/stop/delete)
- [ ] Log management tools (list_logs, get_log_detail, get_statistics)
- [ ] Executor and system management tools
- [ ] Idempotency for create_job
- [ ] E2E tests via FastMCP

### Phase 4: Production Readiness (Week 4)
- [ ] Observability: metrics endpoint, slow request tracking
- [ ] CI/CD pipeline (GitHub Actions)
- [ ] Docker support
- [ ] Comprehensive documentation (README, API docs)
- [ ] Test coverage >90%
- [ ] Security audit (bandit, safety)

### Phase 5: Release & Community (Week 5-6)
- [ ] PyPI package release
- [ ] Demo video and screenshots
- [ ] Bilingual documentation (EN/ZH)
- [ ] Technical blog posts
- [ ] Community engagement

## Success Criteria

**Technical:**
- ✅ Code coverage >90%
- ✅ Type coverage 100%
- ✅ Zero security vulnerabilities
- ✅ All tests pass on Python 3.9-3.12
- ✅ Build time <2 minutes

**Functional:**
- ✅ All 20 tools working correctly
- ✅ Two-phase confirmation prevents accidental deletions
- ✅ GLUE scripts fully supported
- ✅ Configuration security validated
- ✅ Timezone handling correct
- ✅ Observability in production

**Community (3 months):**
- GitHub Stars >50
- PyPI downloads >500
- External contributors ≥3
- Technical blog views >5,000

## Open Questions

None - all design decisions validated with user.

## References

- Original design: `docs/design.md`
- XXL-Job API: https://www.xuxueli.com/xxl-job/
- FastMCP: https://github.com/jlowin/fastmcp
- MCP Protocol: https://modelcontextprotocol.io/

---

**Spec Version:** 1.0  
**Last Updated:** 2026-05-25  
**Next Step:** Create implementation plan via writing-plans skill
