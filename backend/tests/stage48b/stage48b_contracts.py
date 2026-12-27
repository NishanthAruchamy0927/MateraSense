"""Additive Stage48B synthetic security contracts.

These contracts are test-only and are not imported by production application code.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Iterable, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class FakeClock:
    def __init__(self, now: datetime) -> None:
        if now.tzinfo is None:
            raise ValueError("fake clock timestamp must be timezone-aware")
        self._now = now.astimezone(timezone.utc)

    @property
    def now(self) -> datetime:
        return self._now

    def advance(self, seconds: int) -> datetime:
        if seconds < 0:
            raise ValueError("clock cannot move backwards through advance")
        from datetime import timedelta
        self._now = self._now + timedelta(seconds=seconds)
        return self._now


class AuthMethod(StrEnum):
    SYNTHETIC_PROVIDER = "synthetic-provider"
    SYNTHETIC_LOCAL = "synthetic-local"


class SyntheticPrincipal(ContractModel):
    subject_id: str = Field(min_length=2, max_length=128)
    issuer_id: str = Field(min_length=2, max_length=128)
    authentication_method: AuthMethod
    authenticated_at: datetime
    session_id: str = Field(min_length=2, max_length=128)
    role_ids: tuple[str, ...] = ()
    granted_permissions: tuple[str, ...] = ()
    resource_scope: frozenset[str] = frozenset()
    assurance: Optional[str] = Field(default=None, max_length=128)
    designation: str = "synthetic-only"

    @field_validator("authenticated_at")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("authenticated_at must include timezone")
        return value.astimezone(timezone.utc)

    @field_validator("role_ids", "granted_permissions")
    @classmethod
    def identifiers_must_be_unique(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not item or item.strip() != item for item in value):
            raise ValueError("identifier values must be non-empty and normalized")
        if len(set(value)) != len(value):
            raise ValueError("identifier values must be unique")
        return value

    @model_validator(mode="after")
    def synthetic_and_minimum_context(self) -> "SyntheticPrincipal":
        if self.designation != "synthetic-only":
            raise ValueError("principal must be synthetic-only")
        if not self.role_ids:
            raise ValueError("principal requires at least one synthetic role")
        if any(not scope or scope.strip() != scope for scope in self.resource_scope):
            raise ValueError("resource scope entries must be normalized")
        return self


class AuthzOutcome(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    SCOPE_DENIED = "SCOPE_DENIED"
    UNAUTHENTICATED = "UNAUTHENTICATED"


class AuthorizationDecision(ContractModel):
    outcome: AuthzOutcome
    reason_code: str = Field(min_length=2, max_length=128)
    permission: str
    resource_id: str


class SyntheticPolicy(ContractModel):
    permission_effects: dict[str, str]
    approval_required_permissions: frozenset[str] = frozenset()

    @field_validator("permission_effects")
    @classmethod
    def effects_must_be_explicit(cls, value: dict[str, str]) -> dict[str, str]:
        if not value:
            raise ValueError("missing policy does not grant permission")
        for permission, effect in value.items():
            if not permission:
                raise ValueError("permission identifier is required")
            if effect not in {"ALLOW", "DENY", "APPROVAL_REQUIRED"}:
                raise ValueError("invalid policy effect")
        return value


def evaluate_authorization(
    principal: Optional[SyntheticPrincipal],
    permission: str,
    resource_id: str,
    policy: Optional[SyntheticPolicy],
) -> AuthorizationDecision:
    if principal is None:
        return AuthorizationDecision(outcome=AuthzOutcome.UNAUTHENTICATED, reason_code="missing_principal", permission=permission, resource_id=resource_id)
    if not permission or not resource_id:
        return AuthorizationDecision(outcome=AuthzOutcome.DENY, reason_code="malformed_request", permission=permission or "missing", resource_id=resource_id or "missing")
    if policy is None:
        return AuthorizationDecision(outcome=AuthzOutcome.DENY, reason_code="missing_policy", permission=permission, resource_id=resource_id)
    if "*" in principal.resource_scope:
        return AuthorizationDecision(outcome=AuthzOutcome.DENY, reason_code="wildcard_scope_not_accepted", permission=permission, resource_id=resource_id)
    if resource_id not in principal.resource_scope:
        return AuthorizationDecision(outcome=AuthzOutcome.SCOPE_DENIED, reason_code="resource_scope_mismatch", permission=permission, resource_id=resource_id)
    if permission not in principal.granted_permissions:
        return AuthorizationDecision(outcome=AuthzOutcome.DENY, reason_code="permission_not_granted", permission=permission, resource_id=resource_id)
    effect = policy.permission_effects.get(permission)
    if effect is None:
        return AuthorizationDecision(outcome=AuthzOutcome.DENY, reason_code="permission_not_in_policy", permission=permission, resource_id=resource_id)
    if permission in policy.approval_required_permissions:
        return AuthorizationDecision(outcome=AuthzOutcome.APPROVAL_REQUIRED, reason_code="approval_required", permission=permission, resource_id=resource_id)
    if effect == "ALLOW":
        return AuthorizationDecision(outcome=AuthzOutcome.ALLOW, reason_code="explicit_allow", permission=permission, resource_id=resource_id)
    if effect == "APPROVAL_REQUIRED":
        return AuthorizationDecision(outcome=AuthzOutcome.APPROVAL_REQUIRED, reason_code="approval_required", permission=permission, resource_id=resource_id)
    return AuthorizationDecision(outcome=AuthzOutcome.DENY, reason_code="explicit_deny", permission=permission, resource_id=resource_id)


class DeviceLifecycleStatus(StrEnum):
    UNREGISTERED = "UNREGISTERED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"
    REPLACED = "REPLACED"


class SyntheticDevice(ContractModel):
    device_id: str = Field(min_length=3, max_length=128)
    registry_id: str = Field(min_length=2, max_length=128)
    owner_id: str = Field(min_length=2, max_length=128)
    status: DeviceLifecycleStatus
    replacement_id: Optional[str] = None
    designation: str = "synthetic-only"

    @model_validator(mode="after")
    def lifecycle_consistency(self) -> "SyntheticDevice":
        if self.designation != "synthetic-only":
            raise ValueError("device must be synthetic-only")
        if self.status == DeviceLifecycleStatus.REPLACED and not self.replacement_id:
            raise ValueError("replaced device requires replacement identifier")
        if self.status not in {DeviceLifecycleStatus.ACTIVE, DeviceLifecycleStatus.REPLACED} and self.replacement_id:
            raise ValueError("replacement identifier only allowed for active or replaced devices")
        return self


_ALLOWED_TRANSITIONS: dict[DeviceLifecycleStatus, frozenset[DeviceLifecycleStatus]] = {
    DeviceLifecycleStatus.UNREGISTERED: frozenset({DeviceLifecycleStatus.PENDING_APPROVAL}),
    DeviceLifecycleStatus.PENDING_APPROVAL: frozenset({DeviceLifecycleStatus.ACTIVE, DeviceLifecycleStatus.REVOKED}),
    DeviceLifecycleStatus.ACTIVE: frozenset({DeviceLifecycleStatus.SUSPENDED, DeviceLifecycleStatus.REVOKED, DeviceLifecycleStatus.REPLACED}),
    DeviceLifecycleStatus.SUSPENDED: frozenset({DeviceLifecycleStatus.ACTIVE, DeviceLifecycleStatus.REVOKED, DeviceLifecycleStatus.REPLACED}),
    DeviceLifecycleStatus.REVOKED: frozenset(),
    DeviceLifecycleStatus.REPLACED: frozenset(),
}


class DeviceLifecycleDecision(ContractModel):
    outcome: str
    status: DeviceLifecycleStatus
    reason_code: str


def transition_device(device: SyntheticDevice, target: DeviceLifecycleStatus) -> DeviceLifecycleDecision:
    if target == DeviceLifecycleStatus.REPLACED and not device.replacement_id:
        return DeviceLifecycleDecision(outcome="DENY", status=device.status, reason_code="replacement_identifier_missing")
    if target not in _ALLOWED_TRANSITIONS.get(device.status, frozenset()):
        return DeviceLifecycleDecision(outcome="DENY", status=device.status, reason_code="invalid_transition")
    return DeviceLifecycleDecision(outcome="ALLOW", status=target, reason_code="explicit_transition")


def verify_device(device: Optional[SyntheticDevice]) -> str:
    if device is None:
        return "UNREGISTERED"
    if device.status == DeviceLifecycleStatus.ACTIVE:
        return "ACTIVE"
    if device.status == DeviceLifecycleStatus.PENDING_APPROVAL:
        return "PENDING_APPROVAL"
    if device.status == DeviceLifecycleStatus.SUSPENDED:
        return "SUSPENDED"
    if device.status == DeviceLifecycleStatus.REVOKED:
        return "REVOKED"
    if device.status == DeviceLifecycleStatus.REPLACED:
        return "REPLACED"
    return "UNREGISTERED"


class SessionStatus(StrEnum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"
    INVALID = "INVALID"
    OFFLINE_POLICY_UNCONFIGURED = "OFFLINE_POLICY_UNCONFIGURED"
    REAUTHENTICATION_REQUIRED = "REAUTHENTICATION_REQUIRED"


class OfflinePolicy(ContractModel):
    max_offline_seconds: Optional[int] = Field(default=None, ge=1)


class SyntheticSession(ContractModel):
    session_id: str = Field(min_length=2, max_length=128)
    subject_id: str = Field(min_length=2, max_length=128)
    issued_at: datetime
    expires_at: datetime
    revoked: bool = False
    designation: str = "synthetic-only"

    @model_validator(mode="after")
    def session_times_and_marker(self) -> "SyntheticSession":
        if self.designation != "synthetic-only":
            raise ValueError("session must be synthetic-only")
        issued = self.issued_at.replace(tzinfo=timezone.utc) if self.issued_at.tzinfo is None else self.issued_at.astimezone(timezone.utc)
        expires = self.expires_at.replace(tzinfo=timezone.utc) if self.expires_at.tzinfo is None else self.expires_at.astimezone(timezone.utc)
        if expires <= issued:
            raise ValueError("session expiry must be after issuance")
        return self


def validate_session(session: Optional[SyntheticSession], clock: FakeClock, offline: bool = False, policy: Optional[OfflinePolicy] = None) -> SessionStatus:
    if session is None:
        return SessionStatus.INVALID
    if session.revoked:
        return SessionStatus.REVOKED
    now = clock.now
    expires = session.expires_at.astimezone(timezone.utc) if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=timezone.utc)
    if now > expires:
        return SessionStatus.EXPIRED
    if offline:
        if policy is None or policy.max_offline_seconds is None:
            return SessionStatus.OFFLINE_POLICY_UNCONFIGURED
        issued = session.issued_at.astimezone(timezone.utc) if session.issued_at.tzinfo else session.issued_at.replace(tzinfo=timezone.utc)
        offline_seconds = int((now - issued).total_seconds())
        if offline_seconds > policy.max_offline_seconds:
            return SessionStatus.REAUTHENTICATION_REQUIRED
    return SessionStatus.ACTIVE


class SyntheticAuditEvent(ContractModel):
    event_id: str = Field(min_length=2, max_length=128)
    subject_id: Optional[str] = None
    issuer_id: Optional[str] = None
    session_id: Optional[str] = None
    device_id: Optional[str] = None
    action_id: str = Field(min_length=2, max_length=128)
    resource_type: str = Field(min_length=2, max_length=128)
    resource_id: str = Field(min_length=2, max_length=128)
    occurred_at: datetime
    outcome: str = Field(min_length=2, max_length=128)
    reason_code: Optional[str] = None
    designation: str = "synthetic-only"

    @model_validator(mode="after")
    def audit_binding_and_metadata(self) -> "SyntheticAuditEvent":
        if self.designation != "synthetic-only":
            raise ValueError("audit event must be synthetic-only")
        if self.occurred_at.tzinfo is None:
            raise ValueError("audit timestamp must include timezone")
        return self


class ProviderFailure(StrEnum):
    TIMEOUT = "timeout"
    EXCEPTION = "exception"
    MALFORMED = "malformed"
    UNAVAILABLE = "unavailable"


class FakeIdentityProvider:
    def __init__(self, identities: Iterable[SyntheticPrincipal] = (), unavailable: bool = False) -> None:
        self.identities = {item.subject_id: item for item in identities}
        self.unavailable = unavailable

    def resolve(self, subject_id: str) -> Optional[SyntheticPrincipal]:
        if self.unavailable:
            return None
        return self.identities.get(subject_id)


class FakeDeviceRegistry:
    def __init__(self, devices: Iterable[SyntheticDevice] = (), unavailable: bool = False) -> None:
        self.devices = {item.device_id: item for item in devices}
        self.unavailable = unavailable

    def lookup(self, device_id: str) -> Optional[SyntheticDevice]:
        if self.unavailable:
            return None
        return self.devices.get(device_id)
