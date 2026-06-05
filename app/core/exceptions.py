class DomainError(Exception):
    def __init__(self, detail: str, status_code: int = 400, headers: dict[str, str] | None = None):
        self.detail = detail
        self.status_code = status_code
        self.headers = headers or {}
        super().__init__(detail)


class UnauthorizedError(DomainError):
    def __init__(self, detail: str = "Authentication required."):
        super().__init__(detail=detail, status_code=401, headers={"WWW-Authenticate": "Bearer"})


class ForbiddenError(DomainError):
    def __init__(self, detail: str = "Permission denied."):
        super().__init__(detail=detail, status_code=403)


class NotFoundError(DomainError):
    def __init__(self, detail: str = "Resource not found."):
        super().__init__(detail=detail, status_code=404)


class ConflictError(DomainError):
    def __init__(self, detail: str = "Resource already exists."):
        super().__init__(detail=detail, status_code=409)


class RateLimitError(DomainError):
    def __init__(self, retry_after_seconds: int):
        super().__init__(
            detail="Rate limit exceeded.",
            status_code=429,
            headers={"Retry-After": str(retry_after_seconds)},
        )

