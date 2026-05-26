"""Two-phase confirmation token manager."""
import secrets
import time
from typing import Any

from xxl_job_mcp.exceptions import ConfirmationError


class ConfirmationManager:
    """Manages confirmation tokens for dangerous operations."""

    def __init__(self, ttl_seconds: int = 300) -> None:
        """Initialize manager.

        Args:
            ttl_seconds: Token time-to-live in seconds (default 5 minutes)
        """
        self.ttl_seconds = ttl_seconds
        self._tokens: dict[str, tuple[float, dict[str, Any]]] = {}

    def generate_token(
        self, operation: str, resource_id: int, preview: dict[str, Any]
    ) -> str:
        """Generate confirmation token.

        Args:
            operation: Operation name (e.g., "delete_job")
            resource_id: Resource ID
            preview: Preview data to return on verification

        Returns:
            Confirmation token string
        """
        suffix = secrets.token_hex(4)  # 8-char hex
        token = f"{operation}_{resource_id}_{suffix}"
        expires_at = time.time() + self.ttl_seconds
        self._tokens[token] = (expires_at, preview)
        return token

    def verify_token(self, token: str) -> dict[str, Any]:
        """Verify and consume confirmation token.

        Args:
            token: Confirmation token

        Returns:
            Preview data associated with token

        Raises:
            ConfirmationError: If token is invalid, expired, or already used
        """
        if token not in self._tokens:
            raise ConfirmationError(
                f"确认令牌无效或已过期。请重新调用操作获取新令牌。"
            )

        expires_at, preview = self._tokens.pop(token)  # Consume token

        if time.time() > expires_at:
            raise ConfirmationError(
                f"确认令牌已过期（有效期 {self.ttl_seconds} 秒）。请重新调用操作获取新令牌。"
            )

        return preview
