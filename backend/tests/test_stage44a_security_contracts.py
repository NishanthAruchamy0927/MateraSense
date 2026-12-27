from __future__ import annotations

import json
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pytest
from pydantic import ValidationError

import synthetic_harness
from security_contracts import (
    ActorAttribution,
    AuditEvent,
    AuditOutcome,
    AttributionSource,
    AttributionStatus,
    AuthorizationDecision,
    AuthorizationOutcome,
    AuthorizationRequest,
    DeviceAttribution,
    DeviceIdentity,
    DeviceKind,
    DeviceStatus,
    DeviceVerification,
    DeviceVerificationOutcome,
    EnrollmentStatus,
    IdentityStatus,
    ResourceReference,
    StaffIdentity,
    SyntheticPolicyRule,
    RuleEffect,
    fail_closed_authorize,
    fail_closed_device_lookup,
    fail_closed_identity_lookup,
)
from synthetic_security_providers import (
    FakeAuthorizationProvider,
    FakeDeviceRegistry,
    FakeIdentityProvider,
    SyntheticAuditProvider,
)


@pytest.fixture
def isolated_synthetic_run(monkeypatch):
    evidence_directory = (
        synthetic_harness.PROJECT_ROOT
        / "research"
        / "stage44a_provider_neutral_security_contracts_evidence"
    )
    monkeypatch.setattr(
        synthetic_harness, "EVIDENCE_DIRECTORY", evidence_directory
    )
    run = synthetic_harness.create_synthetic_run(
        evidence_directory=evidence_directory
    )
    try:
        yield run
    finally:
        run.close()


def _identity(
    *,
    subject_id: str = "synthetic-staff-01",
    status: IdentityStatus = IdentityStatus.ACTIVE,
    role_ids: tuple[str, ...] = ("synthetic-role-observer",),
    facility_ids: Optional[frozenset[str]] = frozenset({"synthetic-facility-01"}),
) -> StaffIdentity:
    return StaffIdentity(
        issuer_id="synthetic-issuer-01",
        subject_id=subject_id,
        status=status,
        role_ids=role_ids,
        facility_ids=facility_ids,
        authentication_context="synthetic-auth-context",
    )


def _device(
    *,
    device_id: str = "synthetic-device-01",
    status: DeviceStatus = DeviceStatus.ACTIVE,
) -> DeviceIdentity:
    enrollment_status = {
        DeviceStatus.ACTIVE: EnrollmentStatus.ENROLLED,
        DeviceStatus.SUSPENDED: EnrollmentStatus.ENROLLED,
        DeviceStatus.REVOKED: EnrollmentStatus.REVOKED,
        DeviceStatus.UNKNOWN: EnrollmentStatus.NOT_ENROLLED,
    }[status]
    return DeviceIdentity(
        registry_id="synthetic-registry-01",
        device_id=device_id,
        status=status,
        device_kind=DeviceKind.TABLET,
        enrollment_status=enrollment_status,
        facility_id="synthetic-facility-01",
    )


def _resource(*, resource_id: str = "synthetic-resource-01", facility_id: Optional[str] = None) -> ResourceReference:
    return ResourceReference(
        resource_type="synthetic-resource-type",
        resource_id=resource_id,
        facility_id=facility_id,
    )


def _authorization_provider(
    *,
    effect: Optional[RuleEffect] = RuleEffect.ALLOW,
    available: bool = True,
    malformed_result: object = None,
) -> FakeAuthorizationProvider:
    rules = ()
    if effect is not None:
        rules = (
            SyntheticPolicyRule(
                role_id="synthetic-role-observer",
                permission_id="synthetic-permission-view",
                resource_type="synthetic-resource-type",
                effect=effect,
                designation="synthetic-only",
            ),
        )
    return FakeAuthorizationProvider(
        known_roles=("synthetic-role-observer",),
        known_permissions=("synthetic-permission-view",),
        known_resources=(("synthetic-resource-type", "synthetic-resource-01"),),
        rules=rules,
        facility_scoped_resource_types=("synthetic-resource-type",),
        available=available,
        malformed_result=malformed_result,
    )


def _request(
    *,
    identity: Optional[StaffIdentity] = None,
    permission_id: str = "synthetic-permission-view",
    resource: Optional[ResourceReference] = None,
) -> AuthorizationRequest:
    return AuthorizationRequest(
        identity=identity if identity is not None else _identity(),
        permission_id=permission_id,
        resource=resource or _resource(facility_id="synthetic-facility-01"),
    )


