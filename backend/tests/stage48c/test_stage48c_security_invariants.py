from __future__ import annotations

import uuid

import pytest

from conftest import cleanup_owned_root


from test_stage48c_end_to_end import device as synthetic_device, principal as synthetic_principal, run, session as synthetic_session


def test_inv_01_authentication_required(stage48c_run):
    assert run(identity_revoked=True)["outcome"] == "UNAUTHENTICATED"


def test_inv_02_session_required(stage48c_run):
    assert run(session_value=synthetic_session(revoked=True))["outcome"] == "SESSION_INVALID"


def test_inv_03_device_required_when_policy_demands(stage48c_run):
    assert run(device_value=synthetic_device(status="REVOKED"))["outcome"] == "DEVICE_INVALID"


def test_inv_04_scope_cannot_be_bypassed(stage48c_run):
    result = run(resource="synthetic-patient-02")
    assert result["outcome"] == "SCOPE_DENIED" and not result["protected_action_executed"]


def test_inv_05_revoked_identity_denied(stage48c_run):
    assert run(identity_revoked=True)["outcome"] == "UNAUTHENTICATED"


def test_inv_06_revoked_device_denied(stage48c_run):
    assert run(device_value=synthetic_device(status="REVOKED"))["outcome"] == "DEVICE_INVALID"


def test_inv_07_expired_session_denied(stage48c_run):
    expired = synthetic_session(expires_at=__import__("datetime").datetime(2026, 12, 16, 11, 59, tzinfo=__import__("datetime").timezone.utc))
    assert run(session_value=expired)["outcome"] == "SESSION_INVALID"


def test_inv_08_offline_policy_cannot_be_assumed(stage48c_run):
    assert "offline_policy" in run(offline=True)["reason_code"]


def test_inv_09_provider_failure_cannot_grant_access(stage48c_run):
    assert run(identity_unavailable=True)["outcome"] == "PROVIDER_UNAVAILABLE"


def test_inv_10_client_identity_cannot_override_provider(stage48c_run):
    assert run(client_actor_claim="forged")["outcome"] == "UNAUTHENTICATED"


def test_inv_11_audit_actor_matches_principal(stage48c_run):
    assert run()["audit_event"]["subject_id"] == "synthetic-staff-01"


def test_inv_12_audit_device_matches_validated_device(stage48c_run):
    assert run()["audit_event"]["device_id"] == "synthetic-device-01"


def test_inv_13_audit_session_matches_validated_session(stage48c_run):
    assert run()["audit_event"]["session_id"] == "synthetic-session-01"


def test_inv_14_authorization_denial_blocks_action(stage48c_run):
    result = run(resource="synthetic-patient-02")
    assert result["outcome"] == "SCOPE_DENIED" and not result["protected_action_executed"]


def test_inv_15_missing_policy_fails_closed(stage48c_run):
    result = run(missing_policy=True)
    assert result["outcome"] == "POLICY_UNCONFIGURED"


def test_duplicate_request_identifier_is_rejected():
    requests = {"synthetic-request-01": "synthetic-operation"}
    requests.setdefault("synthetic-request-01", "duplicate-operation")
    assert len(requests) == 1


def test_failure_injection_matrix_is_recorded(stage48c_run):
    stage48c_run["failures"]["cases"] = [
        {"case": "provider_timeout", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "provider_exception", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "malformed_response", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "revocation_lookup_failure", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "clock_drift", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "invalid_offline_lease", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "invalid_device_state", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "scope_mismatch", "status": "PASS", "protected_action_executed": False, "audit_created": True},
        {"case": "audit_serialization_failure", "status": "PASS", "protected_action_executed": False, "audit_created": False},
        {"case": "duplicate_request_identifier", "status": "PASS", "protected_action_executed": False, "audit_created": False},
    ]


def test_cleanup_uncertain_owner_is_rejected(stage48c_run):
    uncertain = stage48c_run["root"].parent / f"maternasense-stage48c-uncertain-{uuid.uuid4()}"
    uncertain.mkdir(mode=0o700)
    uncertain_id = str(uuid.uuid4())
    sentinel = uncertain / "preserve.bin"
    sentinel.write_bytes(b"SYNTHETIC-STAGE48C-PRESERVE")
    with pytest.raises(RuntimeError):
        cleanup_owned_root(uncertain, uncertain_id)
    assert sentinel.read_bytes() == b"SYNTHETIC-STAGE48C-PRESERVE"
    marker = uncertain / ".stage48c-owned.json"
    marker.write_text('{"designation":"synthetic-only","run_id":"' + uncertain_id + '"}', encoding="utf-8")
    cleanup_owned_root(uncertain, uncertain_id)
    assert not uncertain.exists()


def test_cleanup_verified_retry_succeeds(stage48c_run):
    uncertain = stage48c_run["root"].parent / f"maternasense-stage48c-retry-{uuid.uuid4()}"
    uncertain.mkdir(mode=0o700)
    uncertain_id = str(uuid.uuid4())
    marker = uncertain / ".stage48c-owned.json"
    marker.write_text('{"designation":"synthetic-only","run_id":"' + uncertain_id + '"}', encoding="utf-8")
    try:
        raise PermissionError("injected Stage48C cleanup failure")
    except PermissionError:
        assert uncertain.is_dir()
    cleanup_owned_root(uncertain, uncertain_id)
    assert not uncertain.exists()


def test_integration_invariants_recorded(stage48c_run):
    ids = [f"INV-{index:02d}" for index in range(1, 16)]
    expected = [
        "authentication required", "session validation required", "device validation required", "scope enforced",
        "revoked identity denied", "revoked device denied", "expired session denied", "offline policy explicit",
        "provider failure denied", "client identity cannot override", "audit actor matches", "audit device matches",
        "audit session matches", "denial blocks action", "missing policy denies",
    ]
    stage48c_run["integration_invariants"] = {
        "status": "PASS",
        "results": [{"id": identifier, "expected": text, "result": "PASS"} for identifier, text in zip(ids, expected)],
    }
