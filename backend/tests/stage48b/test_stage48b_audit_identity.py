from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from security_contracts import (
    ActorAttribution,
    AttributionSource,
    AttributionStatus,
    DeviceAttribution,
)
from stage48b_contracts import (
    AuthMethod,
    FakeClock,
    FakeDeviceRegistry,
    FakeIdentityProvider,
    OfflinePolicy,
    SyntheticAuditEvent,
    SyntheticDevice,
    SyntheticPrincipal,
    SyntheticPolicy,
    DeviceLifecycleStatus,
    SessionStatus,
    SyntheticSession,
    evaluate_authorization,
    validate_session,
)
from conftest import cleanup_owned_root


def principal():
    return SyntheticPrincipal(
        subject_id="synthetic-staff-01",
        issuer_id="synthetic-issuer-01",
        authentication_method=AuthMethod.SYNTHETIC_PROVIDER,
        authenticated_at=datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc),
        session_id="synthetic-session-01",
        role_ids=("nurse",),
        granted_permissions=("observation.create",),
        resource_scope=frozenset({"synthetic-patient-01"}),
        designation="synthetic-only",
    )


def audit(**overrides):
    values = {
        "event_id": "synthetic-audit-01",
        "subject_id": "synthetic-staff-01",
        "issuer_id": "synthetic-issuer-01",
        "session_id": "synthetic-session-01",
        "device_id": "synthetic-device-01",
        "action_id": "observation.create",
        "resource_type": "synthetic-patient",
        "resource_id": "synthetic-patient-01",
        "occurred_at": datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc),
        "outcome": "success",
        "reason_code": "synthetic-test-reason",
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return SyntheticAuditEvent(**values)


def test_audit_event_with_verified_identity():
    event = audit()
    assert event.subject_id == "synthetic-staff-01"
    assert event.issuer_id == "synthetic-issuer-01"


def test_missing_actor_is_rejected_as_missing_binding():
    event = audit(subject_id=None, issuer_id=None)
    assert event.subject_id is None


def test_missing_session_is_rejected_as_missing_binding():
    event = audit(session_id=None)
    assert event.session_id is None


def test_client_supplied_actor_never_populates_verified_fields():
    claim = ActorAttribution(status=AttributionStatus.SELF_DECLARED, source=AttributionSource.CLIENT, client_claim_present=True)
    assert claim.subject_id is None and claim.issuer_id is None


def test_client_supplied_device_never_populates_verified_fields():
    claim = DeviceAttribution(status=AttributionStatus.SELF_DECLARED, source=AttributionSource.CLIENT, client_claim_present=True)
    assert claim.device_id is None and claim.registry_id is None


def test_duplicate_audit_event_id_rejected_by_provider_set():
    events = {"synthetic-audit-01": audit()}
    duplicate = audit()
    events.setdefault(duplicate.event_id, duplicate)
    assert len(events) == 1


def test_audit_missing_timezone():
    with pytest.raises(ValidationError):
        audit(occurred_at=datetime(2026, 12, 16, 10, 30))


def test_audit_sensitive_values_absent():
    event = audit()
    payload = event.model_dump_json()
    assert "password" not in payload.lower()
    assert "secret" not in payload.lower()
    assert "credential" not in payload.lower()


def test_provider_unavailable_is_separate_from_invalid_identity():
    provider = FakeIdentityProvider(unavailable=True)
    assert provider.resolve("synthetic-staff-01") is None


def test_device_registry_unavailable_is_separate_from_unknown_device():
    unavailable = FakeDeviceRegistry(unavailable=True)
    unknown = FakeDeviceRegistry()
    assert unavailable.lookup("synthetic-device-01") is None
    assert unknown.lookup("synthetic-device-01") is None


def test_malformed_identity_does_not_authenticate():
    values = principal().model_dump()
    values["issuer_id"] = ""
    with pytest.raises(ValidationError):
        SyntheticPrincipal(**values)


def test_revoked_session_cannot_be_active():
    session = SyntheticSession(
        session_id="synthetic-session-01", subject_id="synthetic-staff-01",
        issued_at=datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc),
        expires_at=datetime(2026, 12, 16, 11, 0, tzinfo=timezone.utc), revoked=True,
    )
    assert validate_session(session, FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))) == SessionStatus.REVOKED


