"""Provider-neutral security data contracts for synthetic tests only.

These contracts are intentionally outside ``app`` and are not wired into FastAPI,
database models, frontend storage, or synchronization behavior.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from enum import StrEnum
from typing import Annotated, Any, Literal, Optional, Protocol

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)


_IDENTIFIER_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:@/-]{1,127}$"
ContractIdentifier = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=128,
        pattern=_IDENTIFIER_PATTERN,
    ),
]
RoleIdentifier = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,63}$",
    ),
]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IdentityStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    UNKNOWN = "unknown"


class StaffIdentity(ContractModel):
    """A provider-validated identity shape, not proof of a real login."""

    issuer_id: ContractIdentifier
    subject_id: ContractIdentifier
    status: IdentityStatus
    role_ids: tuple[RoleIdentifier, ...] = ()
    facility_ids: Optional[frozenset[ContractIdentifier]] = None
    authentication_context: Optional[ContractIdentifier] = None
    designation: Literal["synthetic-only"] = "synthetic-only"

    @field_validator("role_ids")
    @classmethod
    def role_ids_must_be_unique(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(value)) != len(value):
            raise ValueError("role identifiers must be unique")
        return value


class IdentityLookup(ContractModel):
    issuer_id: ContractIdentifier
    subject_id: ContractIdentifier


class DeviceStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    UNKNOWN = "unknown"


class DeviceKind(StrEnum):
    TABLET = "tablet"
    EDGE_SERVER = "edge_server"
    TEST_CLIENT = "test_client"


class EnrollmentStatus(StrEnum):
    ENROLLED = "enrolled"
    NOT_ENROLLED = "not_enrolled"
    REVOKED = "revoked"


class DeviceIdentity(ContractModel):
    """A registry-returned synthetic device record, separate from a client ID string."""

    registry_id: ContractIdentifier
    device_id: ContractIdentifier
    status: DeviceStatus
    device_kind: DeviceKind
    enrollment_status: EnrollmentStatus
    facility_id: Optional[ContractIdentifier] = None
    designation: Literal["synthetic-only"] = "synthetic-only"

    @model_validator(mode="after")
    def enrollment_matches_status(self) -> "DeviceIdentity":
        if self.status == DeviceStatus.REVOKED and self.enrollment_status != EnrollmentStatus.REVOKED:
            raise ValueError("revoked devices must have revoked enrollment state")
        if self.status in {DeviceStatus.ACTIVE, DeviceStatus.SUSPENDED} and self.enrollment_status != EnrollmentStatus.ENROLLED:
            raise ValueError("active or suspended devices must be enrolled")
        if self.status == DeviceStatus.UNKNOWN and self.enrollment_status != EnrollmentStatus.NOT_ENROLLED:
            raise ValueError("unknown devices must not be marked enrolled")
        return self


class DeviceLookup(ContractModel):
    """An untrusted identifier presented for registry lookup, not a verified device."""

    client_supplied_device_id: ContractIdentifier


class ResourceReference(ContractModel):
    resource_type: ContractIdentifier
    resource_id: ContractIdentifier
    facility_id: Optional[ContractIdentifier] = None


class AuthorizationOutcome(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    INSUFFICIENT_CONTEXT = "insufficient_context"


class AuthorizationDecision(ContractModel):
    outcome: AuthorizationOutcome
    reason_code: ContractIdentifier
    explanation: str = Field(min_length=1, max_length=512)
    permission_id: ContractIdentifier
    resource: Optional[ResourceReference] = None

    @property
    def is_allowed(self) -> bool:
        return self.outcome == AuthorizationOutcome.ALLOW


class AuthorizationRequest(ContractModel):
    identity: Optional[StaffIdentity]
    permission_id: ContractIdentifier
    resource: Optional[ResourceReference] = None


class RuleEffect(StrEnum):
    ALLOW = "allow"
    DENY = "deny"


class SyntheticPolicyRule(ContractModel):
    role_id: RoleIdentifier
    permission_id: ContractIdentifier
    resource_type: Optional[ContractIdentifier] = None
    effect: RuleEffect
    facility_id: Optional[ContractIdentifier] = None
    designation: Literal["synthetic-only"] = "synthetic-only"


class ProviderUnavailable(RuntimeError):
    """A test provider failure; contract callers must not convert it to allow."""


class IdentityProvider(Protocol):
    def resolve(self, lookup: IdentityLookup) -> Optional[StaffIdentity]: ...


class AuthorizationProvider(Protocol):
    def authorize(self, request: AuthorizationRequest) -> object: ...


class DeviceRegistry(Protocol):
    def lookup(self, lookup: DeviceLookup) -> object: ...


def fail_closed_identity_lookup(
    provider: IdentityProvider, issuer_id: Optional[str], subject_id: Optional[str]
) -> Optional[StaffIdentity]:
    """Resolve only a matching active-provider record; any expected uncertainty returns no identity."""
    try:
        lookup = IdentityLookup(issuer_id=issuer_id, subject_id=subject_id)
    except ValidationError:
        return None
    try:
        result = provider.resolve(lookup)
    except ProviderUnavailable:
        return None
    if result is None:
        return None
    try:
        identity = StaffIdentity.model_validate(result)
    except ValidationError:
        return None
    if identity.issuer_id != lookup.issuer_id or identity.subject_id != lookup.subject_id:
        return None
    return identity


def _decision(
    outcome: AuthorizationOutcome,
    reason_code: str,
    explanation: str,
    request: AuthorizationRequest,
) -> AuthorizationDecision:
    return AuthorizationDecision(
        outcome=outcome,
        reason_code=reason_code,
        explanation=explanation,
        permission_id=request.permission_id,
        resource=request.resource,
    )


def fail_closed_authorize(
    provider: AuthorizationProvider, request: AuthorizationRequest
) -> AuthorizationDecision:
    """Validate provider output and map only known provider failures to an explicit denial."""
    try:
        result = provider.authorize(request)
    except ProviderUnavailable:
        return _decision(
            AuthorizationOutcome.DENY,
            "authorization_provider_unavailable",
            "authorization provider unavailable",
            request,
        )
    try:
        decision = AuthorizationDecision.model_validate(result)
    except ValidationError:
        return _decision(
            AuthorizationOutcome.DENY,
            "malformed_authorization_decision",
            "authorization decision was invalid",
            request,
        )
    if decision.permission_id != request.permission_id or decision.resource != request.resource:
        return _decision(
            AuthorizationOutcome.DENY,
            "malformed_authorization_decision",
            "authorization decision did not match the requested permission and resource",
            request,
        )
    return decision


class DeviceVerificationOutcome(StrEnum):
    ACTIVE = "active"
    UNKNOWN = "unknown"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"


class DeviceVerification(ContractModel):
    outcome: DeviceVerificationOutcome
    identity: Optional[DeviceIdentity] = None
    reason_code: ContractIdentifier

    @model_validator(mode="after")
    def verified_status_has_matching_identity(self) -> "DeviceVerification":
        expected = {
            DeviceVerificationOutcome.ACTIVE: DeviceStatus.ACTIVE,
            DeviceVerificationOutcome.SUSPENDED: DeviceStatus.SUSPENDED,
            DeviceVerificationOutcome.REVOKED: DeviceStatus.REVOKED,
        }
        if self.outcome in expected:
            if self.identity is None or self.identity.status != expected[self.outcome]:
                raise ValueError("verified device outcome requires a matching registry identity")
        elif self.identity is not None:
            raise ValueError("unverified device outcomes must not carry a registry identity")
        return self

    @property
    def is_verified_active(self) -> bool:
        return self.outcome == DeviceVerificationOutcome.ACTIVE and self.identity is not None


def fail_closed_device_lookup(
    registry: DeviceRegistry, client_supplied_device_id: Optional[str]
) -> DeviceVerification:
    try:
        lookup = DeviceLookup(client_supplied_device_id=client_supplied_device_id)
    except ValidationError:
        return DeviceVerification(
            outcome=DeviceVerificationOutcome.INVALID,
            reason_code="malformed_device_identifier",
        )
    try:
        result = registry.lookup(lookup)
    except ProviderUnavailable:
        return DeviceVerification(
            outcome=DeviceVerificationOutcome.UNAVAILABLE,
            reason_code="device_registry_unavailable",
        )
    try:
        verification = DeviceVerification.model_validate(result)
    except ValidationError:
        return DeviceVerification(
            outcome=DeviceVerificationOutcome.INVALID,
            reason_code="malformed_device_verification",
        )
    if (
        verification.identity is not None
        and (
            verification.identity.device_id != lookup.client_supplied_device_id
            or verification.identity.designation != "synthetic-only"
        )
    ):
        return DeviceVerification(
            outcome=DeviceVerificationOutcome.INVALID,
            reason_code="device_registry_identity_mismatch",
        )
    return verification


class AttributionStatus(StrEnum):
    VERIFIED = "verified"
    SELF_DECLARED = "self_declared"
    MISSING = "missing"


class AttributionSource(StrEnum):
    PROVIDER = "provider"
    CLIENT = "client"
    NONE = "none"


class ActorAttribution(ContractModel):
    status: AttributionStatus
    source: AttributionSource
    subject_id: Optional[ContractIdentifier] = None
    issuer_id: Optional[ContractIdentifier] = None
    client_claim_present: bool = False

    @model_validator(mode="after")
    def attribution_fields_are_consistent(self) -> "ActorAttribution":
        if self.status == AttributionStatus.VERIFIED:
            if self.source != AttributionSource.PROVIDER or not self.subject_id or not self.issuer_id:
                raise ValueError("verified actor attribution requires provider issuer and subject")
            if self.client_claim_present:
                raise ValueError("verified actor attribution cannot be asserted by a client claim")
        elif self.status == AttributionStatus.SELF_DECLARED:
            if self.source != AttributionSource.CLIENT or not self.client_claim_present:
                raise ValueError("self-declared actor attribution must identify an untrusted client claim")
            if self.subject_id is not None or self.issuer_id is not None:
                raise ValueError("client claims must not populate verified actor identifiers")
        elif (
            self.source != AttributionSource.NONE
            or self.client_claim_present
            or self.subject_id is not None
            or self.issuer_id is not None
        ):
            raise ValueError("missing actor attribution must not contain identity claims")
        return self

    @classmethod
    def from_identity(cls, identity: StaffIdentity) -> "ActorAttribution":
        if identity.status != IdentityStatus.ACTIVE:
            raise ValueError("inactive or unknown identity cannot be marked verified")
        return cls(
            status=AttributionStatus.VERIFIED,
            source=AttributionSource.PROVIDER,
            subject_id=identity.subject_id,
            issuer_id=identity.issuer_id,
        )

    @classmethod
    def from_untrusted_claim(cls, claim: Optional[str]) -> "ActorAttribution":
        if claim and claim.strip():
            return cls(
                status=AttributionStatus.SELF_DECLARED,
                source=AttributionSource.CLIENT,
                client_claim_present=True,
            )
        return cls(status=AttributionStatus.MISSING, source=AttributionSource.NONE)


class DeviceAttribution(ContractModel):
    status: AttributionStatus
    source: AttributionSource
    device_id: Optional[ContractIdentifier] = None
    registry_id: Optional[ContractIdentifier] = None
    client_claim_present: bool = False

    @model_validator(mode="after")
    def attribution_fields_are_consistent(self) -> "DeviceAttribution":
        if self.status == AttributionStatus.VERIFIED:
            if self.source != AttributionSource.PROVIDER or not self.device_id or not self.registry_id:
                raise ValueError("verified device attribution requires registry and device identifiers")
            if self.client_claim_present:
                raise ValueError("verified device attribution cannot be asserted by a client claim")
        elif self.status == AttributionStatus.SELF_DECLARED:
            if self.source != AttributionSource.CLIENT or not self.client_claim_present:
                raise ValueError("self-declared device attribution must identify an untrusted client claim")
            if self.device_id is not None or self.registry_id is not None:
                raise ValueError("client device claims must not populate verified device identifiers")
        elif (
            self.source != AttributionSource.NONE
            or self.client_claim_present
            or self.device_id is not None
            or self.registry_id is not None
        ):
            raise ValueError("missing device attribution must not contain device claims")
        return self

    @classmethod
    def from_device(cls, verification: DeviceVerification) -> "DeviceAttribution":
        if not verification.is_verified_active or verification.identity is None:
            raise ValueError("only an active registry-verified device can be attributed as verified")
        return cls(
            status=AttributionStatus.VERIFIED,
            source=AttributionSource.PROVIDER,
            device_id=verification.identity.device_id,
            registry_id=verification.identity.registry_id,
        )

    @classmethod
    def from_untrusted_claim(cls, claim: Optional[str]) -> "DeviceAttribution":
        if claim and claim.strip():
            return cls(
                status=AttributionStatus.SELF_DECLARED,
                source=AttributionSource.CLIENT,
                client_claim_present=True,
            )
        return cls(status=AttributionStatus.MISSING, source=AttributionSource.NONE)


class AuditOutcome(StrEnum):
    SUCCESS = "success"
    DENIED = "denied"
    REJECTED = "rejected"
    CONFLICT = "conflict"
    ERROR = "error"


_SENSITIVE_METADATA_KEY_PARTS = (
    "password",
    "token",
    "secret",
    "credential",
    "authorization",
    "cookie",
    "apikey",
    "privatekey",
)


def _validate_audit_metadata(value: Any, *, path: str = "metadata", depth: int = 0) -> None:
    if depth > 8:
        raise ValueError(f"{path} exceeds the supported nesting depth")
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} must not contain non-finite numbers")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_audit_metadata(item, path=f"{path}[{index}]", depth=depth + 1)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key.strip():
                raise ValueError(f"{path} keys must be non-empty strings")
            normalized = re.sub(r"[^a-z0-9]", "", key.lower())
            if any(part in normalized for part in _SENSITIVE_METADATA_KEY_PARTS):
                raise ValueError(f"{path}.{key} is a prohibited sensitive field")
            _validate_audit_metadata(item, path=f"{path}.{key}", depth=depth + 1)
        return
    raise ValueError(f"{path} contains a non-JSON value")


class AuditEvent(ContractModel):
    event_id: ContractIdentifier
    event_type: ContractIdentifier
    occurred_at: datetime
    actor: ActorAttribution
    device: DeviceAttribution
    action_id: ContractIdentifier
    resource: Optional[ResourceReference] = None
    outcome: AuditOutcome
    reason_code: Optional[ContractIdentifier] = None
    session_id: Optional[ContractIdentifier] = None
    operation_id: Optional[ContractIdentifier] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    designation: Literal["synthetic-only"] = "synthetic-only"

    @field_validator("occurred_at")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("audit timestamp must include a timezone")
        return value.astimezone(timezone.utc)

    @field_validator("metadata")
    @classmethod
    def metadata_must_be_safe_json(cls, value: dict[str, Any]) -> dict[str, Any]:
        _validate_audit_metadata(value)
        return value

    def canonical_json(self) -> str:
        """Return stable JSON for contract tests; this is not a tamper-proof signature."""
        return json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )


def audit_event_from_mapping(value: object) -> AuditEvent:
    """Validate a proposed synthetic audit event without touching audit persistence."""
    return AuditEvent.model_validate(value)
