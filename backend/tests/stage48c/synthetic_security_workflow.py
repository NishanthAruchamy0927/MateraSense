"""Minimal test-only orchestration across Stage48B synthetic security contracts."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import ValidationError

from stage48b_contracts import (
    AuthzOutcome,
    DeviceLifecycleStatus,
    FakeClock,
    OfflinePolicy,
    SessionStatus,
    SyntheticAuditEvent,
    SyntheticDevice,
    SyntheticPolicy,
    SyntheticPrincipal,
    SyntheticSession,
    evaluate_authorization,
    validate_session,
)


class ProviderUnavailable(RuntimeError):
    pass


class SyntheticIdentityProvider:
    def __init__(self, identity: Optional[SyntheticPrincipal], unavailable: bool = False, revoked: bool = False) -> None:
        self.identity = identity
        self.unavailable = unavailable
        self.revoked = revoked

    def resolve(self) -> Optional[SyntheticPrincipal]:
        if self.unavailable:
            raise ProviderUnavailable("synthetic identity provider unavailable")
        if self.revoked:
            return None
        return self.identity


class SyntheticDeviceRegistry:
    def __init__(self, device: Optional[SyntheticDevice], unavailable: bool = False) -> None:
        self.device = device
        self.unavailable = unavailable

    def lookup(self) -> Optional[SyntheticDevice]:
        if self.unavailable:
            raise ProviderUnavailable("synthetic device registry unavailable")
        return self.device


class SyntheticSessionProvider:
    def __init__(self, session: Optional[SyntheticSession], unavailable: bool = False) -> None:
        self.session = session
        self.unavailable = unavailable

    def validate(self) -> Optional[SyntheticSession]:
        if self.unavailable:
            raise ProviderUnavailable("synthetic session provider unavailable")
        return self.session


class SyntheticAuthorizationProvider:
    def __init__(self, policy: Optional[SyntheticPolicy], malformed: bool = False) -> None:
        self.policy = policy
        self.malformed = malformed

    def get_policy(self) -> Optional[SyntheticPolicy]:
        if self.malformed:
            return None
        return self.policy


def execute_workflow(
    *,
    identity_provider: SyntheticIdentityProvider,
    session_provider: SyntheticSessionProvider,
    device_registry: SyntheticDeviceRegistry,
    authorization_provider: SyntheticAuthorizationProvider,
    clock: FakeClock,
    permission: str,
    resource_id: str,
    offline: bool = False,
    offline_policy: Optional[OfflinePolicy] = None,
    edge_available: bool = True,
    client_actor_claim: Optional[str] = None,
    client_device_claim: Optional[str] = None,
    trusted_issuer_ids: tuple[str, ...] = ("synthetic-issuer-01",),
) -> dict:
    protected_action_executed = False
    audit_event = None

    try:
        principal = identity_provider.resolve()
    except ProviderUnavailable:
        result = {
            "outcome": "PROVIDER_UNAVAILABLE",
            "reason_code": "identity_provider_unavailable",
            "protected_action_executed": False,
            "audit_event": None,
        }
        return result

    if principal is None:
        return _deny("UNAUTHENTICATED", "identity_missing_or_revoked", permission, resource_id)

    if principal.issuer_id not in trusted_issuer_ids:
        return _deny("UNAUTHENTICATED", "issuer_mismatch", permission, resource_id)

    try:
        session = session_provider.validate()
    except ProviderUnavailable:
        return _deny("PROVIDER_UNAVAILABLE", "session_provider_unavailable", permission, resource_id, principal=principal)

    session_status = validate_session(session, clock, offline=offline, policy=offline_policy)
    if session_status != SessionStatus.ACTIVE:
        return _deny("SESSION_INVALID", f"session_{session_status.value.lower()}", permission, resource_id, principal=principal, session=session)

    if not edge_available:
        return _deny("PROVIDER_UNAVAILABLE", "edge_server_unavailable", permission, resource_id, principal=principal, session=session)

    try:
        device = device_registry.lookup()
    except ProviderUnavailable:
        return _deny("PROVIDER_UNAVAILABLE", "device_registry_unavailable", permission, resource_id, principal=principal, session=session)

    if device is None:
        device_status = "UNREGISTERED"
    else:
        device_status = device.status.value
    if device_status != DeviceLifecycleStatus.ACTIVE.value:
        return _deny("DEVICE_INVALID", f"device_{device_status.lower()}", permission, resource_id, principal=principal, session=session, device=device)

    if client_actor_claim and client_actor_claim != principal.subject_id:
        return _deny("UNAUTHENTICATED", "client_actor_mismatch", permission, resource_id, principal=principal, session=session, device=device)

    if client_device_claim and device and client_device_claim != device.device_id:
        return _deny("DEVICE_INVALID", "client_device_mismatch", permission, resource_id, principal=principal, session=session, device=device)

    policy = authorization_provider.get_policy()
    if policy is None:
        if authorization_provider.malformed:
            return _deny("PROVIDER_UNAVAILABLE", "authorization_malformed_provider_response", permission, resource_id, principal=principal, session=session, device=device)
        return _deny("POLICY_UNCONFIGURED", "missing_policy", permission, resource_id, principal=principal, session=session, device=device)

    decision = evaluate_authorization(principal, permission, resource_id, policy)
    if decision.outcome == AuthzOutcome.SCOPE_DENIED:
        outcome = "SCOPE_DENIED"
    elif decision.outcome == AuthzOutcome.UNAUTHENTICATED:
        outcome = "UNAUTHENTICATED"
    elif decision.outcome == AuthzOutcome.APPROVAL_REQUIRED:
        outcome = "PERMISSION_DENIED"
    elif decision.outcome == AuthzOutcome.DENY:
        outcome = "PERMISSION_DENIED"
    elif decision.outcome == AuthzOutcome.ALLOW:
        outcome = "ALLOW"
        protected_action_executed = True
    else:
        outcome = "PERMISSION_DENIED"

    audit_event = _audit(
        principal=principal,
        session=session,
        device=device,
        permission=permission,
        resource_id=resource_id,
        outcome="success" if outcome == "ALLOW" else "denied",
        reason_code=decision.reason_code,
    )
    return {
        "outcome": outcome,
        "reason_code": decision.reason_code,
        "protected_action_executed": protected_action_executed,
        "audit_event": audit_event,
    }


def _deny(
    outcome: str,
    reason_code: str,
    permission: str,
    resource_id: str,
    *,
    principal: Optional[SyntheticPrincipal] = None,
    session: Optional[SyntheticSession] = None,
    device: Optional[SyntheticDevice] = None,
) -> dict:
    audit_event = _audit(
        principal=principal,
        session=session,
        device=device,
        permission=permission,
        resource_id=resource_id,
        outcome="denied",
        reason_code=reason_code,
    )
    return {
        "outcome": outcome,
        "reason_code": reason_code,
        "protected_action_executed": False,
        "audit_event": audit_event,
    }


def _audit(
    *,
    principal: Optional[SyntheticPrincipal],
    session: Optional[SyntheticSession],
    device: Optional[SyntheticDevice],
    permission: str,
    resource_id: str,
    outcome: str,
    reason_code: str,
) -> Optional[dict]:
    if principal is None:
        subject_id = None
        issuer_id = None
        session_id = None
    else:
        subject_id = principal.subject_id
        issuer_id = principal.issuer_id
        session_id = session.session_id if session else principal.session_id
    device_id = device.device_id if device else None
    try:
        event = SyntheticAuditEvent(
            event_id=f"synthetic-audit-{reason_code}",
            subject_id=subject_id,
            issuer_id=issuer_id,
            session_id=session_id,
            device_id=device_id,
            action_id=permission,
            resource_type="synthetic-patient",
            resource_id=resource_id,
            occurred_at=datetime(2026, 12, 16, 12, 0, tzinfo=__import__("datetime").timezone.utc),
            outcome=outcome,
            reason_code=reason_code,
            designation="synthetic-only",
        )
        return event.model_dump(mode="json")
    except ValidationError:
        return None