def _event(
    *,
    actor: Optional[ActorAttribution] = None,
    device: Optional[DeviceAttribution] = None,
    **overrides: object,
) -> AuditEvent:
    values: dict[str, object] = {
        "event_id": "synthetic-event-01",
        "event_type": "synthetic.audit.contract_test",
        "occurred_at": datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc),
        "actor": actor or ActorAttribution(status=AttributionStatus.MISSING, source=AttributionSource.NONE),
        "device": device or DeviceAttribution(status=AttributionStatus.MISSING, source=AttributionSource.NONE),
        "action_id": "synthetic-action-read",
        "resource": _resource(facility_id="synthetic-facility-01"),
        "outcome": AuditOutcome.SUCCESS,
        "reason_code": "synthetic-test-reason",
        "session_id": "synthetic-session-01",
        "operation_id": "synthetic-operation-01",
        "metadata": {"source": "synthetic-test", "sequence": 1},
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return AuditEvent.model_validate(values)


def test_valid_synthetic_identity_is_provider_neutral(isolated_synthetic_run) -> None:
    identity = _identity()
    provider = FakeIdentityProvider((identity,))
    resolved = fail_closed_identity_lookup(
        provider, identity.issuer_id, identity.subject_id
    )
    assert resolved == identity
    assert resolved.designation == "synthetic-only"
    assert identity.authentication_context == "synthetic-auth-context"


@pytest.mark.parametrize("subject_id", [None, "", " ", "bad subject", "$invalid"])
def test_missing_empty_or_malformed_subject_is_rejected(
    isolated_synthetic_run, subject_id: Optional[str]
) -> None:
    with pytest.raises(ValidationError):
        StaffIdentity(
            issuer_id="synthetic-issuer-01",
            subject_id=subject_id,
            status=IdentityStatus.ACTIVE,
        )


def test_unknown_issuer_and_missing_identity_return_no_principal(isolated_synthetic_run) -> None:
    identity = _identity()
    provider = FakeIdentityProvider((identity,))
    assert fail_closed_identity_lookup(
        provider, "synthetic-unknown-issuer", identity.subject_id
    ) is None
    assert fail_closed_identity_lookup(
        provider, identity.issuer_id, "synthetic-unknown-subject"
    ) is None
    assert fail_closed_identity_lookup(provider, None, identity.subject_id) is None


def test_inactive_identity_is_returned_as_inactive_not_upgraded(isolated_synthetic_run) -> None:
    inactive = _identity(status=IdentityStatus.INACTIVE)
    resolved = fail_closed_identity_lookup(
        FakeIdentityProvider((inactive,)), inactive.issuer_id, inactive.subject_id
    )
    assert resolved is not None
    assert resolved.status == IdentityStatus.INACTIVE


@pytest.mark.parametrize("role_id", ["", " ", "bad role", "$bad"])
def test_invalid_role_identifiers_are_rejected(
    isolated_synthetic_run, role_id: str
) -> None:
    with pytest.raises(ValidationError):
        _identity(role_ids=(role_id,))


def test_duplicate_role_identifiers_are_rejected(isolated_synthetic_run) -> None:
    with pytest.raises(ValidationError, match="unique"):
        _identity(role_ids=("synthetic-role-observer", "synthetic-role-observer"))


def test_identity_provider_failure_fails_closed(isolated_synthetic_run) -> None:
    identity = _identity()
    unavailable = FakeIdentityProvider((identity,), available=False)
    assert fail_closed_identity_lookup(
        unavailable, identity.issuer_id, identity.subject_id
    ) is None


def test_explicit_authorization_allow_comes_from_supplied_rule(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(),
        _request(identity=_identity()),
    )
    assert decision.outcome == AuthorizationOutcome.ALLOW
    assert decision.reason_code == "explicit_test_policy_match"


def test_resource_free_authorization_requires_an_explicit_global_rule(
    isolated_synthetic_run,
) -> None:
    provider = FakeAuthorizationProvider(
        known_roles=("synthetic-role-observer",),
        known_permissions=("synthetic-permission-view",),
        known_resources=(),
        rules=(
            SyntheticPolicyRule(
                role_id="synthetic-role-observer",
                permission_id="synthetic-permission-view",
                resource_type=None,
                effect=RuleEffect.ALLOW,
            ),
        ),
    )
    decision = fail_closed_authorize(
        provider,
        AuthorizationRequest(
            identity=_identity(),
            permission_id="synthetic-permission-view",
            resource=None,
        ),
    )
    assert decision.outcome == AuthorizationOutcome.ALLOW
    assert decision.resource is None


