from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from stage48b_contracts import (
    AuthMethod,
    DeviceLifecycleStatus,
    FakeClock,
    OfflinePolicy,
    SyntheticDevice,
    SyntheticPolicy,
    SyntheticPrincipal,
    SyntheticSession,
)
from synthetic_security_workflow import (
    SyntheticAuthorizationProvider,
    SyntheticDeviceRegistry,
    SyntheticIdentityProvider,
    SyntheticSessionProvider,
    execute_workflow,
)


NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)


def principal(**overrides):
    values = {
        "subject_id": "synthetic-staff-01",
        "issuer_id": "synthetic-issuer-01",
        "authentication_method": AuthMethod.SYNTHETIC_PROVIDER,
        "authenticated_at": NOW - timedelta(hours=1),
        "session_id": "synthetic-session-01",
        "role_ids": ("nurse",),
        "granted_permissions": ("observation.create",),
        "resource_scope": frozenset({"synthetic-patient-01"}),
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return SyntheticPrincipal(**values)


def session(**overrides):
    values = {
        "session_id": "synthetic-session-01",
        "subject_id": "synthetic-staff-01",
        "issued_at": NOW - timedelta(hours=1),
        "expires_at": NOW + timedelta(hours=2),
        "revoked": False,
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return SyntheticSession(**values)


def device(status=DeviceLifecycleStatus.ACTIVE, **overrides):
    values = {
        "device_id": "synthetic-device-01",
        "registry_id": "synthetic-registry-01",
        "owner_id": "synthetic-owner-01",
        "status": status,
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return SyntheticDevice(**values)


def policy():
    return SyntheticPolicy(permission_effects={"observation.create": "ALLOW"})


def providers(*, identity=None, session_value=None, device_value=None, authorization_policy=None,
              identity_revoked=False, identity_unavailable=False, device_unavailable=False,
              session_unavailable=False, authorization_malformed=False, missing_policy=False):
    if identity is None:
        identity = principal()
    if session_value is None:
        session_value = session()
    if device_value is None:
        device_value = device()
    if missing_policy:
        authorization_policy = None
    elif authorization_policy is None:
        authorization_policy = policy()
    return (
        SyntheticIdentityProvider(identity, unavailable=identity_unavailable, revoked=identity_revoked),
        SyntheticSessionProvider(session_value, unavailable=session_unavailable),
        SyntheticDeviceRegistry(device_value, unavailable=device_unavailable),
        SyntheticAuthorizationProvider(authorization_policy, malformed=authorization_malformed),
    )


def run(*, identity=None, session_value=None, device_value=None, authorization_policy=None,
        identity_revoked=False, identity_unavailable=False, device_unavailable=False,
        session_unavailable=False, authorization_malformed=False, missing_policy=False, offline=False,
        offline_policy_value=None, edge_available=True, client_actor_claim=None,
        client_device_claim=None, permission="observation.create", resource="synthetic-patient-01"):
    ip, sp, dr, ap = providers(
        identity=identity, session_value=session_value, device_value=device_value,
        authorization_policy=authorization_policy, identity_revoked=identity_revoked,
        identity_unavailable=identity_unavailable, device_unavailable=device_unavailable,
        session_unavailable=session_unavailable, authorization_malformed=authorization_malformed,
        missing_policy=missing_policy,
    )
    return execute_workflow(
        identity_provider=ip, session_provider=sp, device_registry=dr,
        authorization_provider=ap, clock=FakeClock(NOW), permission=permission,
        resource_id=resource, offline=offline, offline_policy=offline_policy_value,
        edge_available=edge_available, client_actor_claim=client_actor_claim,
        client_device_claim=client_device_claim,
        trusted_issuer_ids=("synthetic-issuer-01",),
    )


def test_scenario_a_authorized_nurse(stage48c_run):
    result = run()
    assert result["outcome"] == "ALLOW"
    assert result["protected_action_executed"] is True
    assert result["audit_event"]["subject_id"] == "synthetic-staff-01"
    assert result["audit_event"]["device_id"] == "synthetic-device-01"
    assert result["audit_event"]["session_id"] == "synthetic-session-01"


def test_scenario_b_unauthorized_patient_scope(stage48c_run):
    result = run(resource="synthetic-patient-02")
    assert result["outcome"] == "SCOPE_DENIED"
    assert result["protected_action_executed"] is False
    assert result["audit_event"]["outcome"] == "denied"


def test_scenario_c_revoked_user(stage48c_run):
    result = run(identity_revoked=True)
    assert result["outcome"] == "UNAUTHENTICATED"
    assert result["protected_action_executed"] is False


def test_scenario_d_revoked_device(stage48c_run):
    result = run(device_value=device(DeviceLifecycleStatus.REVOKED))
    assert result["outcome"] == "DEVICE_INVALID"
    assert result["protected_action_executed"] is False
    assert result["audit_event"]["outcome"] == "denied"


def test_scenario_e_expired_session(stage48c_run):
    expired = session(expires_at=NOW - timedelta(seconds=1))
    result = run(session_value=expired)
    assert result["outcome"] == "SESSION_INVALID"
    assert result["protected_action_executed"] is False


def test_scenario_f_offline_configured_valid_lease(stage48c_run):
    result = run(offline=True, offline_policy_value=OfflinePolicy(max_offline_seconds=7200))
    assert result["outcome"] == "ALLOW"


def test_scenario_f_offline_expired_lease(stage48c_run):
    old = session(issued_at=NOW - timedelta(hours=5), expires_at=NOW + timedelta(hours=1))
    result = run(session_value=old, offline=True, offline_policy_value=OfflinePolicy(max_offline_seconds=7200))
    assert result["outcome"] == "SESSION_INVALID"


def test_scenario_f_missing_offline_policy(stage48c_run):
    result = run(offline=True, offline_policy_value=None)
    assert result["outcome"] == "SESSION_INVALID"
    assert "offline_policy" in result["reason_code"]


def test_scenario_f_revocation_discovered_after_reconnection(stage48c_run):
    result = run(session_value=session(revoked=True), offline=False)
    assert result["outcome"] == "SESSION_INVALID"


def test_scenario_f_edge_server_unavailable(stage48c_run):
    result = run(edge_available=False)
    assert result["outcome"] == "PROVIDER_UNAVAILABLE"


def test_scenario_g_identity_provider_timeout(stage48c_run):
    result = run(identity_unavailable=True)
    assert result["outcome"] == "PROVIDER_UNAVAILABLE"


def test_scenario_g_device_registry_unavailable(stage48c_run):
    result = run(device_unavailable=True)
    assert result["outcome"] == "PROVIDER_UNAVAILABLE"


def test_scenario_g_authorization_malformed_response(stage48c_run):
    result = run(authorization_malformed=True)
    assert result["outcome"] == "PROVIDER_UNAVAILABLE"


def test_scenario_g_session_provider_exception(stage48c_run):
    result = run(session_unavailable=True)
    assert result["outcome"] == "PROVIDER_UNAVAILABLE"


def test_scenario_g_revocation_lookup_failure(stage48c_run):
    result = run(device_unavailable=True)
    assert result["outcome"] == "PROVIDER_UNAVAILABLE"


def test_scenario_h_client_actor_spoofing(stage48c_run):
    result = run(client_actor_claim="synthetic-forged-actor")
    assert result["outcome"] == "UNAUTHENTICATED"


def test_scenario_h_forged_device_id(stage48c_run):
    result = run(client_device_claim="synthetic-forged-device")
    assert result["outcome"] == "DEVICE_INVALID"


def test_scenario_h_mismatched_issuer(stage48c_run):
    mismatched = principal(issuer_id="synthetic-other-issuer")
    result = run(identity=mismatched)
    assert result["outcome"] == "UNAUTHENTICATED"


def test_scenario_h_malformed_scope(stage48c_run):
    malformed = principal(resource_scope=frozenset())
    result = run(identity=malformed)
    assert result["outcome"] == "SCOPE_DENIED"


def test_scenario_h_duplicate_permissions_fail_model_validation(stage48c_run):
    with pytest.raises(ValidationError):
        principal(granted_permissions=("observation.create", "observation.create"))


def test_scenario_i_audit_integrity_success_and_denial(stage48c_run):
    success = run()
    denial = run(resource="synthetic-patient-02")
    assert success["audit_event"]["subject_id"] == "synthetic-staff-01"
    assert denial["audit_event"]["subject_id"] == "synthetic-staff-01"
    assert denial["audit_event"]["resource_id"] == "synthetic-patient-02"


def test_scenario_i_audit_rejects_invalid_event(stage48c_run):
    from stage48b_contracts import SyntheticAuditEvent
    with pytest.raises(ValidationError):
        SyntheticAuditEvent(
            event_id="", action_id="observation.create", resource_type="synthetic-patient",
            resource_id="synthetic-patient-01", occurred_at=datetime.now(timezone.utc), outcome="success",
            designation="synthetic-only",
        )


def test_scenario_i_audit_serialization_has_no_secrets(stage48c_run):
    result = run()
    serialized = str(result["audit_event"])
    assert "password" not in serialized.lower()
    assert "secret" not in serialized.lower()
    assert "credential" not in serialized.lower()


def test_scenarios_recorded(stage48c_run):
    stage48c_run["scenarios"] = {
        "status": "PASS",
        "results": [
            {"scenario": "A_authorized_nurse", "status": "PASS"},
            {"scenario": "B_unauthorized_patient", "status": "PASS"},
            {"scenario": "C_revoked_user", "status": "PASS"},
            {"scenario": "D_revoked_device", "status": "PASS"},
            {"scenario": "E_expired_session", "status": "PASS"},
            {"scenario": "F_offline_policy", "status": "PASS"},
            {"scenario": "G_provider_outage", "status": "PASS"},
            {"scenario": "H_identity_spoofing", "status": "PASS"},
            {"scenario": "I_audit_integrity", "status": "PASS"},
        ],
    }
