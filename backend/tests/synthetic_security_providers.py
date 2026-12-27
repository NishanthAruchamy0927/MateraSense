"""In-memory synthetic provider doubles for Stage44A contract tests only."""
from __future__ import annotations

from typing import Iterable, Optional

from security_contracts import (
    AuditEvent,
    AuthorizationDecision,
    AuthorizationOutcome,
    AuthorizationRequest,
    DeviceIdentity,
    DeviceLookup,
    DeviceStatus,
    DeviceVerification,
    DeviceVerificationOutcome,
    IdentityLookup,
    ProviderUnavailable,
    ResourceReference,
    StaffIdentity,
    SyntheticPolicyRule,
    audit_event_from_mapping,
)


class FakeIdentityProvider:
    def __init__(
        self, identities: Iterable[StaffIdentity] = (), *, available: bool = True
    ) -> None:
        self.available = available
        self._identities: dict[tuple[str, str], StaffIdentity] = {}
        for identity in identities:
            if identity.designation != "synthetic-only":
                raise ValueError("fake identity providers accept synthetic-only identities")
            key = (identity.issuer_id, identity.subject_id)
            if key in self._identities:
                raise ValueError("duplicate synthetic identity lookup key")
            self._identities[key] = identity

    def resolve(self, lookup: IdentityLookup) -> Optional[StaffIdentity]:
        if not self.available:
            raise ProviderUnavailable("synthetic identity provider is unavailable")
        return self._identities.get((lookup.issuer_id, lookup.subject_id))


class FakeAuthorizationProvider:
    def __init__(
        self,
        *,
        known_roles: Iterable[str],
        known_permissions: Iterable[str],
        known_resources: Iterable[tuple[str, str]],
        rules: Iterable[SyntheticPolicyRule],
        facility_scoped_resource_types: Iterable[str] = (),
        available: bool = True,
        malformed_result: object = None,
    ) -> None:
        self.known_roles = frozenset(known_roles)
        self.known_permissions = frozenset(known_permissions)
        self.known_resources = frozenset(known_resources)
        self.rules = tuple(rules)
        self.facility_scoped_resource_types = frozenset(facility_scoped_resource_types)
        self.available = available
        self.malformed_result = malformed_result
        if any(rule.designation != "synthetic-only" for rule in self.rules):
            raise ValueError("fake authorization policies must be explicitly synthetic")

    def authorize(self, request: AuthorizationRequest) -> object:
        if not self.available:
            raise ProviderUnavailable("synthetic authorization provider is unavailable")
        if self.malformed_result is not None:
            return self.malformed_result

        identity = request.identity
        if identity is None:
            return self._decision(
                AuthorizationOutcome.INSUFFICIENT_CONTEXT,
                "missing_identity",
                "validated staff identity is required",
                request.permission_id,
                request.resource,
            )
        if identity.designation != "synthetic-only":
            return self._decision(
                AuthorizationOutcome.DENY,
                "unrecognized_identity_source",
                "identity is outside this synthetic contract provider",
                request.permission_id,
                request.resource,
            )
        if identity.status.value != "active":
            return self._decision(
                AuthorizationOutcome.DENY,
                "identity_not_active",
                "identity status is not active",
                request.permission_id,
                request.resource,
            )
        if request.permission_id not in self.known_permissions:
            return self._decision(
                AuthorizationOutcome.DENY,
                "unknown_permission",
                "permission is not defined by the supplied synthetic test policy",
                request.permission_id,
                request.resource,
            )
        resource = request.resource
        if resource is not None:
            resource_key = (resource.resource_type, resource.resource_id)
            if resource_key not in self.known_resources:
                return self._decision(
                    AuthorizationOutcome.DENY,
                    "unknown_resource",
                    "resource is not defined by the supplied synthetic test policy",
                    request.permission_id,
                    resource,
                )
        if not identity.role_ids:
            return self._decision(
                AuthorizationOutcome.INSUFFICIENT_CONTEXT,
                "missing_role",
                "at least one validated role is required",
                request.permission_id,
                request.resource,
            )
        if not set(identity.role_ids).issubset(self.known_roles):
            return self._decision(
                AuthorizationOutcome.DENY,
                "unknown_role",
                "identity contains a role not defined by the supplied synthetic policy",
                request.permission_id,
                request.resource,
            )

        facility_id = resource.facility_id if resource is not None else None
        requires_scope = (
            resource is not None
            and (
                resource.resource_type in self.facility_scoped_resource_types
                or facility_id is not None
            )
        )
        if requires_scope:
            if facility_id is None or identity.facility_ids is None:
                return self._decision(
                    AuthorizationOutcome.INSUFFICIENT_CONTEXT,
                    "facility_scope_missing",
                    "facility scope is required but unavailable",
                    request.permission_id,
                    request.resource,
                )
            if facility_id not in identity.facility_ids:
                return self._decision(
                    AuthorizationOutcome.INSUFFICIENT_CONTEXT,
                    "facility_scope_mismatch",
                    "identity is not scoped to the requested facility",
                    request.permission_id,
                    request.resource,
                )

        matches = [
            rule
            for rule in self.rules
            if rule.role_id in identity.role_ids
            and rule.permission_id == request.permission_id
            and rule.resource_type
            == (resource.resource_type if resource is not None else None)
            and (rule.facility_id is None or rule.facility_id == facility_id)
        ]
        if not matches:
            return self._decision(
                AuthorizationOutcome.DENY,
                "no_matching_rule",
                "no explicit synthetic policy rule matched",
                request.permission_id,
                request.resource,
            )
        effects = {rule.effect.value for rule in matches}
        if len(effects) != 1:
            return self._decision(
                AuthorizationOutcome.DENY,
                "conflicting_policy_rules",
                "conflicting synthetic policy rules fail closed",
                request.permission_id,
                request.resource,
            )
        effect = matches[0].effect.value
        outcome = (
            AuthorizationOutcome.ALLOW
            if effect == "allow"
            else AuthorizationOutcome.DENY
        )
        return self._decision(
            outcome,
            "explicit_test_policy_match",
            "decision came from an explicit synthetic test rule",
            request.permission_id,
            request.resource,
        )

    @staticmethod
    def _decision(
        outcome: AuthorizationOutcome,
        reason_code: str,
        explanation: str,
        permission_id: str,
        resource: Optional[ResourceReference],
    ) -> AuthorizationDecision:
        return AuthorizationDecision(
            outcome=outcome,
            reason_code=reason_code,
            explanation=explanation,
            permission_id=permission_id,
            resource=resource,
        )