def test_explicit_authorization_deny_is_preserved(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(effect=RuleEffect.DENY),
        _request(identity=_identity()),
    )
    assert decision.outcome == AuthorizationOutcome.DENY


def test_missing_identity_is_insufficient_context(isolated_synthetic_run) -> None:
    request = AuthorizationRequest(
        identity=None,
        permission_id="synthetic-permission-view",
        resource=_resource(facility_id="synthetic-facility-01"),
    )
    decision = fail_closed_authorize(_authorization_provider(), request)
    assert decision.outcome == AuthorizationOutcome.INSUFFICIENT_CONTEXT
    assert decision.reason_code == "missing_identity"


def test_missing_role_is_insufficient_context(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(),
        _request(identity=_identity(role_ids=())),
    )
    assert decision.outcome == AuthorizationOutcome.INSUFFICIENT_CONTEXT
    assert decision.reason_code == "missing_role"


@pytest.mark.parametrize(
    ("facility_ids", "facility_id", "reason"),
    [
        (None, "synthetic-facility-01", "facility_scope_missing"),
        (frozenset({"synthetic-facility-02"}), "synthetic-facility-01", "facility_scope_mismatch"),
        (frozenset({"synthetic-facility-01"}), None, "facility_scope_missing"),
    ],
)
def test_insufficient_facility_scope_fails_closed(
    isolated_synthetic_run,
    facility_ids: Optional[frozenset[str]],
    facility_id: Optional[str],
    reason: str,
) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(),
        _request(
            identity=_identity(facility_ids=facility_ids),
            resource=_resource(facility_id=facility_id),
        ),
    )
    assert decision.outcome == AuthorizationOutcome.INSUFFICIENT_CONTEXT
    assert decision.reason_code == reason


def test_unknown_permission_is_denied(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(),
        _request(identity=_identity(), permission_id="synthetic-permission-unknown"),
    )
    assert decision.outcome == AuthorizationOutcome.DENY
    assert decision.reason_code == "unknown_permission"


def test_unknown_resource_is_denied(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(),
        _request(
            identity=_identity(),
            resource=_resource(resource_id="synthetic-resource-unlisted"),
        ),
    )
    assert decision.outcome == AuthorizationOutcome.DENY
    assert decision.reason_code == "unknown_resource"


def test_authorization_provider_failure_returns_explicit_deny(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(available=False),
        _request(identity=_identity()),
    )
    assert decision.outcome == AuthorizationOutcome.DENY
    assert decision.reason_code == "authorization_provider_unavailable"


def test_malformed_authorization_result_fails_closed(isolated_synthetic_run) -> None:
    decision = fail_closed_authorize(
        _authorization_provider(malformed_result={"outcome": "allow"}),
        _request(identity=_identity()),
    )
    assert decision.outcome == AuthorizationOutcome.DENY
    assert decision.reason_code == "malformed_authorization_decision"


def test_authorization_decision_for_different_request_fails_closed(
    isolated_synthetic_run,
) -> None:
    mismatched = AuthorizationDecision(
        outcome=AuthorizationOutcome.ALLOW,
        reason_code="synthetic_test_allow",
        explanation="synthetic test result",
        permission_id="synthetic-permission-other",
        resource=_resource(),
    )
    decision = fail_closed_authorize(
        _authorization_provider(malformed_result=mismatched),
        _request(identity=_identity()),
    )
    assert decision.outcome == AuthorizationOutcome.DENY
    assert decision.reason_code == "malformed_authorization_decision"


def test_missing_policy_rule_and_conflicting_rules_fail_closed(isolated_synthetic_run) -> None:
    no_rule = fail_closed_authorize(
        _authorization_provider(effect=None),
        _request(identity=_identity()),
    )
    assert no_rule.outcome == AuthorizationOutcome.DENY
    conflict_provider = FakeAuthorizationProvider(
        known_roles=("synthetic-role-observer",),
        known_permissions=("synthetic-permission-view",),
        known_resources=(("synthetic-resource-type", "synthetic-resource-01"),),
        rules=(
            SyntheticPolicyRule(
                role_id="synthetic-role-observer",
                permission_id="synthetic-permission-view",
                resource_type="synthetic-resource-type",
                effect=RuleEffect.ALLOW,
            ),
            SyntheticPolicyRule(
                role_id="synthetic-role-observer",
                permission_id="synthetic-permission-view",
                resource_type="synthetic-resource-type",
                effect=RuleEffect.DENY,
            ),
        ),
    )
    conflict = fail_closed_authorize(
        conflict_provider, _request(identity=_identity())
    )
    assert conflict.outcome == AuthorizationOutcome.DENY
    assert conflict.reason_code == "conflicting_policy_rules"


