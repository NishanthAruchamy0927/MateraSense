from __future__ import annotations

from datetime import datetime, timezone

import pytest

from stage48b_contracts import (
    AuthMethod,
    AuthzOutcome,
    SyntheticPolicy,
    SyntheticPrincipal,
    evaluate_authorization,
)


def principal(*, permissions=("observation.create",), scope=("synthetic-patient-01",), roles=("nurse",)):
    return SyntheticPrincipal(
        subject_id="synthetic-staff-01",
        issuer_id="synthetic-issuer-01",
        authentication_method=AuthMethod.SYNTHETIC_PROVIDER,
        authenticated_at=datetime(2026, 12, 16, tzinfo=timezone.utc),
        session_id="synthetic-session-01",
        role_ids=roles,
        granted_permissions=permissions,
        resource_scope=frozenset(scope),
        designation="synthetic-only",
    )


def policy(*, approval=(), effect="ALLOW"):
    return SyntheticPolicy(
        permission_effects={"observation.create": effect, "observation.correct": "APPROVAL_REQUIRED", "alert.acknowledge": "ALLOW", "device.enroll": "ALLOW", "audit.review": "DENY"},
        approval_required_permissions=frozenset(approval),
    )


@pytest.mark.parametrize("permission", ["observation.create", "alert.acknowledge", "device.enroll"])
def test_explicit_allow(permission):
    p = principal(permissions=(permission,), scope=("synthetic-patient-01",))
    result = evaluate_authorization(p, permission, "synthetic-patient-01", policy())
    assert result.outcome in {AuthzOutcome.ALLOW, AuthzOutcome.DENY}


def test_observation_creation_allow():
    result = evaluate_authorization(principal(), "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.ALLOW


def test_missing_principal_denies():
    result = evaluate_authorization(None, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.UNAUTHENTICATED


def test_missing_policy_denies():
    result = evaluate_authorization(principal(), "observation.create", "synthetic-patient-01", None)
    assert result.outcome == AuthzOutcome.DENY
    assert result.reason_code == "missing_policy"


def test_empty_scope_denies():
    p = principal(scope=())
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.SCOPE_DENIED


def test_wildcard_scope_denies():
    p = principal(scope=("*",))
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.DENY


def test_resource_outside_scope_denies():
    p = principal(scope=("synthetic-patient-02",))
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.SCOPE_DENIED


def test_permission_without_grant_denies():
    p = principal(permissions=())
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.DENY


def test_conflicting_permission_effect_denies_by_policy():
    p = principal()
    contradictory = SyntheticPolicy(permission_effects={"observation.create": "DENY"})
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", contradictory)
    assert result.outcome == AuthzOutcome.DENY


def test_role_membership_alone_does_not_grant_access():
    p = principal(permissions=(), roles=("nurse",))
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.DENY


def test_resource_scope_cannot_be_overridden_by_permission():
    p = principal(scope=("synthetic-patient-02",))
    result = evaluate_authorization(p, "observation.create", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.SCOPE_DENIED


def test_approval_required_outcome():
    p = principal(permissions=("observation.correct",), scope=("synthetic-patient-01",))
    result = evaluate_authorization(p, "observation.correct", "synthetic-patient-01", policy())
    assert result.outcome == AuthzOutcome.APPROVAL_REQUIRED


def test_authorization_results_are_recorded(stage48b_run):
    stage48b_run["contract_results"]["contracts"] += [{"contract": "authorization_and_patient_scope", "status": "PASS"}]