class FakeDeviceRegistry:
    def __init__(
        self,
        devices: Iterable[DeviceIdentity] = (),
        *,
        available: bool = True,
        malformed_result: object = None,
    ) -> None:
        self.available = available
        self.malformed_result = malformed_result
        self._devices: dict[str, DeviceIdentity] = {}
        for device in devices:
            if device.designation != "synthetic-only":
                raise ValueError("fake device registries accept synthetic-only devices")
            if device.status == DeviceStatus.UNKNOWN:
                raise ValueError("unknown devices are lookup outcomes, not registry entries")
            if device.device_id in self._devices:
                raise ValueError("duplicate synthetic device identifier")
            self._devices[device.device_id] = device

    def lookup(self, lookup: DeviceLookup) -> object:
        if not self.available:
            raise ProviderUnavailable("synthetic device registry is unavailable")
        if self.malformed_result is not None:
            return self.malformed_result
        device = self._devices.get(lookup.client_supplied_device_id)
        if device is None:
            return DeviceVerification(
                outcome=DeviceVerificationOutcome.UNKNOWN,
                reason_code="device_not_registered",
            )
        outcome = {
            DeviceStatus.ACTIVE: DeviceVerificationOutcome.ACTIVE,
            DeviceStatus.SUSPENDED: DeviceVerificationOutcome.SUSPENDED,
            DeviceStatus.REVOKED: DeviceVerificationOutcome.REVOKED,
        }[device.status]
        return DeviceVerification(
            outcome=outcome,
            identity=device,
            reason_code=f"registry_device_{device.status.value}",
        )


class SyntheticAuditProvider:
    """Validates and stores events in memory; it is not an audit persistence service."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    @property
    def events(self) -> tuple[AuditEvent, ...]:
        return tuple(self._events)

    def validate(self, event: object) -> AuditEvent:
        return audit_event_from_mapping(event)

    def record(self, event: object) -> AuditEvent:
        validated = self.validate(event)
        if validated.designation != "synthetic-only":
            raise ValueError("synthetic audit provider accepts synthetic-only events")
        self._events.append(validated)
        return validated