def test_valid_synthetic_registered_device_is_verified_by_registry(isolated_synthetic_run) -> None:
    device = _device()
    result = fail_closed_device_lookup(
        FakeDeviceRegistry((device,)), device.device_id
    )
    assert result.outcome == DeviceVerificationOutcome.ACTIVE
    assert result.is_verified_active
    assert result.identity == device


def test_unknown_device_identifier_is_not_accepted_as_identity(isolated_synthetic_run) -> None:
    result = fail_closed_device_lookup(
        FakeDeviceRegistry(), "synthetic-client-invented-device"
    )
    assert result.outcome == DeviceVerificationOutcome.UNKNOWN
    assert result.identity is None
    assert not result.is_verified_active


def test_suspended_device_is_not_usable(isolated_synthetic_run) -> None:
    result = fail_closed_device_lookup(
        FakeDeviceRegistry((_device(status=DeviceStatus.SUSPENDED),)),
        "synthetic-device-01",
    )
    assert result.outcome == DeviceVerificationOutcome.SUSPENDED
    assert not result.is_verified_active


def test_revoked_device_is_not_usable(isolated_synthetic_run) -> None:
    result = fail_closed_device_lookup(
        FakeDeviceRegistry((_device(status=DeviceStatus.REVOKED),)),
        "synthetic-device-01",
    )
    assert result.outcome == DeviceVerificationOutcome.REVOKED
    assert not result.is_verified_active


@pytest.mark.parametrize("device_id", [None, "", " ", "bad device", "$invalid"])
def test_missing_or_malformed_device_identifiers_are_rejected(
    isolated_synthetic_run, device_id: Optional[str]
) -> None:
    result = fail_closed_device_lookup(FakeDeviceRegistry(), device_id)
    assert result.outcome == DeviceVerificationOutcome.INVALID
    assert result.identity is None


def test_client_supplied_device_id_is_only_a_registry_lookup_key(isolated_synthetic_run) -> None:
    client_claim = "synthetic-client-invented-device"
    result = fail_closed_device_lookup(FakeDeviceRegistry(), client_claim)
    assert result.identity is None
    attribution = DeviceAttribution.from_untrusted_claim(client_claim)
    assert attribution.status == AttributionStatus.SELF_DECLARED
    assert attribution.device_id is None
    assert client_claim not in attribution.model_dump_json()


def test_device_registry_failure_fails_closed(isolated_synthetic_run) -> None:
    result = fail_closed_device_lookup(
        FakeDeviceRegistry(available=False), "synthetic-device-01"
    )
    assert result.outcome == DeviceVerificationOutcome.UNAVAILABLE
    assert result.identity is None
    assert not result.is_verified_active


def test_malformed_device_registry_result_fails_closed(isolated_synthetic_run) -> None:
    result = fail_closed_device_lookup(
        FakeDeviceRegistry(malformed_result={"outcome": "active"}),
        "synthetic-device-01",
    )
    assert result.outcome == DeviceVerificationOutcome.INVALID
    assert result.reason_code == "malformed_device_verification"
    assert result.identity is None


def test_device_registry_identity_must_match_requested_identifier(
    isolated_synthetic_run,
) -> None:
    mismatched = _device(device_id="synthetic-device-other")
    result = fail_closed_device_lookup(
        FakeDeviceRegistry(
            devices=(),
            malformed_result=DeviceVerification(
                outcome=DeviceVerificationOutcome.ACTIVE,
                identity=mismatched,
                reason_code="synthetic_test_active",
            ),
        ),
        "synthetic-device-01",
    )
    assert result.outcome == DeviceVerificationOutcome.INVALID
    assert result.reason_code == "device_registry_identity_mismatch"


def test_device_status_and_enrollment_must_agree(isolated_synthetic_run) -> None:
    with pytest.raises(ValidationError, match="enrolled"):
        DeviceIdentity(
            registry_id="synthetic-registry-01",
            device_id="synthetic-device-01",
            status=DeviceStatus.REVOKED,
            device_kind=DeviceKind.TABLET,
            enrollment_status=EnrollmentStatus.ENROLLED,
        )


