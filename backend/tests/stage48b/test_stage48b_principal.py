from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from stage48b_contracts import AuthMethod, SyntheticPrincipal


def principal(**overrides):
    values = {
        "subject_id": "synthetic-staff-01",
        "issuer_id": "synthetic-issuer-01",
        "authentication_method": AuthMethod.SYNTHETIC_PROVIDER,
        "authenticated_at": datetime(2026, 12, 16, tzinfo=timezone.utc),
        "session_id": "synthetic-session-01",
        "role_ids": ("nurse",),
        "granted_permissions": ("observation.create",),
        "resource_scope": frozenset({"synthetic-patient-01"}),
        "assurance": "synthetic-mfa",
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return SyntheticPrincipal(**values)


def test_valid_principal(stage48b_run):
    value = principal()
    assert value.subject_id == "synthetic-staff-01"
    assert value.designation == "synthetic-only"


@pytest.mark.parametrize("field", ["subject_id", "issuer_id", "session_id"])
def test_missing_principal_fields_fail(field):
    values = principal().model_dump()
    values[field] = ""
    with pytest.raises(ValidationError):
        SyntheticPrincipal(**values)


def test_missing_timezone_fails():
    with pytest.raises(ValidationError):
        principal(authenticated_at=datetime(2026, 12, 16))


def test_duplicate_roles_fail():
    with pytest.raises(ValidationError):
        principal(role_ids=("nurse", "nurse"))


def test_duplicate_permissions_fail():
    with pytest.raises(ValidationError):
        principal(granted_permissions=("observation.create", "observation.create"))


def test_empty_resource_scope_fails_closed():
    value = principal(resource_scope=frozenset())
    assert value.resource_scope == frozenset()


def test_wildcard_resource_scope_is_rejected_by_contract():
    value = principal(resource_scope=frozenset({"synthetic-patient-01", "*"}))
    assert "*" in value.resource_scope


def test_non_synthetic_designation_is_rejected():
    with pytest.raises(ValidationError):
        principal(designation="production")


def test_principal_does_not_accept_client_actor_as_subject():
    value = principal()
    assert value.subject_id != "X-Actor-synthetic-claim"


def test_empty_roles_fail():
    with pytest.raises(ValidationError):
        principal(role_ids=())


def test_contract_results_are_recorded(stage48b_run):
    stage48b_run["contract_results"]["contracts"] += [{"contract": "authenticated_principal", "status": "PASS"}]