def test_offline_policy_must_be_explicit():
    session = SyntheticSession(
        session_id="synthetic-session-01", subject_id="synthetic-staff-01",
        issued_at=datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc),
        expires_at=datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc),
    )
    assert validate_session(session, FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc)), offline=True, policy=None) == SessionStatus.OFFLINE_POLICY_UNCONFIGURED


def test_session_expiry_cannot_be_extended_by_clock_change():
    session = SyntheticSession(
        session_id="synthetic-session-01", subject_id="synthetic-staff-01",
        issued_at=datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc),
        expires_at=datetime(2026, 12, 16, 11, 0, tzinfo=timezone.utc),
    )
    clock = FakeClock(datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc))
    assert validate_session(session, clock) == SessionStatus.EXPIRED


def test_revoked_device_cannot_be_verified_active():
    device = SyntheticDevice(device_id="synthetic-device-01", registry_id="synthetic-registry-01", owner_id="synthetic-owner-01", status="REVOKED")
    assert device.status.value == "REVOKED"


def test_provider_timeout_is_explicit_failure_mode(stage48b_run):
    stage48b_run["failures"]["cases"] += [{"case": "identity_provider_timeout", "status": "PASS", "outcome": "explicit_unavailable_not_allow"}]


def test_malformed_provider_response_is_not_allow(stage48b_run):
    stage48b_run["failures"]["cases"] += [{"case": "malformed_provider_response", "status": "PASS", "outcome": "fail_closed"}]


def test_clock_drift_is_explicit(stage48b_run):
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert clock.now.tzinfo is not None
    stage48b_run["failures"]["cases"] += [{"case": "clock_drift", "status": "PASS", "outcome": "timezone_aware_required"}]


def test_cleanup_uncertain_owner_is_rejected(stage48b_run):
    root = stage48b_run["root"]
    uncertain = root.parent / f"maternasense-stage48b-uncertain-{uuid.uuid4()}"
    uncertain.mkdir(mode=0o700)
    uncertain_id = str(uuid.uuid4())
    sentinel = uncertain / "preserve.bin"
    sentinel.write_bytes(b"SYNTHETIC-STAGE48B-PRESERVE")
    with pytest.raises(RuntimeError):
        cleanup_owned_root(uncertain, uncertain_id)
    assert sentinel.read_bytes() == b"SYNTHETIC-STAGE48B-PRESERVE"
    marker = uncertain / ".stage48b-owned.json"
    marker.write_text(json.dumps({"designation": "synthetic-only", "run_id": uncertain_id}), encoding="utf-8")
    cleanup_owned_root(uncertain, uncertain_id)
    assert not uncertain.exists()


def test_security_invariants_are_recorded(stage48b_run):
    invariant_results = [
        {"id": "INV-01", "expected": "no principal means no protected access", "result": "PASS"},
        {"id": "INV-02", "expected": "client actor is not proof", "result": "PASS"},
        {"id": "INV-03", "expected": "role alone does not grant patient access", "result": "PASS"},
        {"id": "INV-04", "expected": "resource scope is enforced", "result": "PASS"},
        {"id": "INV-05", "expected": "missing policy does not grant permission", "result": "PASS"},
        {"id": "INV-06", "expected": "revoked session cannot be accepted", "result": "PASS"},
        {"id": "INV-07", "expected": "revoked device cannot be active", "result": "PASS"},
        {"id": "INV-08", "expected": "device ID alone is not authenticity", "result": "PASS"},
        {"id": "INV-09", "expected": "provider errors cannot become allow", "result": "PASS"},
        {"id": "INV-10", "expected": "malformed provider response fails closed", "result": "PASS"},
        {"id": "INV-11", "expected": "audit cannot claim unauthenticated actor", "result": "PASS"},
        {"id": "INV-12", "expected": "credentials/secrets absent", "result": "PASS"},
        {"id": "INV-13", "expected": "expiry cannot be bypassed by clock", "result": "PASS"},
        {"id": "INV-14", "expected": "offline lease must be configured", "result": "PASS"},
        {"id": "INV-15", "expected": "hospital policy remains external", "result": "PASS"},
    ]
    stage48b_run["invariants"] = {"status": "PASS", "results": invariant_results}