def test_valid_audit_event_has_timezone_and_synthetic_designation(isolated_synthetic_run) -> None:
    event = _event()
    assert event.occurred_at.tzinfo == timezone.utc
    assert event.designation == "synthetic-only"
    assert json.loads(event.canonical_json())["event_id"] == "synthetic-event-01"


def test_audit_event_identifier_is_required_and_validated(isolated_synthetic_run) -> None:
    with pytest.raises(ValidationError):
        _event(event_id="")
    with pytest.raises(ValidationError):
        _event(event_id="bad event id")


def test_audit_timestamp_requires_timezone(isolated_synthetic_run) -> None:
    with pytest.raises(ValidationError, match="timezone"):
        _event(occurred_at=datetime(2026, 12, 15, 12, 0))


def test_audit_event_type_is_required(isolated_synthetic_run) -> None:
    values = _event().model_dump()
    values.pop("event_type")
    with pytest.raises(ValidationError):
        AuditEvent.model_validate(values)


def test_audit_outcome_is_validated(isolated_synthetic_run) -> None:
    with pytest.raises(ValidationError):
        _event(outcome="approved")


def test_missing_actor_and_device_attribution_are_explicit(isolated_synthetic_run) -> None:
    event = _event()
    assert event.actor.status == AttributionStatus.MISSING
    assert event.device.status == AttributionStatus.MISSING
    assert event.actor.subject_id is None
    assert event.device.device_id is None


def test_verified_actor_and_device_are_bound_to_provider_records(isolated_synthetic_run) -> None:
    identity = _identity()
    resolved_identity = fail_closed_identity_lookup(
        FakeIdentityProvider((identity,)), identity.issuer_id, identity.subject_id
    )
    device = _device()
    verified_device = fail_closed_device_lookup(
        FakeDeviceRegistry((device,)), device.device_id
    )
    assert resolved_identity is not None
    event = _event(
        actor=ActorAttribution.from_identity(resolved_identity),
        device=DeviceAttribution.from_device(verified_device),
    )
    assert event.actor.status == AttributionStatus.VERIFIED
    assert event.actor.subject_id == identity.subject_id
    assert event.device.status == AttributionStatus.VERIFIED
    assert event.device.device_id == device.device_id


def test_untrusted_actor_and_device_claims_never_become_verified(isolated_synthetic_run) -> None:
    actor_claim = "synthetic-spoofed-actor"
    device_claim = "synthetic-spoofed-device"
    actor = ActorAttribution.from_untrusted_claim(actor_claim)
    device = DeviceAttribution.from_untrusted_claim(device_claim)
    event = _event(actor=actor, device=device)
    serialized = event.canonical_json()
    assert actor.status == AttributionStatus.SELF_DECLARED
    assert device.status == AttributionStatus.SELF_DECLARED
    assert actor.subject_id is None
    assert device.device_id is None
    assert actor_claim not in serialized
    assert device_claim not in serialized


def test_inactive_identity_or_revoked_device_cannot_be_audit_verified(isolated_synthetic_run) -> None:
    with pytest.raises(ValueError, match="cannot be marked verified"):
        ActorAttribution.from_identity(_identity(status=IdentityStatus.INACTIVE))
    revoked = fail_closed_device_lookup(
        FakeDeviceRegistry((_device(status=DeviceStatus.REVOKED),)),
        "synthetic-device-01",
    )
    with pytest.raises(ValueError, match="active registry-verified"):
        DeviceAttribution.from_device(revoked)


def test_sensitive_audit_metadata_fields_are_rejected(isolated_synthetic_run) -> None:
    with pytest.raises(ValidationError, match="sensitive field"):
        _event(metadata={"nested": {"accessToken": "synthetic-not-a-secret"}})


@pytest.mark.parametrize(
    "metadata",
    [
        {"bad": object()},
        {"bad": float("inf")},
        {1: "not a string key"},
        {"nested": {"items": [{"invalid": object()}]}},
    ],
)
def test_malformed_audit_metadata_is_rejected(
    isolated_synthetic_run, metadata: object
) -> None:
    with pytest.raises(ValidationError):
        _event(metadata=metadata)


