from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    AUDITOR = "auditor"


class ApiKeyStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


class AuditAction(StrEnum):
    USER_CREATED = "user_created"
    USER_LOGIN = "user_login"
    SERVICE_CREATED = "service_created"
    SCOPE_CREATED = "scope_created"
    API_KEY_CREATED = "api_key_created"
    API_KEY_USED = "api_key_used"
    API_KEY_REVOKED = "api_key_revoked"
    API_KEY_ROTATED = "api_key_rotated"
    ACCESS_DENIED = "access_denied"


def enum_values(enum_cls):
    return [item.value for item in enum_cls]