def test_audit_serialization_is_deterministic_for_same_event(isolated_synthetic_run) -> None:
    first = _event(metadata={"z": 2, "a": {"b": True, "a": "synthetic"}})
    second = _event(metadata={"a": {"a": "synthetic", "b": True}, "z": 2})
    assert first.canonical_json() == second.canonical_json()


def test_synthetic_audit_provider_validates_without_persistence(isolated_synthetic_run) -> None:
    provider = SyntheticAuditProvider()
    event = _event()
    assert provider.record(event.model_dump()) == event
    assert provider.events == (event,)
    with pytest.raises(ValidationError):
        provider.record({"event_id": "synthetic-bad-event"})
    assert provider.events == (event,)


def test_fake_providers_make_no_network_calls(isolated_synthetic_run, monkeypatch) -> None:
    def network_is_forbidden(*_args, **_kwargs):
        raise AssertionError("synthetic providers must not access the network")

    monkeypatch.setattr(socket.socket, "connect", network_is_forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", network_is_forbidden)
    identity = _identity()
    assert fail_closed_identity_lookup(
        FakeIdentityProvider((identity,)), identity.issuer_id, identity.subject_id
    ) == identity
    decision = fail_closed_authorize(
        _authorization_provider(), _request(identity=identity)
    )
    assert decision.outcome == AuthorizationOutcome.ALLOW
    assert fail_closed_device_lookup(
        FakeDeviceRegistry((_device(),)), "synthetic-device-01"
    ).is_verified_active
    assert SyntheticAuditProvider().record(_event()).designation == "synthetic-only"


def test_contract_operations_do_not_connect_to_application_database(isolated_synthetic_run) -> None:
    run = isolated_synthetic_run
    from app.core.database import engine

    configured_database = Path(engine.url.database).resolve()
    configured_root = Path(__import__("os").environ["MATERNA_TEST_ROOT"]).resolve()
    assert configured_database.is_relative_to(configured_root)
    assert not configured_database.is_relative_to(synthetic_harness.PROJECT_ROOT.resolve())
    assert engine.pool.checkedout() == 0
    assert configured_database == Path(__import__("os").environ["MATERNA_TEST_DATABASE"]).resolve()
    assert run.upload_directory.is_relative_to(run.root.resolve())
    assert all(
        not synthetic_harness._overlaps(run.upload_directory, protected)
        for protected in run.protected_paths
    )

    identity = _identity()
    fail_closed_identity_lookup(
        FakeIdentityProvider((identity,)), identity.issuer_id, identity.subject_id
    )
    fail_closed_authorize(_authorization_provider(), _request(identity=identity))
    fail_closed_device_lookup(
        FakeDeviceRegistry((_device(),)), "synthetic-device-01"
    )
    SyntheticAuditProvider().record(_event())

    assert engine.pool.checkedout() == 0
    assert configured_database == Path(__import__("os").environ["MATERNA_TEST_DATABASE"]).resolve()
    assert run.database_path.is_file()
    assert run.database_path.is_relative_to(run.root.resolve())


def test_temporary_cleanup_requires_matching_run_ownership(isolated_synthetic_run) -> None:
    with pytest.raises(synthetic_harness.TeardownError, match="run ID"):
        synthetic_harness.cleanup_owned_run(
            isolated_synthetic_run.root, "synthetic-wrong-run-id"
        )
    assert isolated_synthetic_run.root.is_dir()
    assert isolated_synthetic_run.database_path.is_file()


def test_cleanup_failure_is_reported_and_requires_explicit_retry(
    isolated_synthetic_run, monkeypatch
) -> None:
    run = isolated_synthetic_run
    original_rmtree = synthetic_harness.shutil.rmtree

    def deny_cleanup(*_args, **_kwargs):
        raise PermissionError("injected Stage44A teardown denial")

    monkeypatch.setattr(synthetic_harness.shutil, "rmtree", deny_cleanup)
    with pytest.raises(synthetic_harness.TeardownError, match="teardown denial"):
        run.close()
    assert run.root.is_dir()
    failed_record = json.loads(run.metadata_output_path.read_text(encoding="utf-8"))
    assert failed_record["teardown_outcome"] == "failed: PermissionError"

    monkeypatch.setattr(synthetic_harness.shutil, "rmtree", original_rmtree)
    run.close()
    assert not run.root.exists()
    final_record = json.loads(run.metadata_output_path.read_text(encoding="utf-8"))
    assert final_record["teardown_attempts"] == [
        "failed: PermissionError",
        "succeeded",
    ]
